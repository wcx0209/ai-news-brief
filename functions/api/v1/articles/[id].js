import { error, json, language, loadArticle, options, publicArticle } from "../../../_lib/public-data.js";

export async function onRequestOptions() { return options(); }

export async function onRequestGet({ env, request, params }) {
  try {
    const article = await loadArticle(env, request, params.id);
    if (!article) return error("Article not found", 404);
    const lang = language(new URL(request.url).searchParams.get("lang"));
    return json({ object: "article", ...publicArticle(article, lang, true) });
  } catch {
    return error("Article is temporarily unavailable", 503);
  }
}
