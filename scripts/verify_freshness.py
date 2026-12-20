"""Read-only production smoke test. No storage or model credentials required."""
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import Request, urlopen

SITE = "https://polyemergence.com"


def read(path):
    req = Request(SITE + path, headers={"User-Agent": "PolyEmergence/1.0 (public feed check)"})
    with urlopen(req, timeout=15) as response:
        if response.status != 200:
            raise ValueError(f"{path} HTTP {response.status}")
        return response.read().decode("utf-8")


def iso(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def verify_export(generated, now, expected, last_slot):
    if generated > now + timedelta(minutes=1):
        raise ValueError("Future-dated feed export")
    if generated < now - timedelta(hours=24):
        raise ValueError("Public feed has not refreshed for over a day")
    if generated < max(expected, last_slot) and now - expected >= timedelta(minutes=20):
        raise ValueError("The last successful collection has not reached the public feed")


def inspect(fetch=read):
    # A story can roll off as successive endpoints are fetched. Retry if so.
    start = datetime.now(timezone.utc)
    dates = []
    latest = json.loads(fetch("/data/latest.json"))
    expected_export = json.loads(Path("web/public/data/latest.json").read_text(encoding="utf-8"))["generated_at"]
    last_slot = Path("config/daily-last-success.txt").read_text(encoding="utf-8").strip()
    verify_export(iso(latest["generated_at"]), start, iso(expected_export), iso(last_slot))
    expected = {str(item["id"]) for item in latest["items"] if item.get("domain") == "ai"}
    dates.extend(iso(i.get("source_published_at") or i["published_at"]) for i in latest["items"])
    for lang in ("en", "zh"):
        path = f"/{lang}/fields/ai/"
        markup = fetch(path)
        if "<html" not in markup or re.search(r'<meta\b(?=[^>]*name="(?:robots|googlebot)")[^>]*\bnoindex\b', markup, re.I):
            raise ValueError(f"{path} missing or not indexable")
        html_ids = re.findall(r'data-story-id="([^"]+)"', markup)
        rss = ET.fromstring(fetch(path + "feed.xml"))
        if rss.tag != "rss":
            raise ValueError(f"{lang} invalid RSS")
        items = rss.findall("./channel/item")
        rss_ids = [i.findtext("link").rstrip("/").split("/")[-1] for i in items]
        dates.extend(parsedate_to_datetime(i.findtext("pubDate")) for i in items)
        if set(html_ids) != expected or set(rss_ids) != expected:
            raise ValueError(f"{lang} AI stories differ across HTML ({len(html_ids)}), RSS ({len(rss_ids)}) and JSON ({len(expected)})")
    news = ET.fromstring(fetch("/news-sitemap.xml"))
    if news.tag != "{http://www.sitemaps.org/schemas/sitemap/0.9}urlset":
        raise ValueError("Unexpected news sitemap format")
    dates.extend(iso(node.findtext(".//{*}publication_date")) for node in news)
    end = datetime.now(timezone.utc)
    if any(not start - timedelta(hours=48, seconds=1) <= d <= end for d in dates):
        raise ValueError("Found an expired or future-dated story")
    return (f"Last export {latest['generated_at']}. {len(latest['items'])} current stories. "
            f"Both languages agree on {len(expected)} AI stories. {len(news)} Google News URLs within 48 hours.")


if __name__ == "__main__":
    try:
        result = inspect()
    except (ValueError, OSError, ET.ParseError):
        time.sleep(15)
        result = inspect()
    print(result)
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            print(result, file=out)
