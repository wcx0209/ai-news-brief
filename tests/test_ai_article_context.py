"""Exercise evidence matching and reader citations without fetching or writing an archive."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import export_archive as archive
from ai_article_context import COMPARISONS, article_comparison


def report(identifier, published, url, terms):
    return {
        "id": identifier, "url": url, "source": "AMD Blogs", "category": "models",
        "domain": "ai", "date_basis": "source_published",
        "published": published, "source_published": published,
        "site_published": published + timedelta(hours=2),
        "evidence": {"type": "official_release"}, "importance": 85,
        "scores": dict.fromkeys(("signal", "structure", "consequence", "confidence", "momentum"), 75),
        "tags": ["models"], "image_url": "#",
        "en": {"title": "DeepSeek on AMD hardware", "summary": "AMD reports on " + " and ".join(terms)},
        "zh": {"title": "AMD 发布关于运行大模型的新消息", "summary": "AMD 介绍了在不同平台上运行大模型的条件。"},
    }


class AIArticleContextTests(unittest.TestCase):
    def setUp(self):
        self.time = datetime(2026, 12, 18, 15, 10, tzinfo=timezone.utc)
        self.note = next(n for n in COMPARISONS if "ryzen" in n.current)
        self.current = report("new", self.time, self.note.current, self.note.current_terms)
        self.previous = report("old", self.time - timedelta(days=5), self.note.previous, self.note.previous_terms)

    def test_each_pair_has_its_own_bilingual_copy_and_evidence(self):
        for attr in ("current", "en", "zh"):
            self.assertEqual(len({getattr(n, attr) for n in COMPARISONS}), len(COMPARISONS))
        for note in COMPARISONS:
            with self.subTest(url=note.current):
                current = report("new", self.time, note.current, note.current_terms)
                previous = report("old", self.time - timedelta(days=1), note.previous, note.previous_terms)
                for locale in ("en", "zh"):
                    matched = article_comparison(current, [current, previous], locale)
                    self.assertEqual(matched, (*getattr(note, locale), previous))
                    self.assertNotEqual(note.current, note.previous)
                    self.assertTrue(note.current_terms and note.previous_terms)
                    self.assertRegex(note.zh[1], r"[一-龥]")
                    self.assertNotRegex(note.en[1], r"[一-龥]")

    def test_skip_uncertain_or_out_of_sequence_material(self):
        self.assertIsNone(article_comparison(self.current, [], "en"))
        for change in (
            {"legacy_only": True}, {"source": "GitHub Trending"}, {"domain": "energy_storage"},
            {"evidence": {"type": "media_report"}}, {"date_basis": "first_seen"},
            {"url": self.note.previous + "?other"}, {"en": {"summary": "Same model, different test."}},
            {"source_published": None}, {"source_published": self.time.replace(tzinfo=None)},
            {"id": "new"}, {"source_published": self.time, "site_published": self.time},
            {"site_published": self.time + timedelta(days=1)},
        ):
            with self.subTest(change=change):
                self.assertIsNone(article_comparison(self.current, [{**self.previous, **change}], "en"))
        updated = {**self.current, "en": {"summary": "An unrelated processor."}}
        self.assertIsNone(article_comparison(updated, [self.previous], "zh"))

    def test_article_links_to_both_originals_and_localized_previous_summary(self):
        for locale, label in (("en", "Read the earlier summary"), ("zh", "阅读此前摘要")):
            with self.subTest(locale=locale):
                html = archive.comparison_html(self.current, [self.previous], locale)
                self.assertIn(f'href="{self.note.current}"', html)
                self.assertIn(f'href="{self.note.previous}"', html)
                self.assertIn(f'href="/{locale}/archive/2026/12/13/old/"', html)
                self.assertIn(label, html)
                self.assertIn("2026-12-13 23:10 SGT", html)
                self.assertIn("2026-12-18 23:10 SGT", html)
                self.assertIn(getattr(self.note, locale)[0], html)
                self.assertNotIn("utm_", html)

    def test_cite_this_summary_uses_actual_publication_date_and_clean_canonical(self):
        for locale in ("en", "zh"):
            with self.subTest(locale=locale):
                output = MagicMock()
                archive.render_article(output, locale, self.current, [self.previous, self.current])
                html = (output / "article" / "index.html").write_text.call_args.args[0]
                section = re.search(r'data-cite-summary>(.*?)</details>', html).group(1)
                self.assertIn("archive-comparison", html)
                self.assertIn("2026-12-19", section)
                self.assertIn(f'https://polyemergence.com/{locale}/archive/2026/12/18/new/', section)
                self.assertNotIn("utm_", section)
                self.assertNotIn("onclick", section)
                self.assertIn('rel="bookmark"', section)
        html = archive.summary_citation_html(self.current, "en", "<script>alert(1)</script>", self.time.date())
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_omit_from_listing_cards_and_other_domains(self):
        for r, detail in ((self.current, False), ({**self.current, "domain": "energy_storage"}, True)):
            html = archive.story_html(r, "en", detail=detail, records=[self.previous])
            self.assertNotIn("data-cite-summary", html)
            self.assertNotIn("archive-comparison", html)


if __name__ == "__main__":
    unittest.main()
