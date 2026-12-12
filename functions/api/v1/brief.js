import { error, json, loadBrief, options } from "../../_lib/public-data.js";

export async function onRequestOptions() { return options(); }

export async function onRequestGet({ env, request }) {
  try {
    const url = new URL(request.url);
    const result = await loadBrief(env, request, url.searchParams);
    return json({
      object: "list",
      generated_at: result.generated_at,
      window_hours: result.hours,
      window_start: result.window_start,
      as_of: result.as_of,
      domain: result.selectedDomain || null,
      category: result.selectedCategory || null,
      count: result.items.length,
      items: result.items,
      methodology_url: "https://polyemergence.com/api/v1/methodology",
    }, 200, result.selectedDomain === "ai" ? { "Cache-Control": "no-store" } : {});
  } catch {
    return error("Public brief is temporarily unavailable", 503);
  }
}
