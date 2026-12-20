// Place this classic script immediately after a visible AI news link. Replace
// just that link, and only after a valid list is ready. No document-wide IDs.
(async () => {
  const script = document.currentScript;
  const fallback = script?.previousElementSibling;
  if (fallback?.tagName !== "A") return;

  const site = "https://polyemergence.com";
  const lang = script.dataset.lang === "zh" ? "zh" : "en";
  const limit = Math.min(5, Math.max(3, Math.trunc(Number(script.dataset.limit)) || 3));
  const field = site + "/" + lang + "/fields/ai/";
  if (fallback.href !== field && fallback.href !== field + "#brief") return;

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 5000);
  try {
    const response = await fetch(site + "/api/v1/brief?domain=ai&hours=48&lang=" + lang + "&limit=" + limit, {
      mode: "cors", credentials: "omit", referrerPolicy: "no-referrer", redirect: "error",
      signal: controller.signal,
    });
    if (!response.ok) return;
    const { items } = await response.json();
    if (!Array.isArray(items) || controller.signal.aborted) return;

    const list = document.createElement("ul");
    list.lang = lang === "zh" ? "zh-Hans" : "en";
    list.setAttribute("aria-label", lang === "zh" ? "最近 48 小时的 AI 新闻" : "AI news from the past 48 hours");
    const article = /^https:\/\/polyemergence\.com\/(en|zh)\/archive\/20\d\d\/(?:0[1-9]|1[0-2])\/(?:0[1-9]|[12]\d|3[01])\/([a-zA-Z0-9_-]+)\/$/;
    const now = Date.now();
    const seen = new Set();
    for (const item of items) {
      if (item?.domain !== "ai" || item.date_basis !== "source_published") continue;
      const published = Date.parse(item.source_published_at);
      if (!(published <= now && published >= now - 48 * 3600000)) continue;
      const url = item.canonical_url;
      const match = typeof url === "string" && article.exec(url);
      if (!match || match[1] !== lang || match[2] !== item.id || seen.has(url)) continue;
      if (typeof item.title !== "string" || !item.title.trim()) continue;

      const row = document.createElement("li");
      const link = document.createElement("a");
      link.href = url;
      link.rel = "noopener noreferrer";
      link.referrerPolicy = "no-referrer";
      link.textContent = item.title.trim();
      row.append(link);
      list.append(row);
      seen.add(url);
      if (seen.size >= limit) break;
    }
    if (seen.size && script.previousElementSibling === fallback) fallback.replaceWith(list);
  } finally {
    clearTimeout(timeout);
  }
})().catch(() => {
  // Keep the original accessible link on network, parsing or browser failures.
});
