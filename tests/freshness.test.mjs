import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const code = await readFile(new URL("../functions/_lib/freshness.js", import.meta.url), "utf8");
const lib = "data:text/javascript;base64," + Buffer.from(code).toString("base64");
const { selectWindow, serveField, pruneXml, serveXml, currentFeed, serveLatest } = await import(lib);
const now = Date.parse("2026-11-12T12:00:00Z");
const cutoff = now - 48 * 3600_000;
const iso = t => new Date(t).toISOString();
const pack = {
  parts: ["<main>", "<article>A &amp; B</article>", "<article>今日</article>", "Empty", "</main>"],
  versions: [[0, [0, 1, 2, 4]], [now + 1, [0, 2, 4]], [now + 1000, [0, 3, 4]]],
};

function context(path, fetch, method = "GET") {
  const request = new Request("https://polyemergence.com" + path + "?preview=1", {
    method, headers: { Cookie: "pref=zh", "If-None-Match": '"old"', Range: "bytes=0-15" },
  });
  return { request, env: { ASSETS: { fetch } }, next: () => new Response("static fallback") };
}

test("a fragment pack preserves order, inclusive deadline, replacement lead and final empty page", () => {
  assert.equal(selectWindow(pack, now), "<main><article>A &amp; B</article><article>今日</article></main>");
  assert.equal(selectWindow(pack, now + 1), "<main><article>今日</article></main>");
  assert.equal(selectWindow(pack, now + 999), selectWindow(pack, now + 1));
  assert.equal(selectWindow(pack, now + 1000), "<main>Empty</main>");
  assert.equal(selectWindow(pack, now + 1e10), "<main>Empty</main>");
});

test("HTML requests use a clean same-origin GET and keep CSP without inheriting JSON noindex", async t => {
  t.mock.method(Date, "now", () => now + 1);
  const headers = {
    "X-Robots-Tag": "noindex", "Content-Type": "application/json", ETag: '"old"',
    "Content-Length": "17", "Content-Encoding": "br", "Content-Range": "bytes 0-16/99",
    "Accept-Ranges": "bytes", "Last-Modified": new Date(cutoff).toUTCString(),
    "Content-Disposition": "attachment", "Content-Security-Policy": "default-src 'self'",
  };
  for (const path of ["/en/fields/ai/", "/zh/fields/programmable_life/", "/zh/tech-news/", "/en/tech-news/"]) {
    for (const method of ["GET", "HEAD"]) {
      const assets = [];
      const response = await serveField(context(path, async request => {
        assets.push(request);
        return Response.json(pack, { headers });
      }, method));
      assert.equal(assets.length, 1);
      assert.equal(assets[0].method, "GET");
      assert.equal(assets[0].url, "https://polyemergence.com" + path + "rolling.json");
      for (const name of ["cookie", "range", "if-none-match"]) assert.ok(!assets[0].headers.has(name));
      assert.equal(response.status, 200);
      assert.equal(response.headers.get("Content-Type"), "text/html; charset=utf-8");
      assert.equal(response.headers.get("Content-Security-Policy"), headers["Content-Security-Policy"]);
      assert.equal(response.headers.get("X-Content-Type-Options"), "nosniff");
      assert.match(response.headers.get("Cache-Control"), /must-revalidate/);
      assert.equal(response.headers.get("CDN-Cache-Control"), "no-store");
      for (const name of ["X-Robots-Tag", "Content-Length", "Content-Encoding", "Content-Range",
                          "Accept-Ranges", "ETag", "Last-Modified", "Content-Disposition"]) {
        assert.ok(!response.headers.has(name), name);
      }
      if (method === "HEAD") assert.equal(response.body, null);
      else assert.equal(await response.text(), "<main><article>今日</article></main>");
    }
  }
});

test("missing or malformed snapshots fall back, unrelated routes never fetch assets", async () => {
  for (const fetch of [
    async () => new Response("not found", { status: 404 }),
    async () => new Response("invalid"),
    async () => Response.json({ parts: [], versions: [] }),
    async () => Response.json({ parts: ["broken"], versions: [[0, [0, 99]]] }),
    async () => { throw Error("unavailable"); },
  ]) {
    assert.equal(await (await serveField(context("/en/fields/ai/", fetch))).text(), "static fallback");
  }
  for (const [handler, path] of [[serveXml, "/news-sitemap.xml"], [serveLatest, "/data/latest.json"]]) {
    const response = await handler(context(path, async () => { throw Error("unavailable"); }));
    assert.equal(await response.text(), "static fallback");
  }
  for (const [handler, path, method] of [
    [serveField, "/en/fields/ai/rolling.json"], [serveField, "/en/fields/ai/", "POST"],
    [serveField, "/zh/fields/bad-id/"], [serveXml, "/archive-sitemap.xml"],
    [serveXml, "/zh/fields/ai/feed.xml", "POST"], [serveLatest, "/data/latest.json", "POST"],
  ]) {
    let called = false;
    const response = await handler(context(path, async () => { called = true; }, method));
    assert.equal(await response.text(), "static fallback");
    assert.equal(called, false);
  }
});

for (const news of [false, true]) {
  const item = (id, at) => news
    ? '<url><loc>/' + id + '</loc><news:news><news:publication_date>' + iso(at)
       + '</news:publication_date><news:title>&lt;url&gt; &amp; 技术</news:title></news:news></url>'
    : '<item><title>' + id + ' &amp; &lt;item&gt;</title><pubDate>' + new Date(at).toUTCString() + '</pubDate></item>';
  const wrap = content => news ? '<urlset xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">' + content + '</urlset>'
    : '<rss><channel><title>Coverage</title>' + content + '</channel></rss>';
  const valid = item("boundary", cutoff) + item("new", now);
  const xml = wrap(item("expired", cutoff - 1000) + valid + item("future", now + 1000)
    + (news ? '<url><loc>/undated</loc></url>' : '<item><pubDate>invalid</pubDate></item>'));
  test((news ? "News sitemap" : "AI RSS") + " uses the publication cutoff and retains valid empty XML", async t => {
    t.mock.method(Date, "now", () => now);
    assert.equal(pruneXml(xml, now, news), wrap(valid));
    assert.equal(pruneXml(xml, now + 1, news), wrap(item("new", now)));
    assert.equal(pruneXml(xml, now + 1e10, news), wrap(""));
    for (const path of news ? ["/news-sitemap.xml"] : ["/en/fields/ai/feed.xml", "/zh/fields/ai/feed.xml"]) {
      for (const method of ["GET", "HEAD"]) {
        const response = await serveXml(context(path, async request => {
          assert.equal(request.url, "https://polyemergence.com" + path);
          return new Response(xml);
        }, method));
        assert.equal(response.headers.get("Content-Type"), news ? "application/xml; charset=utf-8" : "application/rss+xml; charset=utf-8");
        if (method === "HEAD") assert.equal(response.body, null);
        else assert.equal(await response.text(), wrap(valid));
      }
    }
  });
}

test("latest data recalculates count and excludes old, future, discovery and undated AI items", async t => {
  t.mock.method(Date, "now", () => now);
  const row = (id, at, extra) => ({ id, domain: "ai", source_published_at: iso(at), ...extra });
  const items = [
    row("today", now), row("boundary", cutoff), row("expired", cutoff - 1), row("future", now + 1),
    row("ranking", now, { source: "GitHub Trending" }), row("discovered", now, { date_basis: "first_seen" }),
    row("ranking-alt", now, { source: " github TRENDING " }), { published_at: iso(now) },
    row("archive", now, { date_basis: "archive_date" }), { domain: "ai", published_at: iso(now) },
    { id: "legacy", domain: "programmable_life", published_at: iso(now) },
  ];
  const payload = { items, count: items.length, generated_at: iso(now) };
  const expected = { ...payload, count: 3, items: [items[0], items[1], items.at(-1)] };
  assert.deepEqual(currentFeed(payload, now), expected);
  assert.deepEqual(currentFeed(payload, now + 1e10), { ...payload, count: 0, items: [] });
  for (const method of ["GET", "HEAD"]) {
    const response = await serveLatest(context("/data/latest.json", async request => {
      assert.equal(request.url, "https://polyemergence.com/data/latest.json");
      return Response.json(payload);
    }, method));
    assert.match(response.headers.get("Cache-Control"), /no-store/);
    if (method === "HEAD") assert.equal(response.body, null);
    else assert.deepEqual(await response.json(), expected);
  }
});
