import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const code = await readFile(new URL("../functions/_lib/public-data.js", import.meta.url), "utf8");
const lib = "data:text/javascript;base64," + Buffer.from(code).toString("base64");
const api = await import(lib);

async function loadHandler(path) {
  const source = (await readFile(new URL("../functions/" + path, import.meta.url), "utf8"))
    .replace(/(?:\.\.?\/)+_lib\/public-data\.js/, lib);
  return import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));
}

test("public article keeps evidence, related fields and localized reading context", () => {
  const item = { id: "1", domain: "ai", related_domains: ["energy_storage"], evidence: { type: "official_release", stage: "unspecified" }, reading_context: { en: "Check deployment evidence", zh: "核查部署证据" }, en: { title: "News" }, zh: { title: "新闻" } };
  const result = api.publicArticle(item, "zh");
  assert.equal(result.reading_context, "核查部署证据");
  assert.deepEqual(result.related_domains, ["energy_storage"]);
  assert.equal(result.evidence.stage, "unspecified");
});

test("brief applies real time, threshold, future exclusion and academic cap", () => {
  const now = Date.now();
  const item = (id, importance, age, category = "company", confidence = 90) => ({ id, importance, category, scores: { confidence }, source_published_at: new Date(now - age * 3_600_000).toISOString(), en: { title: id } });
  const payload = { generated_at: new Date(now - 100 * 3_600_000).toISOString(), items: [item("low", 18, 1), item("expired", 99, 49), item("future", 99, -1), item("ok", 65, 2), { ...item("old_trending", 88, 1, "open_source"), source: "GitHub Trending" }, { ...item("release", 77, 1, "open_source"), source: "Qwen Releases" }, item("paper1", 90, 1, "academia"), item("paper2", 85, 2, "academia"), item("paper3", 80, 3, "academia"), item("uncertain", 95, 1, "academia", 64)] };
  const result = api.filterArticles(payload, new URLSearchParams("limit=100"));
  assert.deepEqual(result.items.map(value => value.id), ["paper1", "paper2", "release", "ok"]);
});

test("permanent archive search retains below-threshold historical items", () => {
  const result = api.searchArticles({ items: [{ id: "historic", importance: 18, en: { title: "Lunar greenhouse experiment" } }] }, "greenhouse");
  assert.equal(result.length, 1);
  assert.equal(result[0].id, "historic");
});

test("English and Chinese questions find the same model and keep version constraints", () => {
  const rows = ["6.3", "6.30", "6.3.1", "6.2"].map(version => ({
    id: version, source: "OpenAI", importance: 80, category: "models",
    en: {title: "OpenAI introduces GPT-" + version + " Astra"},
    zh: {title: "OpenAI 发布 GPT-" + version + " Astra"}
  }));
  for (const query of ["GPT-6.3 Astra", "What did OpenAI announce about GPT-6.3 Astra?",
    "请问GPT‑6.3 Astra有哪些新功能？"]) {
    assert.deepEqual(api.searchArticles({items:rows}, query, "zh").map(v => v.id), ["6.3"]);
  }
  assert.deepEqual(api.searchArticles({items:rows}, "GPT-6.7 Astra"), []);
  assert.deepEqual(api.searchArticles({items:rows}, "what did?"), []);
});

test("API and MCP distinguish original dates, first discovery and summary publication", async () => {
  const row = { id: "example", en: { title: "Storage report", summary: "Brief" }, source: "Desk",
    source_published_at: "2026-11-02T00:00:00Z", site_published_at: "2026-11-03T00:00:00Z",
    url: "https://example.org/primary", canonical_urls: { en: "https://polyemergence.com/en/archive/2026/11/02/example/" } };
  assert.equal(api.publicArticle({ ...row, date_basis: "first_seen" }).source_published_at, null);
  const mcp = await loadHandler("mcp.js");
  const env = { ASSETS: { fetch: async () => Response.json({items: [row]}) } };
  for (const name of ["search", "fetch"]) {
    const request = new Request("https://polyemergence.com/mcp", {method: "POST", body: JSON.stringify({
      id: 1, jsonrpc: "2.0", method: "tools/call", params: { name, arguments: name === "search" ? {query:"storage"} : {id:row.id} }
    })});
    const response = await mcp.onRequestPost({env, request});
    const data = (await response.json()).result.structuredContent;
    const item = name === "search" ? data.results[0] : data;
    assert.equal(item.url, row.canonical_urls.en);
    assert.equal(item.metadata.source_url, row.url);
    assert.equal(item.metadata.site_published_at, row.site_published_at);
    assert.equal(item.metadata.source_published_at, row.source_published_at);
  }
});

test("AI news uses a rolling 48 hours or Singapore today, without archive backfill", () => {
  const now = Date.parse("2026-12-11T17:00:00Z"); // 01:00 the next day in Singapore
  const row = (id, hours, extra = {}) => ({
    id, domain: "ai", source_published_at: new Date(now - hours * 3_600_000).toISOString(),
    importance: 80, en: { title: "Model release" }, ...extra,
  });
  const payload = { generated_at: "2026-12-10T00:00:00Z", items: [
    row("midnight", 1), row("yesterday", 1.01), row("cutoff", 48), row("expired", 48.01),
    row("future", -0.01), row("other", 0, { domain: "energy_storage" }), row("low", 0, { importance: 64 }),
    row("first_seen", 0, { date_basis: "first_seen" }),
    row("archive_date", 0, { date_basis: "archive_date" }),
    row("trending", 0, { source: " GitHub Trending " }),
    row("midnight", 3),
    row("no_source_time", 0, { source_published_at: null, published_at: new Date(now).toISOString() }),
    row("historical", 360, { importance: 99, en: { title: "OpenAI News" } }),
  ] };
  const search = query => api.searchNews(payload, query, "en", 10, now);
  for (const query of ["AI news", "latest AI news", "Breaking AI news", "Artificial intelligence news", "AI新闻", "最新 AI 资讯"]) {
    const result = search(query);
    assert.equal(result.scope, "ai_brief_48h", query);
    assert.equal(result.window_start, "2026-12-09T17:00:00.000Z");
    assert.deepEqual(result.items.map(v => v.id), ["midnight", "yesterday", "cutoff"]);
  }
  for (const query of ["AI news today", "Today’s AI headlines", "What's the latest AI news today?", "今日 AI 新闻", "今天有哪些人工智能新闻？"]) {
    const result = search(query);
    assert.equal(result.scope, "ai_today_sgt", query);
    assert.equal(result.window_start, "2026-12-11T16:00:00.000Z");
    assert.deepEqual(result.items.map(v => v.id), ["midnight"]);
  }
  assert.deepEqual(api.searchNews(payload, "AI news", "en", 10, now + 49 * 3_600_000).items, []);
  assert.equal(search("OpenAI news").scope, "archive");
  assert.deepEqual(search("OpenAI news").items.map(v => v.id), ["historical"]);
  assert.equal(search("AI news about Anthropic").scope, "archive");
});

test("REST and MCP expose the same localized AI stories, source links and window", async t => {
  t.mock.method(Date, "now", () => Date.parse("2026-12-12T12:00:00Z"));
  const row = { id: "release", domain: "ai", importance: 91, source: "Example", category: "models",
    source_published_at: "2026-12-12T10:00:00Z", zh: { title: "模型发布" },
    canonical_urls: { zh: "https://polyemergence.com/zh/archive/2026/12/12/release/" }, url: "https://example.org/post" };
  const env = { ASSETS: { fetch: async request => {
    assert.equal(new URL(request.url).pathname, "/data/latest.json");
    return Response.json({ items: [row], generated_at: "2026-12-12T11:00:00Z" });
  } } };
  const mcp = await loadHandler("mcp.js");
  for (const [endpoint, query, tool, args] of [
    ["search", "q=今日AI新闻", "search", {query: "今日AI新闻"}],
    ["brief", "domain=ai", "get_daily_brief", {domain: "ai"}],
  ]) {
    const handler = await loadHandler("api/v1/" + endpoint + ".js");
    const request = new Request("https://polyemergence.com/api/v1/" + endpoint + "?lang=zh&" + query);
    const response = await handler.onRequestGet({env, request});
    assert.equal(response.headers.get("cache-control"), "no-store");
    const rest = await response.json();
    assert.equal(rest.domain, "ai");
    assert.equal(rest.items[0].title, row.zh.title);
    assert.equal(rest.as_of, "2026-12-12T12:00:00.000Z");
    const rpc = await mcp.onRequestPost({ env, request: new Request("https://polyemergence.com/mcp", {
      method: "POST", body: JSON.stringify({ id: 1, jsonrpc: "2.0", method: "tools/call",
        params: { name: tool, arguments: { language: "zh", ...args } } }),
    }) });
    const content = (await rpc.json()).result.structuredContent;
    for (const key of ["domain", "as_of", "generated_at", "window_start"]) assert.equal(content[key], rest[key]);
    if (tool === "search") {
      assert.equal(content.scope, "ai_today_sgt");
      assert.equal(content.edition_url, "https://polyemergence.com/zh/fields/ai/");
      assert.equal(content.results[0].url, row.canonical_urls.zh);
      assert.equal(content.results[0].metadata.source_url, row.url);
    } else {
      assert.deepEqual(content.items, rest.items);
    }
  }
});

test("live-only AI story has a fetchable id and an original citation until archived", async t => {
  t.mock.method(Date, "now", () => Date.parse("2026-12-12T12:00:00Z"));
  const row = { id: "live", domain: "ai", importance: 91, source_published_at: "2026-12-12T10:00:00Z",
    en: { title: "AI update" }, url: "https://example.org/live" };
  const env = { ASSETS: { fetch: async request => Response.json({
    items: new URL(request.url).pathname === "/data/latest.json" ? [row] : [{ ...row, id: "archived" }],
  }) } };
  const request = new Request("https://polyemergence.com/api/v1/articles/live");
  const results = await api.loadSearch(env, request, "AI news", "en", 10);
  assert.equal(results.items[0].canonical_url, row.url);
  const articles = await loadHandler("api/v1/articles/[id].js");
  const article = await articles.onRequestGet({ env, request, params: { id: results.items[0].id } });
  assert.equal((await article.json()).id, "live");
  const historical = await api.loadSearch(env, request, "AI update", "en", 10);
  assert.equal(historical.items[0].id, "archived");
  const longer = await api.loadBrief(env, request, new URLSearchParams("domain=ai&hours=72"));
  assert.equal(longer.items[0].id, "archived");
});
