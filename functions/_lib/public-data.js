const SITE = "https://polyemergence.com";

export const API_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, MCP-Protocol-Version",
  "Cache-Control": "public, max-age=60, s-maxage=300, stale-while-revalidate=600",
  "Content-Type": "application/json; charset=utf-8",
  "X-Content-Type-Options": "nosniff",
};

export function json(value, status = 200, headers = {}) {
  return new Response(JSON.stringify(value), {
    status,
    headers: { ...API_HEADERS, ...headers },
  });
}

export function options() {
  return new Response(null, { status: 204, headers: API_HEADERS });
}

export function error(message, status = 400, details) {
  return json({ error: { message, ...(details ? { details } : {}) } }, status);
}

export function clampInt(value, fallback, minimum, maximum) {
  const parsed = Number.parseInt(value ?? "", 10);
  return Number.isFinite(parsed) ? Math.min(maximum, Math.max(minimum, parsed)) : fallback;
}

export function language(value) {
  return value === "zh" || value === "zh-Hans" ? "zh" : "en";
}

export function category(value) {
  const normalized = String(value || "").trim().toLowerCase().replaceAll("-", "_");
  return /^[a-z][a-z0-9_]{1,31}$/.test(normalized) ? normalized : "";
}

export const domain = category;

export async function loadArticles(env, request, { live = false } = {}) {
  if (!env?.ASSETS?.fetch) {
    throw new Error("Static asset binding is unavailable");
  }
  const dataUrl = new URL(live ? "/data/latest.json" : "/data/articles.json", request.url);
  const response = await env.ASSETS.fetch(new Request(dataUrl, { method: "GET" }));
  if (!response.ok) {
    throw new Error(`Article data unavailable (${response.status})`);
  }
  return response.json();
}

export async function loadBrief(env, request, params) {
  // Match the AI edition for its live window. Longer windows need the archive.
  const live = domain(params.get("domain")) === "ai" && clampInt(params.get("hours"), 48, 1, 8760) <= 48;
  const payload = await loadArticles(env, request, { live });
  return { ...filterArticles(payload, params), generated_at: payload.generated_at };
}

export async function loadSearch(env, request, query, locale, limit) {
  const payload = await loadArticles(env, request, { live: Boolean(aiBriefScope(query)) });
  return searchNews(payload, query, locale, limit);
}

export async function loadArticle(env, request, id) {
  const article = findArticle(await loadArticles(env, request), id);
  if (article) return article;
  // A newly selected story can be in the live edition before it has an archive page.
  return findArticle(await loadArticles(env, request, { live: true }), id);
}

function sourceDate(article) {
  if (article.date_basis === "first_seen" || article.date_basis === "archive_date") return null;
  return article.source_published_at || null;
}

export function publicArticle(article, locale = "en", includeFull = false) {
  const lang = language(locale);
  const copy = article[lang] || article.en || article.zh || {};
  const output = {
    id: String(article.id),
    title: copy.title || "",
    summary: copy.summary || copy.full_summary || "",
    source: article.source || "Unknown source",
    source_url: article.url,
    canonical_url: article.canonical_urls?.[lang] || article.url,
    language: lang === "zh" ? "zh-Hans" : "en",
    category: article.category,
    domain: article.domain || "ai",
    related_domains: (article.related_domains || []).slice(0, 2),
    evidence: article.evidence || { type: "unknown", stage: "unspecified" },
    reading_context: article.reading_context?.[lang] || "",
    importance: article.importance,
    scores: article.scores,
    published_at: article.published_at,
    site_published_at: article.site_published_at || null,
    source_published_at: sourceDate(article),
    date_basis: article.date_basis || "source_published",
    first_seen_at: article.first_seen_at || null,
    tags: article.tags || [],
  };
  if (includeFull) output.full_summary = copy.full_summary || copy.summary || "";
  return output;
}

export function filterArticles(payload, params, { defaultHours = 48, now = Date.now(), since } = {}) {
  const lang = language(params.get("lang"));
  const selectedCategory = category(params.get("category"));
  const selectedDomain = domain(params.get("domain"));
  const limit = clampInt(params.get("limit"), 20, 1, 100);
  const hours = clampInt(params.get("hours"), defaultHours, 1, 8760);
  const cutoff = since ?? now - hours * 60 * 60 * 1000;
  let academicCount = 0;
  const seen = new Set();
  const items = (payload.items || [])
    // A repository's presence on a trending list has no original release date.
    // Rank/stars changing is not a newly published article. Real release feeds
    // retain their own source names and timestamps and remain eligible.
    .filter((item) => String(item.source || "").trim().toLowerCase() !== "github trending")
    .filter((item) => {
      const published = Date.parse(sourceDate(item));
      const key = item.id || item.url;
      if (!(published >= cutoff && published <= now && Number(item.importance || 0) >= 65) || seen.has(key)) return false;
      seen.add(key);
      return true;
    })
    .sort((a, b) => (b.importance - a.importance) || Date.parse(b.source_published_at) - Date.parse(a.source_published_at))
    .filter((item) => {
      if (item.category === "academia") {
        if (Number(item.importance || 0) < 70 || Number(item.scores?.confidence || 0) < 65 || academicCount >= 2) return false;
        academicCount += 1;
      }
      return true;
    })
    .filter((item) => !selectedDomain || (item.domain || "ai") === selectedDomain)
    .filter((item) => !selectedCategory || item.category === selectedCategory)
    .slice(0, limit)
    .map((item) => publicArticle(item, lang, false));
  return { lang, selectedCategory, selectedDomain, limit, hours, items,
    window_start: new Date(cutoff).toISOString(), as_of: new Date(now).toISOString() };
}

function normalizeSearch(value) {
  return value.normalize("NFKC").replace(/[‐‑‒–—−]/gu, "-").toLowerCase();
}

const QUESTION_WORDS = new Set(
  "a an the and of to in on at for from with about is are was were did does do can has have what which who how when why please tell me new announce announced features".split(" ")
);

function queryTerms(query) {
  const text = normalizeSearch(String(query || "").slice(0, 200))
    .replace(/请问|我想知道|有哪些|有什么|是什么|怎么样|如何|什么|哪些|的新功能|新功能|发布了什么|介绍一下/gu, " ")
    .replace(/(\p{Script=Han}+)/gu, " $1 ");
  const words = text.match(/c(?:\+\+|#)(?![\p{L}\p{N}])|[\p{L}\p{N}]+(?:[.#+_-][\p{L}\p{N}]+)*/gu) || [];
  return [...new Set(words.filter(word => !QUESTION_WORDS.has(word)))].slice(0, 12);
}

function searchableText(article, lang) {
  const primary = article[lang] || {};
  const secondary = article[lang === "en" ? "zh" : "en"] || {};
  return normalizeSearch([
    primary.title, primary.summary, primary.full_summary,
    secondary.title, article.source, article.domain, article.category, ...(article.tags || []),
  ].join(" "));
}

// Anchor the entire request so a company, model or other qualifier keeps archive semantics.
function aiBriefScope(query) {
  const text = normalizeSearch(String(query || "")).trim().replace(/[?!.。]+$/u, "").replace(/\s+/gu, " ").trim();
  const english = /^(?:(?:what is|what are|what['’]s|show me) (?:the )?)?(?:(?:latest|breaking|top|recent|current|daily|today['’]?s) ){0,2}(?:ai|artificial intelligence) (?:news|headlines|updates|brief)(?: today)?$/u;
  const chinese = /^(?:请问)?(?:(?:今日|今天|最新|每日|近期)(?:的|有哪些|有什么)?){0,2}(?:ai|人工智能)的?(?:最新|今日|今天)?(?:新闻|资讯|快讯|动态|简报|消息)(?:有哪些|有什么)?$/u;
  const compact = text.replaceAll(" ", "");
  if (!english.test(text) && !chinese.test(compact)) return null;
  return /today|今日|今天/u.test(compact) ? "ai_today_sgt" : "ai_brief_48h";
}

export function searchNews(payload, query, locale = "en", limit = 10, now = Date.now()) {
  const lang = language(locale);
  const scope = aiBriefScope(query);
  if (!scope) return { scope: "archive", items: searchArchive(payload, query, lang, limit) };

  const params = new URLSearchParams({ lang, domain: "ai", limit: String(limit) });
  // The public edition uses Singapore time (UTC+08:00 year-round).
  const since = scope === "ai_today_sgt" ? now - ((now + 8 * 3_600_000) % 86_400_000) : undefined;
  const { items, window_start, as_of } = filterArticles(payload, params, { now, since });
  return {
    scope, domain: "ai", window_start, as_of, generated_at: payload.generated_at,
    edition_url: `${SITE}/${lang}/fields/ai/`, methodology_url: `${SITE}/api/v1/methodology`, items,
  };
}

export function searchArticles(payload, query, locale = "en", limit = 10) {
  return searchNews(payload, query, locale, limit).items;
}

function searchArchive(payload, query, lang, limit) {
  const terms = queryTerms(query);
  if (!terms.length) return [];
  // Match full version numbers, so 6.3 does not match 6.30 or 6.3.1.
  const matchers = terms.map(term => {
    if (!/\d$/u.test(term)) return text => text.includes(term);
    const escaped = term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const pattern = new RegExp(escaped + "(?![\\d]|\\.\\d)", "u");
    return text => pattern.test(text);
  });
  return (payload.items || [])
    .map((article) => {
      const haystack = searchableText(article, lang);
      if (!matchers.every(matches => matches(haystack))) return null;
      const title = normalizeSearch(article[lang]?.title || "");
      const matches = terms.reduce((sum, term) => sum + (title.includes(term) ? 4 : 1), 0);
      return { article, rank: matches * 1000 + Number(article.importance || 0) };
    })
    .filter(Boolean)
    .sort((a, b) => b.rank - a.rank || Date.parse(b.article.published_at) - Date.parse(a.article.published_at))
    .slice(0, limit)
    .map(({ article }) => publicArticle(article, lang, false));
}

export function findArticle(payload, id) {
  const wanted = String(id || "");
  return (payload.items || []).find((item) => String(item.id) === wanted);
}

export const METHODOLOGY = {
  name: "Polyemergence Method",
  version: "1.1",
  importance_formula: {
    signal: 0.35,
    structure: 0.35,
    consequence: 0.30,
  },
  separate_scores: ["confidence", "momentum"],
  brief_rules: { minimum_importance: 65, default_window_hours: 48, requires_source_published_at: true, future_dates_excluded: true, below_threshold_field_fill: false, undated_trending_repositories_excluded: true },
  search_scopes: { ai_brief_48h: "Ranked AI brief for the past 48 hours", ai_today_sgt: "Ranked AI brief since midnight in Singapore (UTC+08:00)", archive: "Keyword search across the published archive" },
  academia_rules: { minimum_importance: 70, minimum_confidence: 65, maximum_per_daily_brief: 2 },
  evidence_labels: "Describe source provenance, not independent verification. Technical stage is unspecified unless explicitly supported. Reading context is an editorial lens.",
  observations: { window_days: 30, maximum_per_field: 3, event_identity_uncertain: true, automatic_promotion: false, status: "Tentative signals only. Heuristic report groups are not confirmed distinct events, independent verification, a trend or causation." },
  disclosure: "AI-assisted collection, translation, summarisation, classification and scoring. Original links and publication metadata are retained. Summaries are not independently fact-checked unless explicitly stated.",
  publisher: "PolyEmergence, a sole proprietorship in Singapore",
  conflict_disclosure: "No current financial or commercial conflict declared.",
  standards_url: `${SITE}/en/standards/`,
};
