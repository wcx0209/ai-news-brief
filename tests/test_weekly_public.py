import copy
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from weekly_public import render_weekly_index, render_weekly_issue
from weekly_editorial import REGISTERED_DOMAINS
from weekly_seo import weekly_heading


def fixture(identifier="2026-11-09"):
    event = {"event_id": "one", "title": "A reported capability", "what_changed": "A result was reported.",
             "why_it_matters": "A workflow may change.", "uncertainty": "Independent replication is not supplied.", "evidence_ids": ["source-one"]}
    zh_event = {"event_id": "one", "title": "一项已报告能力", "what_changed": "来源报告了一项成果。",
                "why_it_matters": "一种工作流可能变化。", "uncertainty": "未提供独立复现。", "evidence_ids": ["source-one"]}
    synthesis = {"intro": "This selection suggests a question worth examining.", "signal": {"title": "A supplied signal", "text": "One reported result deserves attention.", "support": "selection_based", "evidence_ids": ["source-one"]},
                 "structure": {"text": "A possible change in one workflow.", "support": "insufficient", "evidence_ids": ["source-one"]}, "consequence": {"text": "Readers may want to check the limits.", "evidence_ids": ["source-one"]}, "limits": "No industry-wide conclusion follows."}
    zh_synthesis = {"intro": "本期选材提出了一个值得观察的问题。", "signal": {"title": "一个已提供的信号", "text": "一项已报告成果值得留意。", "evidence_ids": ["source-one"]},
                    "structure": {"text": "一种工作流可能发生变化。", "support": "insufficient", "evidence_ids": ["source-one"]}, "consequence": {"text": "读者仍应核实适用条件。", "evidence_ids": ["source-one"]}, "limits": "不能据此推断全行业。"}
    return {"schema_version": 1, "id": identifier, "week_start": identifier, "week_end": "2026-11-15", "timezone": "Asia/Singapore", "period_start": "2026-11-08T16:00:00Z", "period_end": "2026-11-15T16:00:00Z",
            "published_at": "2026-11-16T02:00:00Z", "modified_at": "2026-11-16T02:30:00Z", "generated_at": "2026-11-16T01:00:00Z",
            "en": {"title": "The English weekly title", "dek": "The supplied English description.", "synthesis": synthesis, "lead": {"text": "A supplied selection focus.", "evidence_ids": ["source-one"]}, "main_events": [event], "early_signals": [dict(event, title="A supplied early signal")], "next_watch": [{"text": "Look for replication.", "evidence_ids": ["source-one"]}], "follow_up": {"available": False, "note": "No previous weekly comparison was supplied.", "items": []}},
            "zh": {"title": "中文周报测试标题", "dek": "提供的中文描述。", "synthesis": zh_synthesis, "lead": {"text": "已提供的本周选材主线。", "evidence_ids": ["source-one"]}, "main_events": [zh_event], "early_signals": [dict(zh_event, title="已提供的早期信号")], "next_watch": [{"text": "关注复现结果。", "evidence_ids": ["source-one"]}], "follow_up": {"available": False, "note": "未提供上一期周报对照。", "items": []}},
            "sources": [{"id": "source-one", "url": "https://publisher.example.org/source?a=1&b=2", "archive_url_en": "https://polyemergence.com/en/archive/source/", "archive_url_zh": "https://polyemergence.com/zh/archive/source/", "source": "Example Research", "published_at": "2026-11-12T05:00:00Z", "date_precision": "second", "domain": "ai", "domain_labels": {"en": "Artificial Intelligence", "zh": "人工智能"}, "en": {"title": "English source title"}, "zh": {"title": "中文来源标题"}}],
            "coverage": {"fields": [{"domain": "ai", "domain_labels": {"en": "Artificial Intelligence", "zh": "人工智能"}, "qualified_count": 12, "selected_count": 2}]},
            "process": {"ai_assisted": True, "human_reviewed": False, "independently_verified": False}}


def schema(page):
    match = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
    return json.loads(match[1])


class Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = []

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


class WeeklyPublicTests(unittest.TestCase):
    def test_public_issue_has_canonical_hreflang_same_issue_language_switch_and_description(self):
        payload = fixture()
        for locale, alternate in (("en", "zh"), ("zh", "en")):
            page = render_weekly_issue(payload, locale)
            self.assertIn(f'<link rel="canonical" href="https://polyemergence.com/{locale}/weekly/2026-11-09/">', page)
            self.assertIn(f'class="weekly-language" href="https://polyemergence.com/{alternate}/weekly/2026-11-09/"', page)
            self.assertIn('hreflang="en"', page)
            self.assertIn('hreflang="zh-Hans"', page)
            self.assertIn('hreflang="x-default"', page)
            self.assertIn(f'<meta name="description" content="{payload[locale]["dek"]}">', page)
            self.assertIn('<link rel="stylesheet" href="/weekly.css?v=4">', page)

    def test_locales_are_independent_and_reuse_existing_branding_and_navigation(self):
        payload = fixture()
        en, zh = render_weekly_issue(payload, "en"), render_weekly_issue(payload, "zh")
        self.assertNotIn("中文周报测试标题", en)
        self.assertNotIn("中文来源标题", en)
        self.assertNotIn("The English weekly title", zh)
        self.assertNotIn("English source title", zh)
        for locale, page in (("en", en), ("zh", zh)):
            self.assertIn(f'src="/assets/logo-{locale}-reverse.svg"', page)
            for path in ("#fields", "#about", "#feedback", "weekly/", "archive/"):
                self.assertIn(f'href="/{locale}/{path}"', page)
            self.assertIn("Published by PolyEmergence, a sole proprietorship in Singapore." if locale == "en" else "由在新加坡以独资形式经营的 PolyEmergence 发布。", page)

    def test_synthesis_comes_before_lead_and_events_without_scores_or_draft_status(self):
        page = render_weekly_issue(fixture(), "en")
        self.assertLess(page.index('id="weekly-insights"'), page.index("<h2>This week's selection</h2>"))
        self.assertLess(page.index('id="weekly-insights"'), page.index("<h2>Main events</h2>"))
        self.assertIn("Signals worth noticing", page)
        self.assertIn("How the landscape may change", page)
        self.assertIn("What it could mean for readers", page)
        self.assertIn("Insufficient evidence in this selection", page)
        self.assertNotIn("DRAFT", page)
        self.assertNotIn("Importance", page)
        self.assertIn("AI-assisted weekly", page)
        self.assertIn("does not claim human editorial review or independent fact-checking", page)

    def test_all_sources_are_native_collapsed_details_and_retain_source_and_archive_links(self):
        page = render_weekly_issue(fixture(), "zh")
        reader = Elements()
        reader.feed(page)
        details = [attrs for tag, attrs in reader.elements if tag == "details"]
        self.assertTrue(details)
        self.assertTrue(all("open" not in attrs for attrs in details))
        self.assertIn("<summary>本段依据</summary>", page)
        self.assertIn("<summary>出处与归档摘要</summary>", page)
        self.assertIn('href="https://publisher.example.org/source?a=1&amp;b=2"', page)
        self.assertIn('href="https://polyemergence.com/zh/archive/source/"', page)
        self.assertIn("原文发布时间: 2026-11-12 13:00 SGT", page)
        self.assertIn("领域: 人工智能", page)

    def test_weekly_publication_times_are_never_replaced_with_source_or_generation_dates(self):
        payload = fixture()
        page = render_weekly_issue(payload, "en")
        data = schema(page)
        self.assertEqual(data["datePublished"], "2026-11-16T02:00:00+00:00")
        self.assertEqual(data["dateModified"], "2026-11-16T02:30:00+00:00")
        self.assertIn("Weekly edition published</strong> 2026-11-16 10:00 SGT", page)
        payload["published_at"] = None
        payload["modified_at"] = None
        data = schema(render_weekly_issue(payload, "en"))
        self.assertNotIn("datePublished", data)
        self.assertNotIn("dateModified", data)

    def test_day_precision_sources_do_not_invent_a_midnight_or_shift_the_date(self):
        payload = fixture()
        payload["sources"][0]["date_precision"] = "day"
        payload["sources"][0]["published_at"] = "2026-11-12T23:00:00Z"
        page = render_weekly_issue(payload, "en")
        self.assertIn("Original publication: 2026-11-12 ·", page)
        self.assertNotIn("Original publication: 2026-11-13", page)
        self.assertNotIn("Original publication: 2026-11-12 00:00", page)

    def test_every_external_text_field_is_escaped_and_json_ld_cannot_close_its_script(self):
        payload = fixture()
        hostile = '</script><script>alert("x")</script><img src=x onerror=x>'
        payload["en"]["title"] = hostile
        payload["en"]["dek"] = hostile
        payload["en"]["synthesis"]["intro"] = hostile
        payload["en"]["synthesis"]["signal"]["title"] = hostile
        payload["en"]["main_events"][0]["what_changed"] = hostile
        payload["sources"][0]["source"] = hostile
        page = render_weekly_issue(payload, "en")
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("<img src=x", page)
        self.assertIn("&lt;/script&gt;", page)
        self.assertIn("\\u003c/script\\u003e", page)
        self.assertEqual(schema(page)["headline"], weekly_heading(payload, "en"))
        self.assertIn(hostile, schema(page)["headline"])
        self.assertEqual(schema(page)["description"], hostile)
        reader = Elements()
        reader.feed(page)
        self.assertFalse(any(any(key.startswith("on") for key in attrs) for _, attrs in reader.elements))
        self.assertTrue(all(attrs.get("type") == "application/ld+json" or attrs.get("src") in {"/analytics.js?v=2c6c0abf0b6b", "/share.js?v=10f1c579abfb"} for tag, attrs in reader.elements if tag == "script"))

    def test_private_credentialed_or_non_http_links_are_not_rendered_or_cited(self):
        for unsafe in ("javascript:alert(1)", "data:text/html,x", "file:///tmp/private", "https://user:secret@example.org/x", "http://127.0.0.1/x", "https://[::1]/x", "http://169.254.169.254/x", "http://10.0.0.1/x", "http://localhost/x"):
            with self.subTest(unsafe=unsafe):
                payload = fixture()
                payload["sources"][0]["url"] = unsafe
                payload["sources"][0]["archive_url_en"] = unsafe
                page = render_weekly_issue(payload, "en")
                reader = Elements()
                reader.feed(page)
                self.assertFalse(any(attrs.get("href") == unsafe for _, attrs in reader.elements))
                self.assertNotIn("citation", schema(page))
                self.assertIn("Original link unavailable or unsafe", page)
                self.assertIn("Archive link unavailable or unsafe", page)

    def test_supplementary_source_without_archive_has_a_neutral_note_but_unsafe_links_stay_flagged(self):
        for locale, note, warning in (("en", "Supplementary source; no site archive", "Archive link unavailable or unsafe"),
                                       ("zh", "补充来源，尚无本站归档", "归档链接不可用或不安全")):
            for absent in (None, "", "   "):
                with self.subTest(locale=locale, absent=absent):
                    payload = fixture()
                    payload["sources"][0]["archive_url_" + locale] = absent
                    page = render_weekly_issue(payload, locale)
                    self.assertIn(note, page)
                    self.assertNotIn(warning, page)
                    self.assertIn('href="https://publisher.example.org/source?a=1&amp;b=2"', page)
            payload = fixture()
            payload["sources"][0]["archive_url_" + locale] = "http://127.0.0.1/private"
            page = render_weekly_issue(payload, locale)
            self.assertIn(warning, page)
            self.assertNotIn(note, page)

    def test_discovery_links_match_the_issue_and_language(self):
        for lang in ("en", "zh"):
            issue = fixture()
            page = render_weekly_issue(issue, lang)
            self.assertIn(f'href="/weekly-{lang}.xml"', page)
            self.assertIn(f'href="/data/weekly/{issue["id"]}.json"', page)
            self.assertEqual(schema(page)["publisher"]["@id"], "https://polyemergence.com/#organization")
            self.assertIn('href="/data/weekly/index.json"', render_weekly_index([issue], lang))

    def test_issue_is_readable_without_app_javascript_or_remote_images_fonts_and_css(self):
        page = render_weekly_issue(fixture(), "en")
        reader = Elements()
        reader.feed(page)
        self.assertEqual(sum(tag == "h1" for tag, _ in reader.elements), 1)
        self.assertEqual([attrs.get("src") for tag, attrs in reader.elements if tag == "img"], ["/assets/logo-en-reverse.svg", "/assets/weekly/2026-11-09-en.png"])
        self.assertEqual([attrs.get("href") for tag, attrs in reader.elements if tag == "link" and attrs.get("rel") == "stylesheet"], ["/weekly.css?v=4"])
        self.assertFalse(any(tag in {"iframe", "form", "video", "audio", "style"} for tag, _ in reader.elements))
        scripts = [attrs for tag, attrs in reader.elements if tag == "script"]
        local_analytics = [attrs for attrs in scripts if attrs.get("src") == "/analytics.js?v=2c6c0abf0b6b"]
        self.assertEqual(len(local_analytics), 1)
        self.assertIn("defer", local_analytics[0])
        self.assertFalse(any(attrs.get("src", "").startswith("http") for attrs in scripts))
        self.assertNotIn("app.js", page)
        self.assertIn("weekly-skip", page)

    def test_no_missing_field_is_filled_with_another_language_or_a_verification_claim(self):
        payload = fixture()
        payload["zh"] = {}
        payload["process"] = {"human_reviewed": True, "independently_verified": True}
        page = render_weekly_issue(payload, "zh")
        self.assertNotIn("The English weekly title", page)
        self.assertNotIn("English source title", page)
        self.assertIn("未提供", page)
        self.assertNotIn("审核通过", page)
        self.assertNotIn("已独立核验", page)

    def test_missing_evidence_and_unavailable_follow_up_remain_honest(self):
        payload = fixture()
        payload["en"]["main_events"][0]["evidence_ids"] = ["missing <id>"]
        payload["en"]["follow_up"]["items"] = [{"title": "Must not become a tracked event"}]
        page = render_weekly_issue(payload, "en")
        self.assertIn("This reference was not found", page)
        self.assertIn("missing &lt;id&gt;", page)
        self.assertNotIn("Must not become a tracked event", page)

    def test_publication_follow_up_note_is_escaped_without_renderer_copyediting(self):
        payload = fixture()
        payload["en"]["follow_up"]["note"] = "This published first edition has no previous edition to compare."
        self.assertIn(payload["en"]["follow_up"]["note"], render_weekly_issue(payload, "en"))
        payload["en"]["follow_up"]["note"] = "A review draft <note> must be copyedited before publication."
        self.assertIn("A review draft &lt;note&gt; must be copyedited before publication.", render_weekly_issue(payload, "en"))

    def test_local_analytics_is_present_on_both_public_issue_and_index_without_inline_execution(self):
        for page in (render_weekly_issue(fixture(), "zh"), render_weekly_index([fixture()], "en")):
            reader = Elements()
            reader.feed(page)
            scripts = [attrs for tag, attrs in reader.elements if tag == "script"]
            self.assertEqual(sum(attrs.get("src") == "/analytics.js?v=2c6c0abf0b6b" and "defer" in attrs for attrs in scripts), 1)
            self.assertEqual(sum(attrs.get("type") == "application/ld+json" for attrs in scripts), 1)
            self.assertEqual(len(scripts), 3)
            self.assertEqual(sum(x.get("src") == "/share.js?v=10f1c579abfb" for x in scripts), 1)

    def test_empty_index_has_no_fabricated_issue_and_collection_schema_is_zero(self):
        page = render_weekly_index([], "en")
        self.assertIn("No weekly editions have been published here yet.", page)
        self.assertNotIn("weekly-edition-card", page)
        self.assertEqual(schema(page)["mainEntity"]["numberOfItems"], 0)
        self.assertEqual(schema(page)["@type"], "CollectionPage")
        self.assertIn('rel="canonical" href="https://polyemergence.com/en/weekly/"', page)

    def test_index_sorts_by_week_deduplicates_and_links_latest_and_history_clearly(self):
        old = fixture("2026-11-02")
        old["en"]["title"] = "Earlier weekly title"
        latest = fixture()
        page = render_weekly_index([old, latest, copy.deepcopy(latest), {"id": "../../unsafe"}], "en")
        self.assertEqual(schema(page)["mainEntity"]["numberOfItems"], 2)
        self.assertLess(page.index("The English weekly title"), page.index("Earlier weekly title"))
        self.assertIn("Latest edition", page)
        self.assertIn("Earlier editions", page)
        self.assertIn('href="/en/weekly/2026-11-09/"', page)
        self.assertIn('href="/en/weekly/2026-11-02/"', page)
        self.assertNotIn("../../unsafe", page)
        self.assertIn('class="weekly-language" href="https://polyemergence.com/zh/weekly/"', page)

    def test_invalid_issue_ids_and_locales_fail_explicitly(self):
        for value in (None, "2026-02-30", "2026-1-1", "../../x", '2026-11-09" onload=x'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                render_weekly_issue(fixture(value), "en")
        with self.assertRaises(ValueError):
            render_weekly_issue(fixture(), "fr")
        with self.assertRaises(ValueError):
            render_weekly_index([], "fr")

    def test_rendering_is_pure_offline_deterministic_and_does_not_modify_publication_metadata(self):
        payload = fixture()
        before = copy.deepcopy(payload)
        with patch("builtins.open", side_effect=AssertionError("no file access")), patch("socket.getaddrinfo", side_effect=AssertionError("no network")):
            first = render_weekly_issue(payload, "en")
            second = render_weekly_issue(payload, "en")
            index = render_weekly_index([payload], "zh")
        self.assertEqual(first, second)
        self.assertEqual(payload, before)
        self.assertIn("中文周报测试标题", index)

    def test_styles_are_scoped_responsive_and_have_no_remote_asset_dependencies(self):
        css = (ROOT / "web/public/weekly.css").read_text()
        self.assertIn("body.weekly-public", css)
        self.assertIn("@media(max-width:760px)", css)
        self.assertIn("@media print", css)
        self.assertIn("focus-visible", css)
        self.assertNotIn("@import", css)
        self.assertNotIn("url(", css)

    def test_legacy_titles_use_the_supplied_topic_once_with_type_period_and_brand_suffix(self):
        payload = fixture()
        payload["en"]["title"] = "Polyemergence Industry Review: Multiagent Systems, IBM Quantum Reports & AI Tools"
        payload["zh"]["title"] = "Polyemergence 行业观察：多智能体协作、IBM量子报告与AI工具"
        for locale, topic, kind, brand in (
            ("en", "Multiagent Systems, IBM Quantum Reports & AI Tools", "Weekly Tech News & Analysis", "Polyemergence"),
            ("zh", "多智能体协作、IBM量子报告与AI工具", "科技周报", "多重涌现"),
        ):
            page = render_weekly_issue(payload, locale)
            title = re.search(r"<title>(.*?)</title>", page)[1]
            heading = re.search(r"<h1>(.*?)</h1>", page)[1]
            self.assertIn("Weekly Tech News" if locale == "en" else kind, title)
            self.assertIn("Nov 9–15, 2026" if locale == "en" else "11月9–15日", title)
            self.assertTrue(title.endswith(" | " + brand))
            self.assertEqual(title.count(brand), 1)
            self.assertNotIn("Industry Review", heading)
            self.assertNotIn("行业观察", heading)
            self.assertNotIn("Polyemergence", heading)
            self.assertIn(kind.replace("&", "&amp;"), heading)
            self.assertIn("Nov 9–15, 2026" if locale == "en" else "2026年11月9–15日", heading)
            self.assertIn(topic.replace("&", "&amp;"), heading)
            self.assertEqual(schema(page)["headline"], weekly_heading(payload, locale))

    def test_author_is_the_real_organization_with_visible_ai_assistance_and_existing_identity_links(self):
        for locale in ("en", "zh"):
            page = render_weekly_issue(fixture(), locale)
            author = schema(page)["author"]
            self.assertEqual(author["@type"], "Organization")
            self.assertEqual(author["name"], "Polyemergence")
            self.assertNotIn("legalName", author)
            self.assertEqual(schema(page)["publisher"]["name"], "PolyEmergence")
            self.assertEqual(author["sameAs"], [f"https://polyemergence.com/{locale}/standards/", f"https://polyemergence.com/{locale}/#about"])
            byline = re.search(r'<p class="weekly-byline">(.*?)</p>', page)[1]
            self.assertEqual(byline.casefold().count("polyemergence"), 1)
            self.assertIn("AI-assisted" if locale == "en" else "AI 辅助", byline)
            self.assertNotIn('"@type":"Person"', page)

    def test_topic_cover_is_local_issue_specific_and_used_by_all_social_and_article_metadata(self):
        for locale in ("en", "zh"):
            page = render_weekly_issue(fixture(), locale)
            url = f"https://polyemergence.com/assets/weekly/2026-11-09-{locale}.png"
            reader = Elements()
            reader.feed(page)
            cover = [attrs for tag, attrs in reader.elements if tag == "img" and attrs.get("src", "").startswith("/assets/weekly/")]
            self.assertEqual(len(cover), 1)
            self.assertEqual(cover[0]["width"], "1200")
            self.assertEqual(cover[0]["height"], "630")
            self.assertIn(f'<meta property="og:image" content="{url}">', page)
            self.assertIn(f'<meta name="twitter:image" content="{url}">', page)
            self.assertEqual(schema(page)["image"], [url])
            self.assertNotIn("social-preview.png", page)
            index = render_weekly_index([fixture()], locale)
            self.assertIn(f'content="https://polyemergence.com/assets/weekly/index-{locale}.png"', index)
            self.assertIn("Weekly Tech News &amp; Analysis" if locale == "en" else "<h1>科技周报</h1>", index)

    def test_source_title_links_to_original_and_archive_anchor_names_the_specific_story(self):
        for locale, title, label in (("en", "English source title", "Archived brief"), ("zh", "中文来源标题", "本站归档摘要")):
            page = render_weekly_issue(fixture(), locale)
            self.assertIn(f'<a class="weekly-source-title" href="https://publisher.example.org/source?a=1&amp;b=2" target="_blank" rel="noopener noreferrer">{title}</a>', page)
            self.assertIn(f'href="https://polyemergence.com/{locale}/archive/source/">{label}: {title}</a>', page)
            self.assertNotIn(">Read original</a>", page)
            self.assertNotIn(">阅读原文</a>", page)

    def test_archive_titles_do_not_turn_external_or_traversal_urls_into_site_archive_links(self):
        for unsafe in ("https://other.example.org/en/archive/source/", "https://polyemergence.com/zh/archive/source/", "https://polyemergence.com/en/archive/%2e%2e/private/", "https://polyemergence.com/en/archive/source/?token=x"):
            payload = fixture()
            payload["sources"][0]["archive_url_en"] = unsafe
            page = render_weekly_issue(payload, "en")
            self.assertNotIn(f'href="{unsafe}"', page)
            self.assertIn("Archive link unavailable or unsafe", page)

    def test_contents_targets_exist_and_only_selected_fields_get_contextual_archive_links_before_events(self):
        payload = fixture()
        payload["coverage"]["fields"].extend([
            {"domain": "quantum_technology", "domain_labels": {"en": "Quantum Technology"}, "selected_count": 1},
            {"domain": "energy_storage", "domain_labels": {"en": "Energy & Storage"}, "selected_count": 0},
            {"domain": "../unsafe", "selected_count": 2},
            {"domain": "space_economy", "selected_count": True},
        ])
        page = render_weekly_issue(payload, "en")
        self.assertIn('href="/en/archive/fields/ai/">Artificial Intelligence archive</a>', page)
        self.assertIn('href="/en/archive/fields/quantum_technology/">Quantum Technology archive</a>', page)
        self.assertNotIn('href="/en/archive/fields/energy_storage/"', page)
        self.assertNotIn('href="/en/archive/fields/space_economy/"', page)
        self.assertNotIn('href="/en/archive/fields/../unsafe/"', page)
        self.assertLess(page.index('id="weekly-fields"'), page.index('id="weekly-main-events"'))
        self.assertLess(page.index('class="weekly-contents"'), page.index('id="weekly-insights"'))
        self.assertLess(page.index('id="weekly-insights"'), page.index('class="weekly-cover"'))
        self.assertLess(page.index('id="weekly-fields"'), page.index('id="weekly-insights"'))
        self.assertLess(page.index('id="weekly-main-events"'), page.index('class="weekly-cover"'))
        contents = re.search(r'<nav class="weekly-contents".*?</nav>', page)[0]
        for target in re.findall(r'href="#([^"]+)"', contents):
            self.assertIn(f'id="{target}"', page)
        self.assertIn('href="#weekly-insights"', contents)
        self.assertIn('href="#weekly-main-events"', contents)
        self.assertIn('href="#weekly-signals"', contents)
        self.assertIn('href="#weekly-fields"', contents)
        self.assertNotIn("Coverage of fields with qualifying events", page)

    def test_complete_edition_shows_all_fields_and_events(self):
        payload = fixture()
        payload["coverage"]["fields"] = [
            {"domain": domain, "qualified_count": 6, "selected_count": 6 if domain == "ai" else 1}
            for domain in REGISTERED_DOMAINS
        ]
        count = len(REGISTERED_DOMAINS)
        for locale in ("en", "zh"):
            event = payload[locale]["main_events"][0]
            payload[locale]["main_events"] = [dict(event, title=f"Main {i}") for i in range(count)]
            payload[locale]["early_signals"] = [dict(event, title=f"Signal {i}") for i in range(5)]
            page = render_weekly_issue(payload, locale)
            self.assertEqual(page.count('class="weekly-event"'), count + 5)
            self.assertIn(f"{count}/{count}" if locale == "en" else f"其中 {count} 个领域入选", page)
            self.assertNotIn("weekly-supplements", page)
            for domain in REGISTERED_DOMAINS:
                self.assertIn(f'href="/{locale}/archive/fields/{domain}/"', page)

    def test_story_sharing_and_field_links_target_unique_rendered_events(self):
        value = fixture()
        value["sources"][0]["en"]["title"] = "MIT to install a quantum computer"
        page = render_weekly_issue(value, "zh")
        self.assertIn('href="#event-one" aria-label="量子技术 01"', page)
        self.assertIn('href="#event-one-2" aria-label="量子技术 02"', page)
        self.assertIn('data-share-url="https://polyemergence.com/zh/weekly/2026-11-09/#event-one"', page)
        self.assertEqual(len(schema(page)["hasPart"]), 2)
        self.assertIn('href="/zh/weekly/2026-11-09/report.md"', page)
        for anchor in re.findall(r'href="#([^"]+)"', page):
            self.assertEqual(page.count(f' id="{anchor}"'), 1)

    def test_previous_questions_are_linked_only_to_an_adjacent_week_and_matched_subject(self):
        previous = fixture("2026-11-02")
        previous["en"]["next_watch"][0]["text"] = "Can embodied AI transfer skills?"
        value = fixture()
        value["en"]["main_events"][0]["title"] = "Embodied AI on a robot arm"
        page = render_weekly_issue(value, "en", previous=previous)
        self.assertIn('href="/en/weekly/2026-11-02/#watch-1"', page)
        self.assertIn('Related coverage · <a href="#event-one">', page)
        self.assertIn('rel="prev"', page)
        self.assertNotIn('href="#weekly-follow-up"', render_weekly_issue(value, "en"))
        self.assertNotIn('href="#weekly-follow-up"', render_weekly_issue(value, "en", previous=fixture("2026-10-26")))
        value["en"]["main_events"][0]["title"] = "AI on a chip"
        self.assertIn("No match in this selection", render_weekly_issue(value, "en", previous=previous))

    def test_supplements_have_local_archive_links_and_leave_original_counts_intact(self):
        payload = fixture()
        payload["coverage"]["fields"].extend([
            {"domain": "energy_storage", "domain_labels": {"en": "Energy", "zh": "能源"},
             "qualified_count": 3, "selected_count": 0},
            {"domain": "space_economy", "qualified_count": 0, "selected_count": 0},
        ])
        urls = {locale: f"https://polyemergence.com/{locale}/archive/2026/11/11/energy/" for locale in ("en", "zh")}
        story = {"domain": "energy_storage", "canonical_urls": urls, "source": "A & B",
                 "en": {"title": "Storage news"}, "zh": {"title": "储能新闻"}}
        original = copy.deepcopy(payload)
        for locale, other in (("en", "zh"), ("zh", "en")):
            page = render_weekly_issue(payload, locale, [story, story])
            self.assertIn('href="#weekly-supplements"', page)
            self.assertIn("1/2" if locale == "en" else "其中 1 个领域入选", page)
            self.assertLess(page.index('id="weekly-fields"'), page.index('id="weekly-supplements"'))
            self.assertEqual(page.count(f'href="{urls[locale]}"'), 1)
            self.assertIn(story[locale]["title"], page)
            self.assertIn("A &amp; B", page)
            for bad in (urls[other], "https://outside.example/news", urls[locale] + "?key=secret"):
                item = dict(story, canonical_urls={locale: bad})
                self.assertNotIn("weekly-supplements", render_weekly_issue(payload, locale, [item]))
            self.assertNotIn("weekly-supplements", render_weekly_issue(payload, locale, [dict(story, domain="ai")]))
        self.assertEqual(payload, original)


if __name__ == "__main__":
    unittest.main()
