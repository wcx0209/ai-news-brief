"""Measure Google visibility for PolyEmergence news, AI searches and channels."""
import argparse
import json
import os
import re
import time
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo


SITE = "https://polyemergence.com/"
SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
PACIFIC = ZoneInfo("America/Los_Angeles")
SINGAPORE = ZoneInfo("Asia/Singapore")
CHECKS = (24, 48, 72)
GRACE = timedelta(hours=6)
AI_SAMPLE_SIZE = 3
AI_SAMPLE_PREFIX = "ai-sample:"


def utcnow():
    return datetime.now(timezone.utc)


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Publication or observation timestamp must include a timezone")
    return parsed


class LeadReader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lead_id = None
        self.structured = []
        self.script = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div" and attrs.get("id") == "lead-story" and "hidden" not in attrs:
            self.lead_id = attrs.get("data-story-id")
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self.script = []

    def handle_data(self, data):
        if self.script is not None:
            self.script.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.script is not None:
            self.structured.append("".join(self.script))
            self.script = None

    @classmethod
    def read(cls, path):
        reader = cls()
        reader.feed(path.read_text(encoding="utf-8"))
        return reader

    def edition(self):
        for raw in self.structured:
            data = json.loads(raw)
            if data.get("@type") == "CollectionPage":
                items = data["mainEntity"]["itemListElement"]
                return data, next((e["url"] for e in items if e["position"] == 1), None)
        raise ValueError("Daily edition has no CollectionPage metadata")


def ai_sample(articles, now):
    """Select closed publication days, independently of the original source date."""
    today = now.astimezone(SINGAPORE).date()
    days = {}
    for item in articles:
        if (item.get("domain") != "ai" or not item.get("site_published_at")
                or item.get("date_basis") in {"first_seen", "archive_date"}
                or item.get("source") == "GitHub Trending"):
            continue
        published = timestamp(item["site_published_at"])
        day = published.astimezone(SINGAPORE).date()
        if not 1 <= (today - day).days <= 7:
            continue
        # Compare the same stories in both locales. A missing translation
        # or a source-only link is not a PolyEmergence URL to inspect.
        if not all(re.fullmatch(re.escape(f"{SITE}{lang}/archive/") +
                                r"\d{4}/\d{2}/\d{2}/" + re.escape(item["id"]) + "/",
                                (item.get("canonical_urls") or {}).get(lang) or "")
                   for lang in ("en", "zh")):
            continue
        days.setdefault(day, {})[item["id"]] = item
    for day, stories in days.items():
        ranked = sorted(stories.values(), key=lambda item: (
            -float(item.get("importance") or 0), timestamp(item["site_published_at"]), item["id"]))
        for item in ranked[:AI_SAMPLE_SIZE]:
            for locale in ("en", "zh"):
                yield locale, item, AI_SAMPLE_PREFIX + day.isoformat()


def discover(public, now):
    articles = json.loads((public / "data/articles.json").read_text())["items"]
    by_id = {item["id"]: item for item in articles}
    by_url = {url: item for item in articles for url in (item.get("canonical_urls") or {}).values()}
    found = []
    result = {}
    today = now.astimezone(SINGAPORE).date()
    for locale, edition_dir in (("en", "daily-ai-news"), ("zh", "ai-news-daily")):
        for offset in range(8):
            day = (today - timedelta(days=offset)).isoformat()
            path = public / locale / edition_dir / day / "index.html"
            if path.exists():
                edition, url = LeadReader.read(path).edition()
                if url:
                    if url in by_url:
                        found.append((locale, by_url[url], f"daily-ai:{day}"))
                    canonical = f"{SITE}{locale}/{edition_dir}/{day}/"
                    if edition.get("url") != canonical or not edition.get("datePublished"):
                        continue
                    # The lead can change after publication. Use the edition's first
                    # publication time, not midnight, dateModified or the lead's age.
                    published = timestamp(edition["datePublished"])
                    if published <= now:
                        result[canonical] = dict(url=canonical, locale=locale, published_at=published,
                                                 title=edition["name"], cohorts=["ai-edition"])
        fields = public / locale / "fields"
        for page in sorted(fields.glob("*/index.html")):
            lead_id = LeadReader.read(page).lead_id
            if lead_id and lead_id in by_id:
                found.append((locale, by_id[lead_id], f"field:{page.parent.name}"))
    found.extend(ai_sample(articles, now))
    for locale, article, cohort in found:
        url = (article.get("canonical_urls") or {}).get(locale)
        if not url or not article.get("site_published_at"):
            continue
        published = timestamp(article["site_published_at"])
        if not url.startswith(f"{SITE}{locale}/archive/") or published > now:
            continue
        row = result.setdefault(url, dict(url=url, locale=locale, published_at=published,
                                          title=article[locale]["title"], cohorts=[]))
        if cohort not in row["cohorts"]:
            row["cohorts"].append(cohort)
    return result


def checkpoint_state(published, checked, hour, now):
    result = checked.get(str(hour))
    if result:
        return result["status"]
    elapsed = now - (published + timedelta(hours=hour))
    if elapsed < timedelta(0):
        return "upcoming"
    return "due" if elapsed < GRACE else "missed"


def make_session():
    import google.auth
    from google.auth.transport.requests import AuthorizedSession
    credentials, _ = google.auth.default(scopes=[SCOPE])
    return AuthorizedSession(credentials)


class GSCError(RuntimeError):
    def __init__(self, status):
        super().__init__(f"Search Console API returned HTTP {status}")
        self.status = status


def gsc_post(session, url, body):
    from requests.exceptions import ConnectionError, Timeout
    for attempt in range(3):
        try:
            response = session.post(url, json=body, timeout=20)
        except (ConnectionError, Timeout):
            if attempt == 2:
                raise GSCError(503) from None
        else:
            if response.ok:
                return response.json()
            if response.status_code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise GSCError(response.status_code)
        time.sleep(2 ** attempt)


def inspect_url(session, url):
    data = gsc_post(session, "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect",
                    {"siteUrl": SITE, "inspectionUrl": url, "languageCode": "en-US"})
    index = data.get("inspectionResult", {}).get("indexStatusResult") or {}
    status = {"PASS": "indexed", "FAIL": "not_indexed", "NEUTRAL": "not_indexed"}.get(index.get("verdict"), "unknown")
    return {"status": status, "coverage": index.get("coverageState"), "canonical": index.get("googleCanonical"),
            "last_crawl_at": index.get("lastCrawlTime"), "observed_at": utcnow().isoformat()}


ANALYTICS = f"https://www.googleapis.com/webmasters/v3/sites/{quote(SITE, safe='')}/searchAnalytics/query"

# Filter on query, but never retrieve or publish individual visitor queries.
# The broader sets include the exact terms. Page searches use all queries.
AI_SEARCH_FILTERS = {
    "en_channel": ("page", "equals", SITE + "en/fields/ai/"),
    "zh_channel": ("page", "equals", SITE + "zh/fields/ai/"),
    "en_robotics": ("page", "equals", SITE + "en/fields/robotics_autonomy/"),
    "zh_anthropic": ("page", "equals", SITE + "zh/topics/anthropic/"),
    "zh_deepseek": ("page", "equals", SITE + "zh/topics/deepseek/"),
    "en_openai": ("page", "equals", SITE + "en/topics/openai/"),
    "en_gemini": ("page", "equals", SITE + "en/topics/gemini/"),
    "en_exact": ("query", "includingRegex", r"(?i)^ai news$"),
    "zh_exact": ("query", "includingRegex", r"(?i)^(ai\s*新闻|人工智能新闻)$"),
    "en_related": ("query", "includingRegex", r"(?i)\b(ai|artificial intelligence)\s+news\b"),
    "zh_related": ("query", "includingRegex", r"(?i)((^|[^a-z0-9])ai|人工智能)\s*(最新|今日)?(新闻|资讯|快讯|简报|动态)"),
}


def daily_performance(session, start, end, filters=None):
    body = {"startDate": start.isoformat(), "endDate": end.isoformat(),
            "type": "web", "dataState": "final", "dimensions": ["date"]}
    if filters:
        dimension, operator, expression = filters
        body["dimensionFilterGroups"] = [{"filters": [
            {"dimension": dimension, "operator": operator, "expression": expression}]}]
    data = gsc_post(session, ANALYTICS, body)
    return {date.fromisoformat(row["keys"][0]): row for row in data.get("rows", [])
            if row.get("impressions", 0) > 0}


def period_metrics(days, start, end):
    rows = [row for day, row in days.items() if start <= day <= end]
    impressions = sum(row["impressions"] for row in rows)
    clicks = sum(row["clicks"] for row in rows)
    # A missing filtered row may reflect low-volume query suppression. Do
    # not assign it zero position, zero CTR, or an observed zero traffic count.
    return {
        "days_reported": len(rows),
        "clicks": clicks if rows else None, "impressions": impressions if rows else None,
        "ctr": clicks / impressions if rows else None,
        "position": (sum(row["position"] * row["impressions"] for row in rows) / impressions
                     if rows and all(row.get("position") is not None for row in rows) else None),
    }


def ai_search_report(session, now, previous=None, force=False):
    """One site request plus one request per fixed page or query group."""
    if (not force and previous and previous.get("status") in {"ok", "no_final_site_data"}
            and now - timestamp(previous["checked_at"]) < timedelta(hours=12)):
        return previous
    today = now.astimezone(PACIFIC).date()
    # Include the full comparison even when the newest reported date is
    # 21 days old and its previous week begins another 13 days earlier.
    earliest = today - timedelta(days=21)
    site = daily_performance(session, earliest - timedelta(days=13), today - timedelta(days=1))
    result = {"checked_at": now.isoformat(), "type": "web", "data_state": "final",
              "timezone": "America/Los_Angeles", "status": "no_final_site_data"}
    # With date grouping Google omits days with no data. Anchor to the last
    # reported property date so neither comparison includes provisional dates.
    if not site or max(site) < earliest:
        return result
    last = max(site)
    result.update(status="ok", lag_days=(today - last).days)
    series = {"site": site}
    for key, filters in AI_SEARCH_FILTERS.items():
        series[key] = daily_performance(session, last - timedelta(days=13), last, filters)
    for key, end in (("current", last), ("previous", last - timedelta(days=7))):
        start = end - timedelta(days=6)
        result[key] = {"start_date": start.isoformat(), "end_date": end.isoformat(),
                       **{name: period_metrics(rows, start, end) for name, rows in series.items()}}
    return result


def last_ai_search(cursor):
    cursor.execute("SELECT report->'ai_search' AS ai_search FROM search_monitor_private.latest_report WHERE id = 1")
    row = cursor.fetchone()
    return row["ai_search"] if row else None


def search_buckets(session, urls, start, end, hourly):
    # 16 exact, property-owned URLs stay under Google's filter size and row limits.
    expression = "^(" + "|".join(re.escape(url) for url in urls) + ")$"
    dimension = "hour" if hourly else "date"
    data = gsc_post(session, ANALYTICS, {
        "startDate": start.isoformat(), "endDate": end.isoformat(), "type": "web",
        "dataState": "hourly_all" if hourly else "final", "dimensions": ["page", dimension],
        "rowLimit": 25000,
        "dimensionFilterGroups": [{"filters": [{"dimension": "page", "operator": "includingRegex",
                                                "expression": expression}]}],
    })
    first = {}
    for row in data.get("rows", []):
        url, bucket = row["keys"]
        if url in urls and row["impressions"] > 0:
            if hourly:
                bucket = timestamp(bucket).astimezone(timezone.utc).isoformat()
            first[url] = min(first.get(url, bucket), bucket)
    return first


def verify_access(session, url, now):
    # An access probe is not an aged checkpoint and does not enter any rate.
    inspect_url(session, url)
    day = (now.astimezone(PACIFIC) - timedelta(days=4)).date()
    search_buckets(session, {url}, day, day, hourly=False)
    print("Read-only URL Inspection and Search Analytics access verified.", flush=True)


SCHEMA = """
CREATE SCHEMA IF NOT EXISTS search_monitor_private;
REVOKE ALL ON SCHEMA search_monitor_private FROM PUBLIC;
CREATE TABLE IF NOT EXISTS search_monitor_private.leads (
    url text PRIMARY KEY, locale text NOT NULL, title text NOT NULL, published_at timestamptz NOT NULL,
    enrolled_at timestamptz NOT NULL, checkpoints jsonb NOT NULL DEFAULT '{}', analytics jsonb NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS search_monitor_private.cohorts (
    url text NOT NULL REFERENCES search_monitor_private.leads, cohort text NOT NULL,
    observed_at timestamptz NOT NULL, PRIMARY KEY(url, cohort)
);
CREATE TABLE IF NOT EXISTS search_monitor_private.latest_report (
    id integer PRIMARY KEY, generated_at timestamptz NOT NULL, report jsonb NOT NULL
);
ALTER TABLE search_monitor_private.leads ENABLE ROW LEVEL SECURITY;
ALTER TABLE search_monitor_private.cohorts ENABLE ROW LEVEL SECURITY;
ALTER TABLE search_monitor_private.latest_report ENABLE ROW LEVEL SECURITY;
"""


def enroll(cursor, found, now):
    # The caller holds the transaction advisory lock. Freeze both locales in
    # the same transaction, even if tomorrow's archive changes the ranking.
    days = {c for row in found.values() for c in row["cohorts"] if c.startswith(AI_SAMPLE_PREFIX)}
    frozen = set()
    if days:
        cursor.execute("SELECT DISTINCT cohort FROM search_monitor_private.cohorts WHERE cohort = ANY(%s)",
                       (sorted(days),))
        frozen = {r["cohort"] for r in cursor.fetchall()}
    leads, members = [], []
    for url, record in found.items():
        cohorts = [c for c in record["cohorts"] if c not in frozen]
        if cohorts:
            leads.append({"url": url, "locale": record["locale"], "title": record["title"],
                          "published_at": record["published_at"].isoformat()})
            members.extend({"url": url, "cohort": c} for c in cohorts)
    if not leads:
        return
    cursor.execute("""INSERT INTO search_monitor_private.leads (url, locale, title, published_at, enrolled_at)
                      SELECT url, locale, title, published_at, %s FROM jsonb_to_recordset(%s::jsonb)
                      AS incoming(url text, locale text, title text, published_at timestamptz)
                      ON CONFLICT (url) DO NOTHING""", (now, json.dumps(leads)))
    cursor.execute("""INSERT INTO search_monitor_private.cohorts (url, cohort, observed_at)
                      SELECT url, cohort, %s FROM jsonb_to_recordset(%s::jsonb)
                      AS incoming(url text, cohort text)
                      ON CONFLICT DO NOTHING""", (now, json.dumps(members)))


def recent_records(cursor, now):
    cursor.execute("""SELECT l.*, ARRAY(SELECT c.cohort FROM search_monitor_private.cohorts c
                       WHERE c.url=l.url ORDER BY c.cohort) AS cohorts
                       FROM search_monitor_private.leads l WHERE published_at >= %s ORDER BY published_at DESC, url""",
                   (now - timedelta(days=35),))
    return list(cursor.fetchall())


def update_checks(conn, cursor, rows, session):
    failed = 0
    for row in rows:
        for hour in CHECKS:
            if checkpoint_state(row["published_at"], row["checkpoints"], hour, utcnow()) != "due":
                continue
            try:
                result = inspect_url(session, row["url"])
            except GSCError as error:
                if error.status in (401, 403):
                    raise
                failed += 1
                continue
            if timestamp(result["observed_at"]) >= row["published_at"] + timedelta(hours=hour) + GRACE:
                continue
            row["checkpoints"][str(hour)] = result
            cursor.execute("""UPDATE search_monitor_private.leads
                              SET checkpoints=checkpoints || %s::jsonb WHERE url=%s AND NOT (checkpoints ? %s)""",
                           (json.dumps({str(hour): result}), row["url"], str(hour)))
            conn.commit()
    return failed


def update_analytics(conn, cursor, rows, session, now):
    # Revisit both new and delayed Search Analytics data throughout 35 days.
    failed = 0
    # Fetching only hourly buckets would lose delayed reporting and outage recovery.
    today = now.astimezone(PACIFIC).date()
    due = [row for row in rows if not row["analytics"].get("checked_at") or
           now - timestamp(row["analytics"]["checked_at"]) >= timedelta(hours=12)]
    for offset in range(0, len(due), 16):
        chunk = due[offset:offset + 16]
        urls = {row["url"] for row in chunk}
        earliest = min(row["published_at"].astimezone(PACIFIC).date() for row in chunk)
        try:
            dates = search_buckets(session, urls, earliest, today, hourly=False)
            hours = search_buckets(session, urls, max(earliest, today - timedelta(days=7)), today, hourly=True)
        except GSCError as error:
            if error.status in (401, 403):
                raise
            failed += 1
            continue
        updates = []
        for row in chunk:
            url, metrics = row["url"], row["analytics"]
            # Event time and observation time are different. Hourly buckets may still be revised.
            if url in dates:
                metrics["first_final_date_pt"] = dates[url]
            if url in hours:
                metrics["first_observed_hour_utc"] = min(hours[url], metrics.get("first_observed_hour_utc", hours[url]))
            if url in dates or url in hours:
                metrics.setdefault("first_seen_in_api_at", now.isoformat())
            metrics["checked_at"] = now.isoformat()
            updates.append({"url": url, "metrics": metrics})
        cursor.execute("""UPDATE search_monitor_private.leads AS l SET analytics=l.analytics || incoming.metrics
                          FROM jsonb_to_recordset(%s::jsonb) AS incoming(url text, metrics jsonb)
                          WHERE l.url=incoming.url AND (l.analytics->>'checked_at' IS NULL
                          OR (l.analytics->>'checked_at')::timestamptz < %s)""",
                       (json.dumps(updates), now))
        conn.commit()
    return failed


def cohort_report(rows, now):
    rates = {}
    details = []
    for row in rows:
        states = {}
        for hour in CHECKS:
            state = checkpoint_state(row["published_at"], row["checkpoints"], hour, now)
            states[str(hour)] = state
            for locale in ("all", row["locale"]):
                counts = rates.setdefault(locale, {}).setdefault(str(hour), {})
                counts[state] = counts.get(state, 0) + 1
        details.append({**row, "checkpoint_states": states})
    for by_hour in rates.values():
        for counts in by_hour.values():
            denominator = counts.get("indexed", 0) + counts.get("not_indexed", 0)
            counts["measured"] = denominator
            counts["index_rate"] = counts.get("indexed", 0) / denominator if denominator else None
    return {"url_count": len(rows), "cohort_memberships": sum(len(r["cohorts"]) for r in rows),
            "rates_by_locale": rates, "urls": details}


def ai_article_report(rows, now):
    sample = cohort_report(rows, now)
    sample["story_count"] = len({row["url"].rstrip("/").split("/")[-1] for row in rows})
    sample["selection"] = f"Top {AI_SAMPLE_SIZE} AI stories per completed Singapore site publication day"
    sample["checkpoint_window_hours"] = GRACE.total_seconds() / 3600
    for by_hour in sample["rates_by_locale"].values():
        for counts in by_hour.values():
            elapsed = counts["measured"] + counts.get("missed", 0) + counts.get("unknown", 0)
            counts["measurement_coverage"] = counts["measured"] / elapsed if elapsed else None
    return sample


def indexing_weeks(leads, editions, samples, now):
    """Compare two complete publication weeks after the last inspection window closes."""
    cutoff = (now - timedelta(hours=max(CHECKS)) - GRACE).astimezone(SINGAPORE).date()
    weeks = {}
    for key, end in (("current", cutoff), ("previous", cutoff - timedelta(days=7))):
        start = end - timedelta(days=7)
        week = {"start_date": start.isoformat(), "end_date": (end - timedelta(days=1)).isoformat()}
        for name, group in (("leads", leads), ("ai_editions", editions), ("ai_articles", samples)):
            selected = [row for row in group if start <= row["published_at"].astimezone(SINGAPORE).date() < end]
            counts = cohort_report(selected, now)
            del counts["urls"]
            week[name] = counts
        weeks[key] = week
    return weeks


def report(rows, now, mode, ai_search=None):
    leads, editions, samples = [], [], []
    for row in rows:
        lead_cohorts = [c for c in row["cohorts"] if not c.startswith(AI_SAMPLE_PREFIX)]
        if len(lead_cohorts) < len(row["cohorts"]):
            samples.append({**row, "cohorts": [c for c in row["cohorts"] if c.startswith(AI_SAMPLE_PREFIX)]})
        if "ai-edition" in row["cohorts"]:
            editions.append(row)
        elif lead_cohorts:
            leads.append({**row, "cohorts": lead_cohorts})
    return {"as_of_utc": now.isoformat(), "mode": mode, "scope": "Previous 35 days by site publication time",
            **cohort_report(leads, now), "ai_editions": cohort_report(editions, now),
            "ai_articles": ai_article_report(samples, now),
            "indexing_weeks": indexing_weeks(leads, editions, samples, now),
            "ai_search": ai_search or {"status": "unavailable"}}


def summary_table(label, group):
    lines = [f"## {label} ({group['url_count']} URLs)", "",
             "|Locale|Checkpoint|Indexed|Measured|Missed|Unknown|Rate|", "|---|---:|---:|---:|---:|---:|---:|"]
    for locale, by_hour in group["rates_by_locale"].items():
        for hour, counts in by_hour.items():
            rate = counts["index_rate"]
            percent = f"{rate:.0%}" if rate is not None else "—"
            lines.append(f"|{locale}|{hour}h|{counts.get('indexed', 0)}|{counts['measured']}|{counts.get('missed', 0)}|{counts.get('unknown', 0)}|{percent}|")
    return lines


def store_report(conn, cursor, rows, output, mode, ai_search=None):
    now = utcnow()
    data = report(rows, now, mode, ai_search)
    encoded = json.dumps(data, ensure_ascii=False, default=lambda d: d.isoformat(), indent=2)
    cursor.execute("""INSERT INTO search_monitor_private.latest_report VALUES (1,%s,%s)
                      ON CONFLICT(id) DO UPDATE SET generated_at=excluded.generated_at,report=excluded.report""",
                   (now, encoded))
    conn.commit()
    output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(encoded, encoding="utf-8")
    lines = ["# Search visibility", "", f"{data['as_of_utc']} · {data['mode']} · {len(rows)} canonical URLs",
             "", "Each checkpoint uses the following six hours. Missed and unknown results are excluded.",
             "", *summary_table("Lead articles", data), "", *summary_table("Daily AI editions", data["ai_editions"]),
             "", *summary_table("Sample of new AI articles", data["ai_articles"])]
    (output / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    import psycopg2
    from psycopg2.extras import RealDictCursor
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", type=Path, default=Path("web/public"))
    parser.add_argument("--output-dir", type=Path, default=Path("output/search-indexing"))
    parser.add_argument("--discover-only", action="store_true")
    parser.add_argument("--verify-access", action="store_true", help="Probe both read-only APIs once without recording a checkpoint")
    args = parser.parse_args()
    if args.discover_only and args.verify_access:
        parser.error("--verify-access requires Google measurement mode")
    now = utcnow()
    found = discover(args.public, now)
    conn = psycopg2.connect(os.environ["INBRIEF_SUPABASE_DB_URL"], connect_timeout=20)
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            # Safe with both direct and transaction-pooled Supabase connections.
            cursor.execute("SELECT pg_advisory_xact_lock(815746313)")
            cursor.execute(SCHEMA)
            enroll(cursor, found, now)
            conn.commit()
            rows = recent_records(cursor, now)
            previous = last_ai_search(cursor)
            ai_search = {**previous, "status": "stale"} if previous else None
            # Release the transaction before potentially slow API requests.
            conn.commit()
            mode = "discovery_only" if args.discover_only else "google_measured"
            try:
                if not args.discover_only:
                    session = make_session()
                    if args.verify_access:
                        if not rows:
                            raise ValueError("No published lead to inspect")
                        verify_access(session, rows[0]["url"], now)
                    failed = update_checks(conn, cursor, rows, session)
                    failed += update_analytics(conn, cursor, rows, session, now)
                    ai_search = ai_search_report(session, now, previous, force=args.verify_access)
                    if failed:
                        raise RuntimeError("Retryable measurement errors")
            except Exception:
                conn.rollback()
                store_report(conn, cursor, recent_records(cursor, now), args.output_dir, "google_measurement_incomplete", ai_search)
                raise
            store_report(conn, cursor, recent_records(cursor, now), args.output_dir, mode, ai_search)
            print("Search visibility cohort and private report saved.", flush=True)
    finally:
        conn.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # DB/auth exception messages may contain private connection or response details.
        message = str(error) if isinstance(error, GSCError) else type(error).__name__
        raise SystemExit(f"Search visibility monitor failed: {message}") from None
