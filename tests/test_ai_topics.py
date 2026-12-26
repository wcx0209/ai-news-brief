from datetime import timedelta
from pathlib import Path
import tempfile
import unittest

from test_archive_domains import archive, fixture, structured_data
import ai_topics


class AiTopicTests(unittest.TestCase):
    def test_ambiguous_names_unrelated_mentions_and_other_domains(self):
        records = [
            fixture("exchange", "ai", "Gemini cryptocurrency exchange adopts AI"),
            fixture("artist", "ai", "A painting by Claude Monet"),
            fixture("other", "ai", "An OpenAIWrapper library"),
            fixture("weather", "ai", "Mistral wind over the Mediterranean"),
            fixture("other-library", "ai", "QwenWrapper"),
            fixture("hardware", "robotics_autonomy", "OpenAI demo"),
        ]
        records[0]["en"]["summary"] = "A paragraph also mentioning OpenAI."
        self.assertEqual(ai_topics.collect(archive.edition_stories(records)), {})
        joint = fixture("joint", "ai", "Claude Code, ChatGPT and Google Gemini")
        deepseek = fixture("deep", "ai", "深度求索发布新模型")
        topics = ai_topics.collect([joint, deepseek])
        self.assertEqual(topics, {"openai": [joint], "anthropic": [joint],
                                  "gemini": [joint], "deepseek": [deepseek]})

    def test_bilingual_comparisons_link_to_the_actual_sources_and_each_other(self):
        names = {"openai": "ChatGPT", "anthropic": "Claude Code", "deepseek": "DeepSeek",
                 "gemini": "Google Gemini", "qwen": "Qwen4-35B", "mistral": "Mistral AI", "nvidia": "英伟达"}
        self.assertEqual(set(names), set(ai_topics.NAMES))
        records = []
        for slug, name in names.items():
            for index, url in enumerate(ai_topics.NOTES[slug].sources):
                row = fixture(f"{slug}-{index}", "ai", f"{name} & tools {index}")
                row["url"] = url
                records.append(row)
        topics = ai_topics.collect(records)
        self.assertEqual(set(names), set(topics))
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            for locale in ("en", "zh"):
                ai_topics.render(output, locale, topics, archive)
                for slug, items in topics.items():
                    page = (output / locale / "topics" / slug / "index.html").read_text()
                    data = structured_data(page)
                    note = ai_topics.NOTES[slug]
                    title, text = note.en if locale == "en" else note.zh
                    self.assertEqual(page.count("<h1>"), 1)
                    self.assertIn(f"<h2>{archive.esc(title)}</h2>", page)
                    self.assertIn(f"<p>{archive.esc(text)}</p>", page)
                    self.assertEqual(data["hasPart"]["text"], text)
                    self.assertEqual(data["hasPart"]["url"], data["url"] + "#comparison")
                    self.assertEqual([cite["url"] for cite in data["hasPart"]["citation"]], list(note.sources))
                    self.assertEqual(data["mainEntity"]["numberOfItems"], 2)
                    for item in items:
                        self.assertIn(f'href="{item["url"]}"', page)
                    for sibling in set(topics) - {slug}:
                        self.assertIn(f'href="{archive.topic_path(locale, sibling)}"', page)

    def test_matching_bilingual_article_and_edition_link_back_to_topic(self):
        item = fixture("published", "ai", "Anthropic updates Claude")
        day = item["published"].astimezone(archive.LOCAL_TZ).date()
        unrelated = fixture("other", "robotics_autonomy", "Gemini robot from Google")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            for locale in ("en", "zh"):
                archive.render_article(output, locale, item)
                archive.render_daily_brief(output, locale, day, [item, unrelated])
                for path in (archive.article_path(locale, day, item), archive.daily_brief_path(locale, day)):
                    html = (output / path.strip("/") / "index.html").read_text()
                    self.assertIn(f'href="/{locale}/topics/anthropic/"', html)
                    self.assertNotIn("/topics/gemini/", html)

    def test_company_reports_require_dated_first_party_evidence_on_the_right_host(self):
        row = dict(fixture("source", "ai", "OpenAI & tools"), url="https://openai.com/index/launch",
                   date_basis="source_published", evidence={"type": "official_release"})
        for locale in ("en", "zh"):
            html = ai_topics.publisher_reports("openai", [row, row], locale, archive)
            self.assertEqual(html.count(row["url"]), 1)
            self.assertIn(f'href="/{locale}/archive/', html)
            for changes in ({"date_basis": "first_seen"}, {"evidence": {}}, {"source_published": None},
                            {"url": "https://openai.com.example.com/news"}, {"url": "https://www.anthropic.com/"}):
                self.assertEqual(ai_topics.publisher_reports("openai", [{**row, **changes}], locale, archive), "")

    def test_omit_note_if_a_report_is_missing_unsafe_or_has_no_source_date(self):
        first, second = [dict(fixture(str(n), "ai", "OpenAI news"), url=url)
                         for n, url in enumerate(ai_topics.NOTES["openai"].sources)]
        for change in (None, {"url": "javascript:bad()"}, {"source_published": None}, {"date_basis": "first_seen"}):
            items = [first] if change is None else [first, {**second, **change}]
            with tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                ai_topics.render(output, "en", ai_topics.collect(items), archive)
                page = (output / "en/topics/openai/index.html").read_text()
                self.assertNotIn('id="comparison"', page)
                self.assertNotIn("hasPart", structured_data(page))
                self.assertNotIn("javascript:bad()", page)
                self.assertIn('id="timeline"', page)
                self.assertNotIn("/topics/anthropic/", page)

    def test_topic_modified_dates_match_sitemap_and_change_only_with_content(self):
        row = fixture("news", "ai", "OpenAI news")
        self.assertEqual(ai_topics.modified_at([row]), ai_topics.EDITED_AT)
        reviewed = ai_topics.EDITED_AT + timedelta(days=1)
        row["evidence"] = {"reviewed_at": reviewed.isoformat()}
        topics = ai_topics.collect([row])
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            ai_topics.render(output, "en", topics, archive)
            page = (output / "en/topics/openai/index.html").read_text()
            data = structured_data(page)
            self.assertEqual(archive.parse_datetime(data["dateModified"]), reviewed)
            archive.render_sitemap(output, {row["published"].date(): [row]}, topics)
            sitemap = archive.ET.parse(output / "archive-sitemap.xml")
            dates = {node.findtext("{*}loc"): node.findtext("{*}lastmod") for node in sitemap.getroot()}
            self.assertEqual(archive.parse_datetime(dates[data["url"]]), reviewed)

    def test_bilingual_timeline_and_seven_day_boundaries(self):
        records = []
        for age in (14, 13, 7, 6, 0):
            record = fixture(str(age), "ai", f"ChatGPT & tools {age}")
            record["published"] -= timedelta(days=age)
            records.append(record)
        topics = ai_topics.collect(records)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            for locale, other in (("en", "zh"), ("zh", "en")):
                ai_topics.render(output, locale, topics, archive)
                page = (output / locale / "topics/openai/index.html").read_text()
                self.assertIn("2 reports, compared with 2" if locale == "en" else "2 篇，此前七天收录 2 篇", page)
                self.assertIn(f'href="{archive.SITE}/{other}/topics/openai/"', page)
                self.assertIn('href="https://example.org/research"', page)
                self.assertIn("ChatGPT &amp; tools", page)
                self.assertFalse((output / locale / "topics/gemini").exists())
                entries = structured_data(page)["mainEntity"]["itemListElement"]
                self.assertEqual([item["name"] for item in entries], [r[locale]["title"] for r in reversed(records)])
                for record in records:
                    day = record["published"].astimezone(archive.LOCAL_TZ).date()
                    self.assertIn(f'href="{archive.daily_brief_path(locale, day)}"', page)
                    self.assertIn(f'href="{archive.article_path(locale, day, record)}"', page)
