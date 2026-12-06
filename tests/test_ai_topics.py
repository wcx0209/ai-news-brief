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
            fixture("hardware", "robotics_autonomy", "OpenAI demo"),
        ]
        records[0]["en"]["summary"] = "A paragraph also mentioning OpenAI."
        self.assertEqual(ai_topics.collect(archive.edition_stories(records)), {})
        joint = fixture("joint", "ai", "Claude Code, ChatGPT and Google Gemini")
        deepseek = fixture("deep", "ai", "深度求索发布新模型")
        topics = ai_topics.collect([joint, deepseek])
        self.assertEqual(topics, {"openai": [joint], "anthropic": [joint],
                                  "gemini": [joint], "deepseek": [deepseek]})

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
