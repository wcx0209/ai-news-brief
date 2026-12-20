import test from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";
import { readFile } from "node:fs/promises";

const read = path => readFile(new URL("../" + path, import.meta.url), "utf8");
const widget = await read("web/public/ai-headlines.js");
const site = "https://polyemergence.com";
const resource = code => "data:text/javascript;base64," + Buffer.from(code).toString("base64");
const lib = resource(await read("functions/_lib/public-data.js"));
const api = await import(resource((await read("functions/api/v1/brief.js")).replace("../../_lib/public-data.js", lib)));
const then = hours => new Date(Date.now() - hours * 3600000).toISOString();
const path = (id, lang = "en") => site + "/" + lang + "/archive/2026/12/20/" + id + "/";
const story = id => ({
  id, title: "Report " + id, date_basis: "source_published", source_published_at: then(1),
  canonical_url: path(id), domain: "ai",
});

function element(tag) {
  return {
    tagName: tag.toUpperCase(), children: [],
    setAttribute(key, value) { this[key] = value; },
    append(child) { this.children.push(child); },
    set innerHTML(value) { assert.fail("Feed data must be rendered as plain text"); },
  };
}

async function run({ lang = "en", limit, fetch, href, earlyTimeout = false } = {}) {
  const anchor = element("a");
  anchor.href = href || site + "/" + lang + "/fields/ai/";
  let result = anchor;
  anchor.replaceWith = replacement => { result = replacement; };
  const script = { dataset: { lang, limit }, previousElementSibling: anchor };
  const document = { currentScript: script, createElement: element };
  const calls = [];
  let timer;
  await vm.runInNewContext(widget, {
    document, AbortController,
    setTimeout(callback, delay) {
      assert.equal(delay, 5000);
      timer = callback;
      return callback;
    },
    clearTimeout(handle) { assert.equal(handle, timer); timer = null; },
    fetch(url, options) {
      calls.push({ url, options });
      const response = fetch(url, options, script);
      if (earlyTimeout) timer();
      return response;
    },
  });
  assert.equal(timer == null, true);
  return { result, calls, anchor };
}

test("anonymous bilingual embeds work with the actual CORS brief handler and the live edition", async () => {
  const headers = await read("web/public/_headers");
  assert.match(headers, /^\/ai-headlines\.js\n(?:[ \t]+[^\n]+\n)*?[ \t]+Access-Control-Allow-Origin: \*$/m);
  for (const lang of ["en", "zh"]) {
    const source = {
      ...story("item"), importance: 85, category: "models",
      canonical_urls: { en: path("item"), zh: path("item", "zh") },
      en: { title: "Report on a new model" }, zh: { title: "模型发布" },
    };
    const env = { ASSETS: { fetch(request) {
      assert.equal(request.url, site + "/data/latest.json");
      return Response.json({ items: [source, { ...source, id: "other", domain: "quantum_technology" }] });
    } } };
    const { calls, result } = await run({
      lang, limit: "4",
      async fetch(url) {
        const response = await api.onRequestGet({ env, request: new Request(url, { headers: { Origin: "https://partner.example" } }) });
        assert.equal(response.status, 200);
        assert.equal(response.headers.get("access-control-allow-origin"), "*");
        return response;
      },
    });
    assert.equal(calls.length, 1);
    const {url, options} = calls[0];
    assert.equal(url, site + "/api/v1/brief?domain=ai&hours=48&lang=" + lang + "&limit=4");
    assert.equal(options.credentials, "omit");
    assert.equal(options.referrerPolicy, "no-referrer");
    assert.equal(options.redirect, "error");
    assert.equal(options.mode, "cors");
    assert.equal(result.tagName, "UL");
    assert.equal(result.lang, lang === "zh" ? "zh-Hans" : "en");
    assert.match(result["aria-label"], /48/);
    assert.equal(result.children.length, 1);
    const link = result.children[0].children[0];
    assert.equal(link.textContent, source[lang].title);
    assert.equal(link.href, path("item", lang));
    assert.match(link.rel, /noreferrer/);
    assert.equal(link.referrerPolicy, "no-referrer");
  }
});

test("rejects other fields, ages, discovery dates, duplicates and non-article links", async () => {
  const rejected = [
    null, { ...story("other"), domain: "energy_storage" },
    { ...story("old"), source_published_at: then(49) },
    { ...story("ahead"), source_published_at: then(-1) },
    { ...story("undated"), source_published_at: null },
    { ...story("ranking"), date_basis: "first_seen" }, { ...story("blank"), title: " " },
    ...["javascript:alert(1)", path("a").replace("https:", "http:"), path("a", "zh"),
      path("a").replace(".com/", ".com.evil.test/"), path("a").replace(".com/", ".com@evil.test/"),
      path("b"), path(".."), path("a") + "?utm_source=anything", site + "/en/fields/ai/"]
      .map(canonical_url => ({...story("a"), canonical_url})),
  ];
  const title = "<img src=x> & a headline";
  const items = [...rejected, { ...story("safe"), title }, story("safe")];
  const { result } = await run({ fetch: () => Response.json({ items }) });
  assert.equal(result.children.length, 1);
  assert.equal(result.children[0].children[0].textContent, title);
  assert.equal(result.children[0].children[0].href, path("safe"));
});

test("limit defaults to three, clamps to three through five and never becomes an extra query parameter", async () => {
  const items = Array.from({length: 8}, (_, i) => story("id" + i));
  for (const [limit, size] of [[undefined,3], ["1",3], ["4",4], ["9",5], ["4&hours=90",3]]) {
    const { calls, result } = await run({ limit, fetch: () => Response.json({ items }) });
    assert.equal(result.children.length, size);
    assert.ok(calls[0].url.endsWith("&limit=" + size));
  }
});

test("keeps accessible adjacent link on empty, blocked, invalid or delayed replies", async () => {
  for (const fetch of [
    () => Response.json({ items: [] }), () => Response.json({ items: {} }),
    () => Response.json({ items: [{...story("stale"), source_published_at: then(50)}] }),
    () => new Response("unavailable", {status: 503}), () => new Response("invalid"),
    () => Promise.reject(new Error("blocked")),
    (_, __, script) => { script.previousElementSibling = null; return Response.json({ items: [story("new")] }); },
  ]) {
    const { result, anchor } = await run({ fetch });
    assert.equal(result, anchor);
  }
  const timeout = await run({ earlyTimeout: true, fetch: () => Response.json({ items: [story("late")] }) });
  assert.equal(timeout.calls[0].options.signal.aborted, true);
  assert.equal(timeout.result, timeout.anchor);
  const misplaced = await run({ href: "https://partner.example/other" });
  assert.equal(misplaced.calls.length, 0);
  assert.equal(misplaced.result, misplaced.anchor);
});
