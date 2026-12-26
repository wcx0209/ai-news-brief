"""Build bilingual timelines from the stories selected for AI editions."""

import re
from datetime import datetime, timedelta
from itertools import groupby
from urllib.parse import urlsplit

from ai_topic_notes import EDITED_AT, NOTES


NAMES = {
    "openai": "OpenAI", "anthropic": "Anthropic", "gemini": "Gemini", "deepseek": "DeepSeek",
    "qwen": "Qwen", "mistral": "Mistral", "nvidia": "NVIDIA",
}
_TITLES = {
    "openai": ("OpenAI & ChatGPT News", "OpenAI 与 ChatGPT 新闻"),
    "anthropic": ("Anthropic & Claude News", "Anthropic 与 Claude 新闻"),
    "gemini": ("Google Gemini News", "谷歌 Gemini 新闻"),
    "deepseek": ("DeepSeek News", "DeepSeek 最新进展"),
    "qwen": ("Alibaba Qwen News", "阿里通义千问 Qwen 新闻"),
    "mistral": ("Mistral AI News", "Mistral AI 新闻"),
    "nvidia": ("NVIDIA AI News", "英伟达 NVIDIA 人工智能新闻"),
}
_PAGE_TITLES = {
    "openai": ("OpenAI News — ChatGPT Updates & Model Releases", "OpenAI 最新消息｜ChatGPT 更新与模型发布时间线"),
    "anthropic": ("Anthropic News — Claude Releases & Research", "Anthropic 最新消息｜Claude 版本更新与研究进展"),
    "gemini": ("Google Gemini News — Models, Apps & API Updates", "谷歌 Gemini 最新消息｜模型、应用与 API 更新"),
    "deepseek": ("DeepSeek News — Model Releases & Benchmarks", "DeepSeek 深度求索最新消息｜模型发布与评测"),
}
# Only label an original publication when both the editorial classification
# and the exact publisher host agree. A partner's release is not the vendor's.
_PUBLISHERS = {
    "openai": {"openai.com", "www.openai.com"},
    "anthropic": {"anthropic.com", "www.anthropic.com"},
    "gemini": {"blog.google", "deepmind.google", "research.google", "developers.googleblog.com"},
    "deepseek": {"api-docs.deepseek.com", "www.deepseek.com"},
    "qwen": {"qwenlm.github.io", "qwen.ai"},
    "mistral": {"mistral.ai"},
    "nvidia": {"blogs.nvidia.com", "developer.nvidia.com", "nvidianews.nvidia.com"},
}
_HEADLINES = {
    "openai": r"OpenAI|ChatGPT|GPT-\d+(?:\.\d+)?[a-z]?",
    "anthropic": r"Anthropic|Claude",
    "gemini": r"Gemini",
    "deepseek": r"DeepSeek|深度求索",
    "qwen": r"Qwen(?:\d+(?:\.\d+)?)?|通义千问",
    "mistral": r"Mistral|Voxtral|Clipstral|Mixtral",
    "nvidia": r"NVIDIA|英伟达",
}
_PATTERNS = {
    slug: re.compile(rf"(?<![a-z0-9])(?:{pattern})(?![a-z0-9])", re.I)
    for slug, pattern in _HEADLINES.items()
}
_CONTEXT = {
    "anthropic": r"Anthropic|Claude\s*(?:Code|Opus|Sonnet|Haiku|Fable|\d)|克劳德模型",
    "gemini": r"Google|谷歌|DeepMind|Gemini\s*(?:API|App|Flash|Pro\b|Nano|Omni|Notebook|\d)",
    "mistral": r"Mistral\s*(?:AI|\d|Large|Small|Medium|Studio)|Voxtral|Clipstral|Mixtral|大模型",
}
_INTRO = {
    "openai": ("Follow OpenAI and ChatGPT from model announcements to product launches and partnerships.",
               "从模型发布到产品上线与商业合作，按日期追踪 OpenAI 与 ChatGPT 的进展。"),
    "anthropic": ("Compare Claude model releases, changes to safeguards and research from Anthropic with coverage from other sources. Browse by date and check the original reports.",
                  "Claude 更新了什么？按日期查看 Anthropic 的模型发布、安全限制与研究进展，对照媒体报道和原文，了解哪些变化会影响实际使用。"),
    "gemini": ("Follow Google Gemini model releases, API changes and new features across Google products.",
               "按日期查看谷歌 Gemini 的模型发布、API 变化和产品功能更新。"),
    "deepseek": ("Follow DeepSeek model releases, independent evaluations and developer adoption.",
                 "按日期回看 DeepSeek（深度求索）的模型发布、独立评测和开发者应用。"),
    "qwen": ("Track Alibaba’s Qwen models from release to support in local AI tools and multimodal applications.",
             "从模型发布到本地工具适配，追踪通义千问的版本变化、开放权重与多模态应用。"),
    "mistral": ("Track Mistral AI’s open models, speech recognition tools and products for enterprise developers.",
                "追踪 Mistral AI 的开放模型、语音识别工具和面向企业开发者的产品更新。"),
    "nvidia": ("Follow NVIDIA’s AI chips, local computing systems and software releases alongside cloud and supply chain news.",
               "关注英伟达的 AI 芯片、本地计算设备和软件更新，以及云服务与供应链的变化。"),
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


def modified_at(records):
    """Keep the topic's structured data and sitemap stable between actual edits."""
    edited = max(EDITED_AT, max(row["site_published"] for row in records))
    for record in records:
        review = (record.get("evidence") or {}).get("reviewed_at")
        if review:
            reviewed = datetime.fromisoformat(str(review).replace("Z", "+00:00"))
            if reviewed.tzinfo:
                edited = max(edited, reviewed)
    return edited


def publisher_reports(slug, records, locale, archive):
    """Show up to three dated first-party reports with links to both versions."""
    links, seen = [], set()
    esc = archive.esc
    for row in records:
        if ((row.get("evidence") or {}).get("type") != "official_release"
                or row.get("date_basis") != "source_published" or not row.get("source_published")):
            continue
        url = archive.safe_url(row["url"])
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.netloc not in _PUBLISHERS.get(slug, ())
                or url in seen):
            continue
        seen.add(url)
        day = row["published"].astimezone(archive.LOCAL_TZ).date()
        date = row["source_published"].astimezone(archive.LOCAL_TZ).date()
        path = archive.article_path(locale, day, row)
        links.append(f'<li><a href="{esc(path)}">{esc(archive.clean_text(row[locale]["title"]))}</a>'
                     f'<span class="topic-source"><time datetime="{date}">{date}</time> · '
                     f'{_source_link(row, archive)}</span></li>')
        if len(links) == 3:
            break
    if not links:
        return ""
    label = "From the company" if locale == "en" else "厂商原文"
    return (f'<section class="topic-timeline" id="company-reports"><h2>{label}</h2>'
            f'<div class="topic-day"><h3>{esc(NAMES[slug])}</h3><ul>{"".join(links)}</ul></div></section>')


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


def _source_link(record, archive):
    label = archive.esc(record["source"])
    source = archive.safe_url(record["url"])
    if source == "#":
        return label
    return f'<a href="{archive.esc(source)}" rel="noopener noreferrer" target="_blank">{label} ↗</a>'


def _background(slug, records, locale, archive):
    """Keep evidence, publisher links and editorial text together or omit all three."""
    note = NOTES.get(slug)
    if not note:
        return "", None
    en = locale == "en"
    title, body = note.en if en else note.zh
    esc = archive.esc
    by_source = {archive.safe_url(row["url"]).rstrip("/"): row for row in records}
    citations, links = [], []
    for source in note.sources:
        row = by_source.get(source.rstrip("/"))
        if not row:
            return "", None
        citation = archive.source_citation(row).get("citation", {})
        if not citation.get("datePublished"):
            return "", None
        citations.append(citation)
        published = row["source_published"].astimezone(archive.LOCAL_TZ)
        path = archive.article_path(locale, row["published"].astimezone(archive.LOCAL_TZ).date(), row)
        links.append(f'<li><a href="{esc(path)}">{esc(archive.clean_text(row[locale]["title"]))}</a>'
                     f'<div><time datetime="{published.isoformat()}">{published:%Y-%m-%d}</time> · '
                     f'{_source_link(row, archive)}</div></li>')
    label = "Editorial comparison" if en else "编辑对读"
    block = (f'<section id="comparison" class="topic-comparison"><p class="section-index">{label}</p>'
             f'<h2>{esc(title)}</h2><p>{esc(body)}</p><ul>{"".join(links)}</ul></section>')
    return block, {"@type": "WebPageElement", "name": title, "text": body, "citation": citations}


def _latest(row, day, locale, archive):
    esc = archive.esc
    link = archive.article_path(locale, day, row)
    heading = "Latest in this timeline" if locale == "en" else "最近收录"
    preview = archive.archive_excerpt(row[locale], locale)
    label = archive.CATEGORY_LABELS[locale].get(row["category"])
    tag = f" · {esc(label)}" if label else ""
    return (f'<section class="topic-latest"><p class="section-index">{heading}{tag}</p>'
            f'<h2><a href="{esc(link)}">{esc(archive.clean_text(row[locale]["title"]))}</a></h2>'
            f'<div class="topic-source"><time datetime="{day}">{day}</time> · {_source_link(row, archive)}</div>'
            + (f'<p>{esc(preview)}</p>' if preview else "") + '</section>')


def render(output, locale, topics, archive):
    en = locale == "en"
    other = "zh" if en else "en"
    esc = archive.esc
    for slug, records in topics.items():
        title = _TITLES[slug][0 if en else 1]
        description = _INTRO[slug][0 if en else 1]
        path = archive.topic_path(locale, slug)
        canonical = archive.SITE + path
        alternate = archive.SITE + archive.topic_path(other, slug)
        days = [row["published"].astimezone(archive.LOCAL_TZ).date() for row in records]
        entries = []
        timeline = []
        for day, batch in groupby(zip(days, records), key=lambda pair: pair[0]):
            label = day.strftime("%B %-d, %Y" if en else "%Y 年 %-m 月 %-d 日")
            timeline.append(f'<div class="topic-day"><h3><a href="{archive.daily_brief_path(locale, day)}">'
                            f'<time datetime="{day}">{label}</time></a></h3><ul>')
            for _, row in batch:
                headline = archive.clean_text(row[locale]["title"])
                url = archive.article_path(locale, day, row)
                timeline.append(f'<li><a href="{esc(url)}">{esc(headline)}</a>'
                                f'<span class="topic-source">{_source_link(row, archive)}</span></li>')
                entries.append({"@type": "ListItem", "position": len(entries) + 1,
                                "url": archive.SITE + url, "name": headline})
            timeline.append("</ul></div>")

        nav = [f'<a href="{archive.field_path(locale, "ai")}">{"Latest AI news" if en else "最新 AI 新闻"}</a>',
               f'<a href="{archive.daily_brief_path(locale)}">{"Daily editions" if en else "AI 日报"}</a>',
               f'<a href="#timeline">{"Timeline" if en else "时间线"} ↓</a>']
        reports = publisher_reports(slug, records, locale, archive)
        if reports:
            nav.append(f'<a href="#company-reports">{"From the company" if en else "厂商原文"} ↓</a>')
        nav.extend(f'<a href="{archive.topic_path(locale, key)}">{label}</a>'
                   for key, label in NAMES.items() if key != slug and key in topics)
        note, part = _background(slug, records, locale, archive)
        edited = modified_at(records).astimezone(archive.LOCAL_TZ)
        updated = "Updated" if en else "更新于"
        period = f'<time datetime="{edited.isoformat()}">{edited:%Y-%m-%d} SGT</time>'
        section = "AI news by topic" if en else "AI 新闻专题"
        counts = ("Reports can cover the same event. Dates use Singapore time." if en
                  else "同一事件可能有多篇报道。日期按新加坡时间计算。")
        body = (f'<section class="archive-hero archive-explore-hero"><p class="section-index">{section} · {updated} {period}</p>'
                f'<h1>{esc(title)}</h1><p>{esc(description)}</p></section>'
                f'<nav class="archive-period-nav topic-nav">{"".join(nav)}</nav>'
                f'<div class="topic-overview">{_latest(records[0], days[0], locale, archive)}{note}</div>{reports}'
                f'<section id="timeline" class="topic-timeline"><h2>{"News timeline" if en else "报道时间线"}</h2>'
                f'<p>{_comparison(days, locale)} {counts}</p>{"".join(timeline)}</section>')
        structured = {
            "@context": "https://schema.org", "@type": "CollectionPage", "name": title,
            "description": description, "url": canonical, "inLanguage": archive.COPY[locale]["lang"],
            "dateModified": edited.isoformat(),
            "about": {"@type": "Thing", "name": NAMES[slug]},
            "isPartOf": {"@type": "CollectionPage", "url": archive.SITE + archive.field_path(locale, "ai")},
            "mainEntity": {"@type": "ItemList", "numberOfItems": len(entries), "itemListElement": entries},
        }
        if part:
            structured["hasPart"] = {**part, "url": canonical + "#comparison"}
        target = output / path.strip("/") / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        page_title = _PAGE_TITLES.get(slug, (f"{title} — Timeline", f"{title}｜时间线"))[0 if en else 1]
        page = archive.page_shell(locale, f'{page_title} | {archive.COPY[locale]["brand"]}',
                                  description, canonical, alternate, body, structured)
        # Keep the cache key for non-topic archive pages unchanged.
        page = page.replace('/archive.css?v=11"', '/archive.css?v=11-topics-1"', 1)
        target.write_text(page, encoding="utf-8")
