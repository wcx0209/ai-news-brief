"""Pure public weekly-edition SSR, with no collection or publishing effects."""

from collections.abc import Mapping
from datetime import date, datetime, timedelta, timezone
from html import escape
import json
import re
from urllib.parse import unquote, urlsplit

from source_images import normalize_source_url
from weekly_editorial import REGISTERED_DOMAINS
from weekly_reading import event_index, related_events
from editorial_domains import domains
from weekly_seo import compact_weekly_period, weekly_cover_path, weekly_heading, weekly_meta_title, weekly_topic


SITE = "https://polyemergence.com"
SGT = timezone(timedelta(hours=8))
COPY = {
    "en": {
        "lang": "en", "brand": "Polyemergence", "home": "Fields", "weekly": "Weekly", "archive": "Archive", "method": "Method", "feedback": "Feedback",
        "skip": "Skip to content", "navigation": "Primary navigation", "language": "Change language",
        "index_title": "Weekly Tech News & Analysis", "index_dek": "Explore our weekly editions on emerging technologies, with editorial interpretation, original sources and uncertainty kept in view.",
        "issue_title": "Weekly Tech News & Analysis", "ai": "AI-assisted weekly", "period": "Coverage period",
        "published": "Weekly edition published", "modified": "Updated", "timezone": "Time zone",
        "latest": "Latest edition", "history": "Earlier editions", "read": "Read this edition", "all": "All weekly editions",
        "no_editions": "No weekly editions have been published here yet.", "no_history": "This is the first available edition.",
        "missing": "Not provided", "untitled": "Title not provided", "empty": "No entries were supplied for this section.",
        "synthesis": "What this selection suggests", "signal": "Signals worth noticing", "structure": "How the landscape may change",
        "consequence": "What it could mean for readers", "limits": "What we cannot conclude yet",
        "scope": "Editorial interpretation of this selection, not an industry-wide measurement or a certain forecast.",
        "insufficient": "Insufficient evidence in this selection", "interpretation_sources": "Sources for this interpretation",
        "lead": "This week's selection", "main": "Main events", "signals": "Signals to watch",
        "signals_note": "These are leads to examine, not established trends or a maturity classification.",
        "what": "What changed · reported facts", "why": "Why it matters · editorial judgment", "uncertainty": "Uncertainty and unverified points",
        "uncertainty_missing": "No uncertainty statement was supplied. This does not establish certainty.",
        "sources": "Sources and archived briefs", "source_missing": "This reference was not found in the supplied source catalog",
        "no_sources": "No traceable source references were supplied for this passage.", "source": "Source", "source_published": "Original publication",
        "domain": "Field", "original": "Read original", "archived": "Archived brief", "unsafe_original": "Original link unavailable or unsafe", "unsafe_archive": "Archive link unavailable or unsafe", "supplement_no_archive": "Supplementary source; no site archive",
        "follow": "Historical follow-up", "follow_available": "Historical comparisons supplied", "follow_unavailable": "No historical comparison available for this edition",
        "follow_unknown": "Historical-comparison availability was not specified", "watch": "What to watch next",
        "coverage": "Selection coverage", "qualified": "Qualified items", "selected": "Selected items",
        "coverage_note": "These counts describe the supplied selection, not industry activity or momentum.",
        "process": "How this was produced", "process_note": "AI-assisted synthesis based on existing news summaries. This page does not claim human editorial review or independent fact-checking. Reported facts remain attributed to the linked sources; interpretations and uncertainty are identified separately.",
        "publisher": "Published by PolyEmergence, a sole proprietorship in Singapore.", "standards": "Editorial standards", "corrections": "Corrections",
        "by": "By", "contents": "In this edition", "fields": "Selected fields", "field_archive": "archive", "cover": "Edition topic cover",
        "fields_note": "Coverage of fields with qualifying events · {selected}/{qualified}",
        "supplements": "More from the same week",
        "supplements_note": "These archive links add context from other fields. The coverage table counts the original selection.",
    },
    "zh": {
        "lang": "zh-Hans", "brand": "多重涌现", "home": "领域", "weekly": "周报", "archive": "归档", "method": "方法", "feedback": "反馈",
        "skip": "跳到正文", "navigation": "主导航", "language": "切换语言",
        "index_title": "科技周报", "index_dek": "按周梳理新兴科技进展，保留编辑解读、原始出处与尚未确定的边界。",
        "issue_title": "科技周报", "ai": "AI 辅助周报", "period": "选材周期",
        "published": "周报发布时间", "modified": "更新于", "timezone": "时区",
        "latest": "最新一期", "history": "往期周报", "read": "阅读本期", "all": "全部周报",
        "no_editions": "这里暂未发布周报。", "no_history": "这是目前可阅读的第一期。",
        "missing": "未提供", "untitled": "标题未提供", "empty": "本节未提供具体条目。",
        "synthesis": "这周看出了什么", "signal": "值得留意的信号", "structure": "可能改变的格局",
        "consequence": "对读者意味着什么", "limits": "还不能确定什么",
        "scope": "基于本期选材的编辑解读，不代表全行业统计或确定预测。",
        "insufficient": "现有选材不足以支持这一判断", "interpretation_sources": "本段依据",
        "lead": "本周选材主线", "main": "主要事件", "signals": "值得跟踪的信号",
        "signals_note": "这些条目是待观察线索，不代表已经形成行业趋势，也不据此判定技术成熟度。",
        "what": "发生了什么 · 事实摘要", "why": "为何重要 · 编辑判断", "uncertainty": "未验证事项与不确定性",
        "uncertainty_missing": "未提供不确定性说明；这不代表不存在不确定性。",
        "sources": "出处与归档摘要", "source_missing": "提供的来源目录中未找到此引用",
        "no_sources": "此段未提供可追溯的来源引用。", "source": "来源", "source_published": "原文发布时间",
        "domain": "领域", "original": "阅读原文", "archived": "本站归档摘要", "unsafe_original": "原文链接不可用或不安全", "unsafe_archive": "归档链接不可用或不安全", "supplement_no_archive": "补充来源，尚无本站归档",
        "follow": "历史跟踪", "follow_available": "已提供历史对照", "follow_unavailable": "本期暂无可用历史对照",
        "follow_unknown": "是否具备历史对照尚未说明", "watch": "接下来关注什么",
        "coverage": "本期选材覆盖", "qualified": "合格候选数", "selected": "入选数",
        "coverage_note": "这些计数仅描述本期选材，不代表行业热度或发展速度。",
        "process": "制作与核验说明", "process_note": "本周报使用 AI 辅助综合已有新闻摘要，不声称已经过人工编辑审阅或独立事实核查。事实摘要保留来源归属，编辑判断与不确定性分别列明；请通过所列原文核实。",
        "publisher": "由在新加坡以独资形式经营的 PolyEmergence 发布。", "standards": "编辑标准", "corrections": "纠错记录",
        "by": "作者机构", "contents": "本期目录", "fields": "本期入选领域", "field_archive": "归档", "cover": "本期主题封面",
        "fields_note": "本周有 {qualified} 个领域的事件达到选材标准，其中 {selected} 个领域入选。",
        "supplements": "同期补读",
        "supplements_note": "以下报道从同期归档中补选，方便查阅其他领域的进展。选材统计沿用原刊数据。",
    },
}


def _obj(value):
    return value if isinstance(value, Mapping) else {}


def _text(value, default=""):
    return value.strip() if isinstance(value, str) and value.strip() else default


def _esc(value):
    return escape(str(value), quote=True)


def _rows(value):
    return [row for row in value if isinstance(row, Mapping)] if isinstance(value, (list, tuple)) else []


def _locale(locale):
    if locale not in COPY:
        raise ValueError("locale must be en or zh")
    return locale


def _edition_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("weekly edition id must be YYYY-MM-DD")
    date.fromisoformat(value)
    return value


def _timestamp(value):
    try:
        parsed = datetime.fromisoformat(_text(value).replace("Z", "+00:00"))
        return parsed if parsed.tzinfo is not None else None
    except (TypeError, ValueError, OverflowError):
        return None


def _date(value, locale):
    try:
        return date.fromisoformat(_text(value)[:10]).isoformat()
    except (ValueError, TypeError):
        return COPY[locale]["missing"]


def _time(value, locale):
    parsed = _timestamp(value)
    return parsed.astimezone(SGT).strftime("%Y-%m-%d %H:%M SGT") if parsed else COPY[locale]["missing"]


def _period(payload, locale):
    return _date(payload.get("week_start"), locale) + " — " + _date(payload.get("week_end"), locale)


def _path(locale, identifier=None):
    return f"/{locale}/weekly/" + (identifier + "/" if identifier else "")


def _json_ld(value):
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":"))
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def _sources_index(payload):
    result = {}
    for row in _rows(payload.get("sources")):
        identifier = _text(row.get("id"))
        if identifier and identifier not in result:
            result[identifier] = row
    return result


def _source_time(row, locale):
    value = row.get("published_at")
    precision = _text(row.get("date_precision")).lower()
    if precision in {"day", "date", "day_only"} or re.fullmatch(r"\d{4}-\d{2}-\d{2}", _text(value)):
        return _date(value, locale)
    return _time(value, locale)


def _evidence(value):
    return list(dict.fromkeys(identifier for raw in value if (identifier := _text(raw)))) if isinstance(value, (list, tuple)) else []


def _archive_url(value, locale):
    url = normalize_source_url(value)
    if not url:
        return None
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.netloc != "polyemergence.com"
            or not parsed.path.startswith(f"/{locale}/archive/") or parsed.query
            or any(part in {".", ".."} for part in unquote(parsed.path).split("/"))):
        return None
    return url


def _source_notes(ids, sources, locale, interpretation=False):
    c = COPY[locale]
    rows = []
    for identifier in _evidence(ids):
        row = sources.get(identifier)
        if row is None:
            rows.append(f'<li class="weekly-missing">{c["source_missing"]}: <code>{_esc(identifier)}</code></li>')
            continue
        title = _text(_obj(row.get(locale)).get("title"), c["untitled"])
        domain = _text(_obj(row.get("domain_labels")).get(locale), _text(row.get("domain"), c["missing"]))
        original = normalize_source_url(row.get("url"))
        source_title = (f'<a class="weekly-source-title" href="{_esc(original)}" target="_blank" rel="noopener noreferrer">{_esc(title)}</a>'
                        if original else f'<span class="weekly-source-title">{_esc(title)}</span>')
        links = [] if original else [f'<span class="weekly-missing">{c["unsafe_original"]}</span>']
        raw_archive = row.get("archive_url_" + locale)
        archive = _archive_url(raw_archive, locale)
        absent_archive = raw_archive is None or isinstance(raw_archive, str) and not raw_archive.strip()
        note = c["supplement_no_archive"] if absent_archive else c["unsafe_archive"]
        links.append(f'<a href="{_esc(archive)}">{c["archived"]}: {_esc(title)}</a>' if archive else f'<span class="weekly-missing">{note}</span>')
        rows.append(f'<li>{source_title}<span class="weekly-source-meta">{c["source"]}: {_esc(_text(row.get("source"), c["missing"]))} · {c["source_published"]}: {_esc(_source_time(row, locale))} · {c["domain"]}: {_esc(domain)}</span><div class="weekly-source-links">{"".join(links)}</div></li>')
    body = '<ol>' + "".join(rows) + '</ol>' if rows else f'<p class="weekly-missing">{c["no_sources"]}</p>'
    summary = c["interpretation_sources"] if interpretation else c["sources"]
    return f'<details class="weekly-sources"><summary>{summary}</summary>{body}</details>'


def _share(payload, locale, anchor="", title=""):
    identifier = _edition_id(payload["id"])
    label = "分享" if locale == "zh" else "Share"
    url = SITE + _path(locale, identifier) + ("#" + anchor if anchor else "")
    title = title or weekly_topic(payload, locale)
    return (f'<button type="button" class="weekly-share" data-share-button data-share-locale="{locale}" '
            f'data-share-title="{_esc(title)}" data-share-id="{identifier}-{anchor}" data-share-url="{url}" '
            f'aria-label="{label} · {_esc(title)}">{label} ↗</button>')


def _quick_read(content, locale):
    synthesis = _obj(content.get("synthesis"))
    links = []
    for key in ("signal", "structure", "consequence"):
        point = _obj(synthesis.get(key))
        title = _text(point.get("title"))
        if not title:
            continue
        if point.get("support") == "insufficient":
            title = ("待验证 · " if locale == "zh" else "Open question · ") + title
        links.append(f'<a href="#insight-{key}"><small>{COPY[locale][key]}</small>{_esc(title)}</a>')
    if not links:
        return ""
    label = "本期速读" if locale == "zh" else "At a glance"
    return f'<section class="weekly-quick"><h2>{label}</h2><div>{"".join(links)}</div></section>'


def _jump_links(events, labels):
    groups = {}
    for number, (_, _, anchor, domain) in enumerate(events, 1):
        if domain in REGISTERED_DOMAINS:
            groups.setdefault(domain, []).append((number, anchor))
    links = []
    for domain, rows in groups.items():
        label = _esc(labels.get(domain, domain))
        for index, (number, anchor) in enumerate(rows):
            text = f"{label} {number:02d}" if index == 0 else f"{number:02d}"
            links.append(f'<a href="#{anchor}" aria-label="{label} {number:02d}">{text}</a>')
    return "".join(links)


def _lookback(previous, payload, locale, events):
    if not previous or not _rows(previous.get(locale, {}).get("next_watch")):
        return ""
    zh = locale == "zh"
    prior_id = _edition_id(previous["id"])
    if date.fromisoformat(payload["id"]) - date.fromisoformat(prior_id) != timedelta(days=7):
        return ""
    questions = previous[locale]["next_watch"]
    matches = related_events(previous, payload)
    items = []
    for index, question in enumerate(questions):
        match = matches[index] if index < len(matches) else None
        note = "本期未匹配到相关报道" if zh else "No match in this selection"
        if match is not None and match < len(events):
            _, row, anchor, _ = events[match]
            label = "相关报道" if zh else "Related coverage"
            note = f'{label} · <a href="#{anchor}">{_esc(row["title"])}</a>'
        items.append(f'<li><a href="{_path(locale, prior_id)}#watch-{index+1}">{_esc(question["text"])}</a><p>{note}</p></li>')
    heading = "上期问题追踪" if zh else "Last week’s questions"
    scope = ("按主题对照两期选材。相关报道只能提供线索，不能据此判定问题已有答案。" if zh else
             "Matched by topic across two editions. A related story may offer a lead without resolving the question.")
    return (f'<section class="weekly-section weekly-follow" id="weekly-follow-up"><h2>{heading}</h2>'
            f'<p class="weekly-section-note">{scope}</p><ol class="weekly-watch">{"".join(items)}</ol></section>')


def _issue_links(payload, locale, previous, following):
    zh = locale == "zh"
    links = []
    for item, label, rel in [(previous, "← 上一期" if zh else "← Previous", "prev"),
                             (following, "下一期 →" if zh else "Next →", "next")]:
        if item:
            path = _path(locale, _edition_id(item["id"]))
            links.append(f'<a href="{path}" rel="{rel}">{label} · {_esc(weekly_topic(item, locale))}</a>')
    return '<nav class="weekly-neighbors">' + "".join(links) + '</nav>' if links else ""


def _tools(payload, locale):
    zh = locale == "zh"
    rss = "订阅周报" if zh else "Subscribe"
    items = _share(payload, locale) if payload else ""
    data = _edition_id(payload["id"]) if payload else "index"
    items += f'<a href="/weekly-{locale}.xml">{rss} RSS</a><a href="/data/weekly/{data}.json">JSON</a>'
    if payload:
        items += f'<a href="{_path(locale, data)}report.md">Markdown</a>'
    return f'<div class="weekly-tools">{items}</div>'


def _synthesis(content, sources, locale):
    c = COPY[locale]
    synthesis = _obj(content.get("synthesis"))
    points = []
    for dimension in ("signal", "structure", "consequence"):
        point = _obj(synthesis.get(dimension))
        title = _text(point.get("title"))
        title_html = f'<h4>{_esc(title)}</h4>' if title else ""
        support = f'<p class="weekly-insufficient" role="note">{c["insufficient"]}</p>' if point.get("support") == "insufficient" else ""
        points.append(f'<div class="weekly-synthesis-point" id="insight-{dimension}"><h3>{c[dimension]}</h3>{title_html}{support}<p>{_esc(_text(point.get("text"), c["missing"]))}</p>{_source_notes(point.get("evidence_ids"), sources, locale, True)}</div>')
    overall_sources = _source_notes(synthesis.get("evidence_ids"), sources, locale, True) if _evidence(synthesis.get("evidence_ids")) else ""
    return f'<section class="weekly-synthesis" id="weekly-insights" aria-labelledby="weekly-insights-title"><h2 id="weekly-insights-title">{c["synthesis"]}</h2><p class="weekly-section-note">{c["scope"]}</p><p class="weekly-synthesis-intro">{_esc(_text(synthesis.get("intro"), c["missing"]))}</p>{"".join(points)}<div class="weekly-limits"><strong>{c["limits"]}</strong><p>{_esc(_text(synthesis.get("limits"), c["uncertainty_missing"]))}</p></div>{overall_sources}</section>'


def _event(event, sources, locale, anchor="", tools=""):
    c = COPY[locale]
    parts = []
    for key, label in (("what_changed", "what"), ("why_it_matters", "why"), ("uncertainty", "uncertainty")):
        fallback = c["uncertainty_missing"] if key == "uncertainty" else c["missing"]
        parts.append(f'<div class="weekly-event-{key}"><strong class="weekly-reading-label">{c[label]}</strong><p>{_esc(_text(event.get(key), fallback))}</p></div>')
    attr = f' id="{anchor}"' if anchor else ''
    return f'<article class="weekly-event"{attr}>{tools}<h3>{_esc(_text(event.get("title"), c["untitled"]))}</h3>{"".join(parts)}{_source_notes(event.get("evidence_ids"), sources, locale)}</article>'


def _coverage_fields(payload):
    coverage = payload.get("coverage")
    return _rows(coverage.get("fields")) if isinstance(coverage, Mapping) else _rows(coverage)


def _coverage(payload, locale):
    c = COPY[locale]
    fields = _coverage_fields(payload)
    if not fields:
        return ""
    rows = []
    for field in fields:
        label = _text(_obj(field.get("domain_labels")).get(locale), _text(field.get("domain"), c["missing"]))
        counts = [str(value) if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else c["missing"]
                  for value in (field.get("qualified_count"), field.get("selected_count"))]
        rows.append(f'<tr><th scope="row">{_esc(label)}</th><td>{counts[0]}</td><td>{counts[1]}</td></tr>')
    return f'<details class="weekly-coverage"><summary>{c["coverage"]}</summary><p class="weekly-section-note">{c["coverage_note"]}</p><div class="weekly-table-wrap"><table><thead><tr><th scope="col">{c["domain"]}</th><th scope="col">{c["qualified"]}</th><th scope="col">{c["selected"]}</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div></details>'


def _byline(locale):
    c = COPY[locale]
    return f'<p class="weekly-byline">{c["by"]} <a href="/{locale}/#about">Polyemergence</a> · {c["ai"]} · <a href="/{locale}/standards/">{c["standards"]}</a></p>'


def _selected_fields(payload, locale, events, labels):
    """Link only selected, registered fields; counts never imply momentum."""
    c = COPY[locale]
    links, seen = [], set()
    qualified = 0
    complete_counts = True
    for field in _coverage_fields(payload):
        domain, selected = field.get("domain"), field.get("selected_count")
        if domain not in REGISTERED_DOMAINS or domain in seen:
            complete_counts = False
            continue
        seen.add(domain)
        candidates = field.get("qualified_count")
        if type(selected) is not int or type(candidates) is not int or not 0 <= selected <= candidates:
            complete_counts = False
        elif candidates:
            qualified += 1
        if type(selected) is not int or selected <= 0:
            continue
        label = _text(_obj(field.get("domain_labels")).get(locale), domain)
        links.append(f'<a href="/{locale}/archive/fields/{domain}/">{_esc(label)} {c["field_archive"]}</a>')
    if not links:
        return ""
    summary = ""
    if complete_counts:
        note = c["fields_note"].format(qualified=qualified, selected=len(links))
        summary = f"<p>{note}</p>"
    archive_label = "按原刊分类查看归档" if locale == "zh" else "Archives by original field"
    jumps = _jump_links(events, labels)
    return f'<section class="weekly-fields" id="weekly-fields" aria-labelledby="weekly-fields-title"><h2 id="weekly-fields-title">{c["fields"]}</h2><div class="weekly-field-links">{jumps}</div><details><summary>{archive_label}</summary>{summary}<div class="weekly-archives">{"".join(links)}</div></details></section>'


def _supplements(payload, locale, supplements):
    c = COPY[locale]
    labels = {
        field["domain"]: _text(_obj(field.get("domain_labels")).get(locale), field["domain"])
        for field in _coverage_fields(payload)
        if field.get("domain") in REGISTERED_DOMAINS and field.get("selected_count") == 0
    }
    rows = []
    for item in _rows(supplements):
        domain = _text(item.get("domain"))
        url = _archive_url(_obj(item.get("canonical_urls")).get(locale), locale)
        title = _text(_obj(item.get(locale)).get("title"))
        if domain not in labels or not title or not url:
            continue
        source = _text(item.get("source"))
        label = labels.pop(domain)
        metadata = f"{label} · {source}" if source else label
        rows.append(f'<li><span class="weekly-source-meta">{_esc(metadata)}</span>'
                    f'<a class="weekly-source-title" href="{_esc(url)}">{_esc(title)}</a></li>')
    if not rows:
        return ""
    return (f'<section class="weekly-fields" id="weekly-supplements" aria-labelledby="weekly-supplements-title">'
            f'<h2 id="weekly-supplements-title">{c["supplements"]}</h2><p>{c["supplements_note"]}</p>'
            f'<ul class="weekly-watch">{"".join(rows)}</ul></section>')


def _contents(content, locale, has_fields, has_supplements, tracking):
    c = COPY[locale]
    sections = []
    if has_fields:
        sections.append(("weekly-fields", "fields"))
    sections.append(("weekly-insights", "synthesis"))
    if has_supplements:
        sections.append(("weekly-supplements", "supplements"))
    if _text(_obj(content.get("lead")).get("text")):
        sections.append(("weekly-selection", "lead"))
    sections.extend((("weekly-main-events", "main"), ("weekly-signals", "signals")))
    if _rows(content.get("next_watch")):
        sections.append(("weekly-next-watch", "watch"))
    if tracking:
        sections.append(("weekly-follow-up", "follow"))
    links = "".join(f'<li><a href="#{identifier}">{c[label]}</a></li>' for identifier, label in sections)
    return f'<nav class="weekly-contents" aria-label="{c["contents"]}"><h2>{c["contents"]}</h2><ol>{links}</ol></nav>'


def _cover(identifier, locale, topic):
    return f'<figure class="weekly-cover"><img src="{weekly_cover_path(identifier, locale)}" alt="{COPY[locale]["cover"]}: {_esc(topic)}" width="1200" height="630" decoding="async"></figure>'


def _shell(locale, title, description, body, schema, identifier=None):
    c = COPY[locale]
    other = "zh" if locale == "en" else "en"
    canonical = SITE + _path(locale, identifier)
    alternate = SITE + _path(other, identifier)
    logo = f"/assets/logo-{locale}-reverse.svg"
    cover = SITE + weekly_cover_path(identifier, locale)
    nav = f'<nav class="weekly-nav" aria-label="{c["navigation"]}"><a href="/{locale}/#fields">{c["home"]}</a><a href="/{locale}/weekly/" aria-current="page">{c["weekly"]}</a><a href="/{locale}/archive/">{c["archive"]}</a><a href="/{locale}/#about">{c["method"]}</a><a href="/{locale}/#feedback">{c["feedback"]}</a></nav>'
    return f'''<!doctype html>
<html lang="{c['lang']}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{_esc(title)} | {_esc(c['brand'])}</title><meta name="description" content="{_esc(description)}"><meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large"><link rel="canonical" href="{canonical}"><link rel="alternate" hreflang="en" href="{SITE + _path('en', identifier)}"><link rel="alternate" hreflang="zh-Hans" href="{SITE + _path('zh', identifier)}"><link rel="alternate" hreflang="x-default" href="{SITE + _path('en', identifier)}"><link rel="alternate" type="application/rss+xml" href="/weekly-{locale}.xml"><link rel="alternate" type="application/json" href="/data/weekly/{identifier or 'index'}.json"><meta property="og:type" content="{'article' if identifier else 'website'}"><meta property="og:site_name" content="Polyemergence"><meta property="og:title" content="{_esc(title)}"><meta property="og:description" content="{_esc(description)}"><meta property="og:url" content="{canonical}"><meta property="og:locale" content="{'zh_CN' if locale == 'zh' else 'en_US'}"><meta property="og:image" content="{cover}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{_esc(title)}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{_esc(title)}"><meta name="twitter:description" content="{_esc(description)}"><meta name="twitter:image" content="{cover}"><meta name="twitter:image:alt" content="{_esc(title)}"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="/weekly.css?v=4"><script defer src="/analytics.js?v=2c6c0abf0b6b"></script><script defer src="/share.js?v=10f1c579abfb"></script><script type="application/ld+json">{_json_ld(schema)}</script></head>
<body class="weekly-public"><a class="weekly-skip" href="#main">{c['skip']}</a><header class="weekly-header"><a class="weekly-brand" href="/{locale}/" aria-label="{_esc(c['brand'])}"><img src="{logo}" alt="{_esc(c['brand'])}" width="420" height="70"></a>{nav}<a class="weekly-language" href="{alternate}" hreflang="{COPY[other]['lang']}" aria-label="{c['language']}">{'中' if other == 'zh' else 'EN'}</a></header>
<main id="main" class="weekly-main">{body}</main><footer class="weekly-footer"><p>{c['publisher']}</p><p><a href="/{locale}/standards/">{c['standards']}</a> · <a href="/{locale}/corrections/">{c['corrections']}</a> · <a href="/{locale}/weekly/">{c['all']}</a></p></footer></body></html>'''


def render_weekly_issue(payload, locale, supplements=(), *, previous=None, following=None, number=None):
    """Render a public issue without changing payload or performing any I/O."""
    locale = _locale(locale)
    payload = _obj(payload)
    identifier = _edition_id(payload.get("id"))
    c, content = COPY[locale], _obj(payload.get(locale))
    sources = _sources_index(payload)
    title = weekly_heading(payload, locale)
    description = _text(content.get("dek"))
    published = _timestamp(payload.get("published_at"))
    modified = _timestamp(payload.get("modified_at"))
    metadata = f'<p><strong>{c["period"]}</strong> {_esc(_period(payload, locale))} · {_esc(_text(payload.get("timezone"), c["missing"]))}</p><p><strong>{c["published"]}</strong> {_esc(_time(payload.get("published_at"), locale))}</p>'
    if modified and published and modified > published:
        metadata += f'<p><strong>{c["modified"]}</strong> {_esc(_time(payload.get("modified_at"), locale))}</p>'
    edition = f'№ {number:03d} · ' if number else ''
    period = compact_weekly_period(payload, locale, include_year=True)
    topic = weekly_topic(payload, locale)
    intro = f'<nav class="weekly-breadcrumb"><a href="/{locale}/weekly/">← {c["all"]}</a>{_share(payload, locale)}</nav><header class="weekly-issue-header"><h1><span class="weekly-eyebrow">{edition}{_esc(c["issue_title"])} · {_esc(period)}</span>{_esc(topic)}</h1>{_byline(locale)}<p class="weekly-dek">{_esc(description)}</p><div class="weekly-issue-meta">{metadata}</div></header>'
    events = event_index(content, sources)
    labels = {item["id"]: item["label"][locale] for item in domains()}
    # Topic labels can improve without overwriting the historical selection record.
    for _, row, _, domain in events:
        if domain in labels:
            for key in _evidence(row.get("evidence_ids")):
                if key in sources:
                    sources[key] = {**sources[key], "domain_labels": {locale: labels[domain]}}
    fields = _selected_fields(payload, locale, events, labels)
    lookback = _lookback(previous, payload, locale, events)
    follow = _obj(content.get("follow_up"))
    extra = _supplements(payload, locale, supplements)
    body = [intro, _quick_read(content, locale),
            _contents(content, locale, bool(fields), bool(extra), lookback or follow.get("available")),
            fields, _synthesis(content, sources, locale), extra]
    lead = _obj(content.get("lead"))
    if _text(lead.get("text")):
        body.append(f'<section class="weekly-section" id="weekly-selection"><h2>{c["lead"]}</h2><p class="weekly-lead">{_esc(lead["text"])}</p>{_source_notes(lead.get("evidence_ids"), sources, locale)}</section>')
    for key, label in (("main_events", "main"), ("early_signals", "signals")):
        rows = _rows(content.get(key))
        note = f'<p class="weekly-section-note">{c["signals_note"]}</p>' if key == "early_signals" else ""
        cards = []
        for index, (section, row, anchor, domain) in enumerate(events, 1):
            if section != key:
                continue
            back = '<a href="#weekly-fields">↑ ' + c["fields"] + '</a>' if fields else ""
            tools = (f'<div class="weekly-story-tools"><a href="#{anchor}">{index:02d} · {_esc(labels.get(domain, c["domain"]))}</a>'
                     f'{back}{_share(payload, locale, anchor, _text(row.get("title")))}</div>')
            cards.append(_event(row, sources, locale, anchor, tools))
        items = "".join(cards) if rows else f'<p class="weekly-missing">{c["empty"]}</p>'
        section_id = "weekly-main-events" if key == "main_events" else "weekly-signals"
        body.append(f'<section class="weekly-section" id="{section_id}"><h2>{c[label]}</h2>{note}{items}</section>')
    watch = _rows(content.get("next_watch"))
    if watch:
        items = "".join(f'<li id="watch-{i}"><p>{_esc(_text(row.get("text"), c["missing"]))}</p>{_source_notes(row.get("evidence_ids"), sources, locale)}</li>' for i, row in enumerate(watch, 1))
        body.append(f'<section class="weekly-section" id="weekly-next-watch"><h2>{c["watch"]}</h2><ol class="weekly-watch">{items}</ol></section>')
    available = follow.get("available")
    label = c["follow_available"] if available is True else c["follow_unavailable"] if available is False else c["follow_unknown"]
    follow_items = "".join(_event(row, sources, locale) for row in _rows(follow.get("items"))) if available is True else ""
    if lookback and not available:
        body.append(lookback)
    elif available:
        body.append(f'<section class="weekly-section weekly-follow" id="weekly-follow-up"><h2>{c["follow"]}</h2>{follow_items}<p>{_esc(_text(follow.get("note")))}</p></section>')
    elif _text(follow.get("note")):
        body.append(f'<details class="weekly-process"><summary>{label}</summary><p>{_esc(follow["note"])}</p></details>')
    body.append(f'<div class="weekly-end">{_cover(identifier, locale, weekly_topic(payload, locale))}{_tools(payload, locale)}</div>')
    body.append(_issue_links(payload, locale, previous, following))
    body.extend([_coverage(payload, locale), f'<details class="weekly-process"><summary>{c["process"]}</summary><p>{c["process_note"]}</p></details>'])
    schema = {"@context": "https://schema.org", "@type": "Article", "@id": SITE + _path(locale, identifier) + "#article", "url": SITE + _path(locale, identifier), "mainEntityOfPage": SITE + _path(locale, identifier), "headline": title, "description": description, "inLanguage": c["lang"], "articleSection": c["weekly"], "author": {"@type": "Organization", "name": "Polyemergence", "url": SITE + f"/{locale}/#about", "sameAs": [SITE + f"/{locale}/standards/", SITE + f"/{locale}/#about"]}, "publisher": {"@type": "Organization", "name": "PolyEmergence", "url": SITE, "logo": {"@type": "ImageObject", "url": SITE + "/assets/logo-en.svg"}}, "image": [SITE + weekly_cover_path(identifier, locale)]}
    schema["publisher"]["@id"] = schema["author"]["@id"] = SITE + "/#organization"
    schema["isPartOf"] = {"@type": "CollectionPage", "url": SITE + _path(locale)}
    if events:
        schema["hasPart"] = [{"@type": "WebPageElement", "name": _text(row.get("title")),
                              "url": SITE + _path(locale, identifier) + "#" + anchor}
                             for _, row, anchor, _ in events]
    if published:
        schema["datePublished"] = published.isoformat()
    if modified and (not published or modified >= published):
        schema["dateModified"] = modified.isoformat()
    citations = list(dict.fromkeys(url for row in sources.values() if (url := normalize_source_url(row.get("url")))))
    if citations:
        schema["citation"] = citations
    return _shell(locale, weekly_meta_title(payload, locale), description, "".join(body), schema, identifier)


def render_weekly_index(editions, locale):
    """Render latest and historical public editions; never invent an issue."""
    locale = _locale(locale)
    c, known = COPY[locale], {}
    for payload in _rows(editions):
        try:
            identifier = _edition_id(payload.get("id"))
        except (ValueError, TypeError):
            continue
        if identifier not in known:
            known[identifier] = payload
    ordered = [known[identifier] for identifier in sorted(known, reverse=True)]
    body = [f'<header class="weekly-index-header"><p class="weekly-eyebrow">{c["ai"]}</p><h1>{_esc(c["index_title"])}</h1>{_byline(locale)}<p class="weekly-dek">{c["index_dek"]}</p></header>']
    body.append(_tools(None, locale))
    cards = []
    for index, payload in enumerate(ordered):
        content = _obj(payload.get(locale))
        identifier = _edition_id(payload["id"])
        heading = "h2" if index == 0 else "h3"
        latest = f'<p class="weekly-eyebrow">{c["latest"]}</p>' if index == 0 else ""
        cards.append(f'<article class="weekly-edition-card{" is-latest" if index == 0 else ""}">{latest}<p class="weekly-edition-period">{_esc(_period(payload, locale))}</p><{heading}><a href="{_path(locale, identifier)}">{_esc(weekly_topic(payload, locale))}</a></{heading}><p>{_esc(_text(content.get("dek"), c["missing"]))}</p><p class="weekly-index-published">{c["published"]}: {_esc(_time(payload.get("published_at"), locale))}</p><a class="weekly-read-link" href="{_path(locale, identifier)}">{c["read"]} →</a></article>')
    if cards:
        featured = ordered[0]
        body.append('<div class="weekly-featured">' + cards[0] + '<a href="' + _path(locale, featured["id"]) + '">'
                    + _cover(featured["id"], locale, weekly_topic(featured, locale)) + '</a></div>')
        history = "".join(cards[1:]) if len(cards) > 1 else f'<p class="weekly-section-note">{c["no_history"]}</p>'
        body.append(f'<section class="weekly-section"><h2>{c["history"]}</h2><div class="weekly-history">{history}</div></section>')
    else:
        body.append(f'<p class="weekly-empty">{c["no_editions"]}</p>')
    schema = {"@context": "https://schema.org", "@type": "CollectionPage", "name": c["index_title"], "description": c["index_dek"], "url": SITE + _path(locale), "inLanguage": c["lang"], "image": [SITE + weekly_cover_path(None, locale)], "mainEntity": {"@type": "ItemList", "numberOfItems": len(ordered), "itemListElement": [{"@type": "ListItem", "position": index + 1, "url": SITE + _path(locale, payload["id"]), "name": weekly_heading(payload, locale)} for index, payload in enumerate(ordered)]}}
    return _shell(locale, c["index_title"], c["index_dek"], "".join(body), schema)


def render_weekly_markdown(payload, locale):
    """One language only, using public text and numbered source references."""
    locale = _locale(locale)
    c, content = COPY[locale], payload[locale]
    sources = _sources_index(payload)
    numbers = {key: number for number, key in enumerate(sources, 1)}

    def plain(value):
        return re.sub(r"([\\\\\x60*_{}\[\]<>!#|])", r"\\\1", " ".join(_text(value).split()))

    def refs(row):
        return " ".join(f"[{numbers[k]}]" for k in _evidence(row.get("evidence_ids")) if k in numbers)

    lines = ["# " + plain(weekly_heading(payload, locale)), SITE + _path(locale, _edition_id(payload["id"])),
             c["ai"] + " · " + _time(payload.get("published_at"), locale), plain(content.get("dek"))]
    synthesis = _obj(content.get("synthesis"))
    if synthesis:
        lines += ["## " + c["synthesis"], plain(synthesis.get("intro")) + " " + refs(synthesis)]
        for key in ("signal", "structure", "consequence"):
            point = _obj(synthesis.get(key))
            lines.append("### " + plain(point.get("title")))
            if point.get("support") == "insufficient":
                lines.append(c["insufficient"])
            lines.append(plain(point.get("text")) + " " + refs(point))
        lines += [c["limits"], plain(synthesis.get("limits")) + " " + refs(synthesis)]
    lead = _obj(content.get("lead"))
    if lead:
        lines += ["## " + c["lead"], plain(lead.get("text")) + " " + refs(lead)]
    for key, label in (("main_events", "main"), ("early_signals", "signals")):
        lines.append("## " + c[label])
        for event in _rows(content.get(key)):
            lines.append("### " + plain(event.get("title")) + " " + refs(event))
            for field, tag in (("what_changed", "what"), ("why_it_matters", "why"), ("uncertainty", "uncertainty")):
                lines.append(f'**{c[tag]}** · {plain(event.get(field))}')
    lines.append("## " + c["watch"])
    lines.extend("- " + plain(row.get("text")) + " " + refs(row) for row in _rows(content.get("next_watch")))
    lines.append("## " + c["sources"])
    for k, source in sources.items():
        link = normalize_source_url(source.get("url"))
        lines.append(f'{numbers[k]}. {plain(source.get("source"))} · {plain(_obj(source.get(locale)).get("title"))} '
                     + (f'<{escape(link)}>' if link else c["unsafe_original"]))
    return "\n\n".join(lines + [c["process_note"]]) + "\n"
