// These are public, already-rendered editions. Reading one never contacts the
// database, a publisher, or a language model. Never forward cookies to assets.
const WINDOW_MS = 48 * 3600 * 1000;

export function selectWindow(pack, now) {
  let chosen;
  for (const [start, parts] of pack.versions) {
    if (start > now) break;
    chosen = parts;
  }
  if (!chosen?.length) throw Error("No rendered edition");
  return chosen.map(i => {
    if (!Number.isInteger(i) || typeof pack.parts[i] !== "string") throw Error("Invalid page fragment");
    return pack.parts[i];
  }).join("");
}

function send(request, source, body, type) {
  const headers = new Headers(source.headers);
  // Do not validate today's page using an older asset's ETag, serve the
  // JSON file's noindex header, or report a compressed input size.
  for (const name of ["ETag", "Last-Modified", "Content-Length", "Content-Encoding",
    "Content-Range", "Accept-Ranges", "X-Robots-Tag", "Content-Disposition"]) headers.delete(name);
  headers.set("Content-Type", type + "; charset=utf-8");
  headers.set("Cache-Control", "no-cache, must-revalidate");
  headers.set("CDN-Cache-Control", "no-store");
  headers.set("X-Content-Type-Options", "nosniff");
  return new Response(request.method === "HEAD" ? null : body, { headers });
}

function asset(ctx, path) {
  return ctx.env.ASSETS.fetch(new Request(new URL(path, ctx.request.url)));
}

export async function serveField(ctx) {
  const { request } = ctx;
  const { pathname } = new URL(request.url);
  if (!["HEAD", "GET"].includes(request.method) ||
      !/^\/(en|zh)\/(fields\/[a-z][a-z0-9_]*|tech-news)\/$/.test(pathname)) return ctx.next();
  try {
    const pack = await asset(ctx, pathname + "rolling.json");
    if (pack.status !== 200) return ctx.next();
    return send(request, pack, selectWindow(await pack.json(), Date.now()), "text/html");
  } catch {
    // A deployment without a snapshot still has the static page and JS.
    return ctx.next();
  }
}

const within = (date, now) => {
  const t = Date.parse(date);
  return Number.isFinite(t) && now - WINDOW_MS <= t && t <= now;
};

export function pruneXml(xml, now, news) {
  // Only the two XML formats emitted by our own ElementTree serializers.
  // Text in title and description is escaped at export, never raw markup.
  const segment = news ? /<url>[\s\S]*?<\/url>/g : /<item>[\s\S]*?<\/item>/g;
  const stamp = news ? /<news:publication_date>([^<]+)<\/news:publication_date>/ : /<pubDate>([^<]+)<\/pubDate>/;
  return xml.replace(segment, block => within(block.match(stamp)?.[1], now) ? block : "");
}

export async function serveXml(ctx) {
  const { request } = ctx;
  if (!["HEAD", "GET"].includes(request.method)) return ctx.next();
  const { pathname } = new URL(request.url);
  const news = pathname === "/news-sitemap.xml";
  if (!news && !/^\/(en|zh)\/fields\/ai\/feed\.xml$/.test(pathname)) return ctx.next();
  try {
    const response = await asset(ctx, pathname);
    if (response.status !== 200) return response;
    return send(request, response, pruneXml(await response.text(), Date.now(), news),
      news ? "application/xml" : "application/rss+xml");
  } catch {
    return ctx.next();
  }
}

export function currentFeed(payload, now) {
  const items = payload.items.filter(item => !["archive_date", "first_seen"].includes(item.date_basis)
    && String(item.source || "").trim().toLowerCase() !== "github trending"
    && within(item.source_published_at || (item.domain && item.domain !== "ai" && item.published_at), now));
  return { ...payload, items, count: items.length };
}

export async function serveLatest(ctx) {
  const { request } = ctx;
  if (!["HEAD", "GET"].includes(request.method)) return ctx.next();
  try {
    const response = await asset(ctx, "/data/latest.json");
    if (response.status !== 200) return response;
    const result = send(request, response, JSON.stringify(currentFeed(await response.json(), Date.now())), "application/json");
    result.headers.set("Cache-Control", "no-store, must-revalidate");
    return result;
  } catch {
    return ctx.next();
  }
}
