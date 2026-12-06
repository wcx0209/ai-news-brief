"""Build bilingual timelines from the stories selected for AI editions."""

import re
from datetime import timedelta
from itertools import groupby


NAMES = {"openai": "OpenAI", "anthropic": "Anthropic", "gemini": "Gemini", "deepseek": "DeepSeek"}
_HEADLINES = {
    "openai": r"OpenAI|ChatGPT|GPT-\d+(?:\.\d+)?[a-z]?",
    "anthropic": r"Anthropic|Claude",
    "gemini": r"Gemini",
    "deepseek": r"DeepSeek|深度求索",
}
_PATTERNS = {
    slug: re.compile(rf"(?<![a-z0-9])(?:{pattern})(?![a-z0-9])", re.I)
    for slug, pattern in _HEADLINES.items()
}
_CONTEXT = {
    "anthropic": r"Anthropic|Claude\s*(?:Code|Opus|Sonnet|Haiku|Fable|\d)|克劳德模型",
    "gemini": r"Google|谷歌|DeepMind|Gemini\s*(?:API|App|Flash|Pro\b|Nano|Omni|Notebook|\d)",
}
_INTRO = {
    "openai": ("Follow OpenAI and ChatGPT from model announcements to product launches and partnerships.",
               "从模型发布到产品上线与商业合作，按日期追踪 OpenAI 与 ChatGPT 的进展。"),
    "anthropic": ("Track Anthropic’s research, Claude releases and how people put the models to work.",
                  "按日期追踪 Anthropic 的研究、Claude 版本更新和实际应用。"),
    "gemini": ("Follow Google Gemini model releases, API changes and new features across Google products.",
               "按日期查看谷歌 Gemini 的模型发布、API 变化和产品功能更新。"),
    "deepseek": ("Follow DeepSeek model releases, independent evaluations and developer adoption.",
                 "按日期回看 DeepSeek（深度求索）的模型发布、独立评测和开发者应用。"),
}


def collect(records):
    """Require an explicit headline match. Disambiguate names using article context."""
    topics = {}
    for record in sorted(records, key=lambda row: row["published"], reverse=True):
        headline = " ".join(record[lang]["title"] for lang in ("en", "zh"))
        for slug, pattern in _PATTERNS.items():
            if not pattern.search(headline):
                continue
            if slug in _CONTEXT:
                context = " ".join([headline, record["source"], record["en"]["summary"], record["zh"]["summary"]])
                if not re.search(_CONTEXT[slug], context, re.I):
                    continue
            topics.setdefault(slug, []).append(record)
    return topics


def _comparison(days, locale):
    end = days[0]
    start = end - timedelta(days=6)
    previous = start - timedelta(days=7)
    recent_count = sum(day >= start for day in days)
    previous_count = sum(previous <= day < start for day in days)
    if locale == "en":
        return (f"From {start:%b %-d, %Y} to {end:%b %-d, %Y}, this archive includes "
                f"{recent_count} {'report' if recent_count == 1 else 'reports'}, "
                f"compared with {previous_count} in the previous seven days.")
    return (f"{start:%Y年%-m月%-d日}至{end:%Y年%-m月%-d日}，本站收录相关报道 {recent_count} 篇，"
            f"此前七天收录 {previous_count} 篇。")


def render(output, locale, topics, archive):
    en = locale == "en"
    other = "zh" if en else "en"
    esc = archive.esc
    for slug, records in topics.items():
        name = NAMES[slug]
        title = f"{name} News & Timeline" if en else f"{name} 新闻与时间线"
        description = _INTRO[slug][0 if en else 1]
        path = archive.topic_path(locale, slug)
        canonical = archive.SITE + path
        alternate = archive.SITE + archive.topic_path(other, slug)
        days = [row["published"].astimezone(archive.LOCAL_TZ).date() for row in records]
        entries = []
        timeline = []
        for day, batch in groupby(zip(days, records), key=lambda pair: pair[0]):
            label = day.strftime("%B %-d, %Y" if en else "%Y 年 %-m 月 %-d 日")
            timeline.append(f'<h2><a href="{archive.daily_brief_path(locale, day)}"><time datetime="{day}">{label}</time></a></h2><ul>')
            for _, row in batch:
                headline = archive.clean_text(row[locale]["title"])
                url = archive.article_path(locale, day, row)
                source = esc(row["source"])
                original = archive.safe_url(row["url"])
                if original != "#":
                    source = f'<a href="{esc(original)}" rel="noopener noreferrer" target="_blank">{source} ↗</a>'
                timeline.append(f'<li><a href="{esc(url)}">{esc(headline)}</a> · {source}</li>')
                entries.append({"@type": "ListItem", "position": len(entries) + 1,
                                "url": archive.SITE + url, "name": headline})
            timeline.append("</ul>")
        nav = [f'<a href="{archive.field_path(locale, "ai")}">{"AI news" if en else "AI 新闻"}</a>',
               f'<a href="{archive.daily_brief_path(locale)}">{"Daily editions" if en else "AI 日报"}</a>']
        nav.extend(f'<a href="{archive.topic_path(locale, key)}">{label}</a>'
                   for key, label in NAMES.items() if key != slug and key in topics)
        body = (f'<section class="archive-hero archive-explore-hero"><h1>{title}</h1><p>{description}</p></section>'
                f'<nav class="archive-period-nav">{"".join(nav)}</nav>'
                f'<section class="archive-prose"><p class="archive-results-count">{_comparison(days, locale)}</p>'
                f'{"".join(timeline)}</section>')
        structured = {
            "@context": "https://schema.org", "@type": "CollectionPage", "name": title,
            "description": description, "url": canonical, "inLanguage": archive.COPY[locale]["lang"],
            "dateModified": max(row["site_published"] for row in records).isoformat(),
            "mainEntity": {"@type": "ItemList", "numberOfItems": len(entries), "itemListElement": entries},
        }
        target = output / path.strip("/") / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(archive.page_shell(locale, f'{title} | {archive.COPY[locale]["brand"]}',
                                             description, canonical, alternate, body, structured), encoding="utf-8")
