import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const code = await readFile(new URL("../functions/_lib/public-data.js", import.meta.url), "utf8");
const api = await import(`data:text/javascript;base64,${Buffer.from(code).toString("base64")}`);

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
  const lib = "data:text/javascript;base64," + Buffer.from(code).toString("base64");
  const source = (await readFile(new URL("../functions/mcp.js", import.meta.url), "utf8")).replace("./_lib/public-data.js", lib);
  const mcp = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));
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
