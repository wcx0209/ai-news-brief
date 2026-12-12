import { clampInt, error, json, loadSearch, options } from "../../_lib/public-data.js";

export async function onRequestOptions() { return options(); }

export async function onRequestGet({ env, request }) {
  const url = new URL(request.url);
  const query = (url.searchParams.get("q") || "").trim();
  if (!query) return error("The q query parameter is required");
  if (query.length > 200) return error("The q query parameter must be 200 characters or fewer");
  try {
    const limit = clampInt(url.searchParams.get("limit"), 10, 1, 50);
    const result = await loadSearch(env, request, query, url.searchParams.get("lang"), limit);
    const headers = result.scope === "archive" ? {} : { "Cache-Control": "no-store" };
    return json({ object: "search_results", query, count: result.items.length, ...result }, 200, headers);
  } catch {
    return error("Search is temporarily unavailable", 503);
  }
}
