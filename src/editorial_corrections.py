"""Reviewed bilingual copy and explicit disclosures supplied by source articles."""

from functools import lru_cache
import json
from pathlib import Path
import re
from urllib.parse import urlsplit


@lru_cache(maxsize=1)
def reviewed_articles():
    path = Path(__file__).resolve().parents[1] / "config" / "editorial-revisions.json"
    return json.loads(path.read_text(encoding="utf-8"))


def reviewed_article(item):
    try:
        parts = urlsplit(str(item.get("url") or ""))
    except ValueError:
        return {}
    if parts.scheme != "https":
        return {}
    return reviewed_articles().get(f"https://{parts.netloc.lower()}{parts.path.rstrip('/')}/", {})


def apply_reviewed_copy(item, review):
    for locale in ("en", "zh"):
        if locale not in review:
            continue
        fields = dict(item.get(locale) or {})
        fields.update(title=review[locale]["title"], summary=review[locale]["summary"])
        for name in ("full", "full_summary", "long_summary"):
            if name in fields:
                fields[name] = review[locale]["full"]
        item[locale] = fields


def source_disclosure(text, title=""):
    """Recognize publisher labels at the start of supplied source material."""
    lines = [line.strip(" \t#*") for line in str(text or "")[:1800].splitlines() if line.strip()][:12]
    title_label = re.match(r"^\s*(?:\[(?:sponsored(?: content)?|赞助内容)\]|(?:sponsored content|sponsored post|赞助内容)[:：])", str(title or ""), re.I)
    label = re.compile(r"^(?:sponsored(?: content| post| article)?|advertorial|赞助内容|广告专栏)$", re.I)
    sponsor_line = re.compile(r"^(?:sponsored by|赞助方[:：])\s*(.{1,80})$", re.I)
    sponsor = next((m[1].strip() for line in lines[:6] if (m := sponsor_line.fullmatch(line))), "")
    if not (sponsor or title_label or any(label.fullmatch(line) for line in lines[:6])):
        return {}
    def credit(pattern):
        for line in lines:
            m = re.fullmatch(pattern, line, re.I)
            if m and len(m[1].split()) <= 9 and not re.search(r"[<>{}|\[\]]|https?://", m[1]):
                return m[1].strip(" .。")
        return ""
    return {k: v for k, v in {
        "type": "sponsored_content",
        "sponsor": credit(r"(?:Sponsored by\s+|Provided by\s+|赞助方[:：]\s*)(.{1,80})"),
        "author": credit(r"(?:By\s+|作者[:：]\s*)(.{1,80})"),
    }.items() if v}


def disclose_summaries(fields, disclosure):
    """A fixed bilingual prefix preserves the disclosure in the existing database columns."""
    if not disclosure:
        return
    for locale, opening, sponsor, author in (
        ("en", "Sponsored content.", "Sponsor", "Author"),
        ("zh", "赞助内容。", "赞助方", "作者"),
    ):
        segments = []
        for key, label in (("sponsor", sponsor), ("author", author)):
            if name := disclosure.get(key):
                segments.append(f"{label}: {name}" if locale == "en" else f"{label}：{name}")
        prefix = opening + (" [" + " · ".join(segments) + "]" if segments else "")
        for key in (f"summary_{locale}", f"long_summary_{locale}"):
            if fields.get(key) and not fields[key].startswith(prefix):
                fields[key] = prefix + " " + fields[key]


def stored_disclosure(item):
    # This is the prefix written to the English summary at collection time.
    summary = str((item.get("en") or {}).get("summary") or "")
    if not summary.startswith("Sponsored content."):
        return {}
    disclosure = {"type": "sponsored_content"}
    details = re.match(r"^Sponsored content\. \[([^\[\]\r\n]{1,200})\]", summary)
    if details:
        for value in details[1].split(" · "):
            key, _, name = value.partition(": ")
            if key in {"Sponsor", "Author"} and name:
                disclosure[key.lower()] = name
    return disclosure
