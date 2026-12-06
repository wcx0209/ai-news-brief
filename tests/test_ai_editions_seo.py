from datetime import date
from html import unescape
from pathlib import Path
import re
import tempfile
import unittest
from xml.etree import ElementTree

from test_archive_domains import archive, fixture, structured_data


class DailyAiEditionsTests(unittest.TestCase):
    def test_search_description_and_browsable_list_match_the_actual_stories(self):
        day = date(2026, 11, 12)
        stories = [fixture(str(n), "ai", f"AI research & discovery {n}", importance=60 + n)
                   for n in range(7)]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            for locale in ("en", "zh"):
                archive.render_daily_brief(output, locale, day, stories, older=date(2026, 11, 10), newer=date(2026, 11, 15))
                page = (output / archive.daily_brief_path(locale, day).strip("/") / "index.html").read_text()
                data = structured_data(page)
                description = unescape(re.search(r'<meta name="description" content="([^"]*)"', page)[1])
                lede = unescape(re.search(r'<p class="daily-brief-lede">([^<]*)</p>', page)[1])
                self.assertEqual(description, lede)
                self.assertEqual(description, data["description"])
                self.assertIn(stories[-1][locale]["title"], description)
                title = unescape(re.search(r"<title>([^<]*)</title>", page)[1])
                self.assertIn(stories[-1][locale]["title"], title)
                self.assertIn("2026", title)
                self.assertIn(f'rel="prev" href="{archive.daily_brief_path(locale, date(2026, 11, 10))}"', page)
                self.assertIn(f'rel="next" href="{archive.daily_brief_path(locale, date(2026, 11, 15))}"', page)
                self.assertEqual(data["mainEntity"]["numberOfItems"], 7)
                self.assertEqual(data["mainEntity"]["itemListElement"][0]["position"], 1)
                self.assertIn(stories[-1][locale]["title"], data["mainEntity"]["itemListElement"][0]["name"])
                for item in stories:
                    self.assertIn(f'href="{archive.article_path(locale, day, item)}"', page)

    def test_directory_and_sitemap_advertise_only_real_editions(self):
        old, empty, latest = (date(2026, 11, n) for n in (8, 9, 12))
        ai = fixture("actual", "ai", "AI headline")
        other = fixture("other", "energy_storage", "Energy headline")
        grouped = {old: [ai], empty: [other], latest: [ai]}
        editions = archive.ai_editions(grouped)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            archive.render_sitemap(output, grouped)
            daily = ElementTree.parse(output / "ai-daily-sitemap.xml")
            daily_urls = [node.text for node in daily.findall(".//{*}loc")]
            self.assertEqual(len(daily_urls), 6)
            self.assertEqual(set(daily_urls), {
                archive.SITE + archive.daily_brief_path(locale, day)
                for day in (None, latest, old) for locale in ("en", "zh")
            })
            locs = {node.text for node in ElementTree.parse(output / "archive-sitemap.xml").findall(".//{*}loc")}
            for locale, alternate in (("en", "zh"), ("zh", "en")):
                archive.render_edition_directory(output, locale, editions)
                archive.render_daily_brief(output, locale, empty, [other])
                directory_path = archive.daily_brief_path(locale)
                page = (output / directory_path.strip("/") / "index.html").read_text()
                self.assertIn(f'rel="canonical" href="{archive.SITE}{directory_path}"', page)
                self.assertIn(f'hreflang="{archive.COPY[alternate]["lang"]}" href="{archive.SITE}{archive.daily_brief_path(alternate)}"', page)
                expected = [archive.SITE + archive.daily_brief_path(locale, d) for d in (latest, old)]
                data = structured_data(page)["mainEntity"]
                self.assertEqual([r["url"] for r in data["itemListElement"]], expected)
                self.assertTrue(set(expected + [archive.SITE + directory_path]) <= locs)
                for day in (latest, old):
                    self.assertIn(f'href="{archive.daily_brief_path(locale, day)}"', page)
                empty_url = archive.daily_brief_path(locale, empty)
                self.assertNotIn(empty_url, page)
                self.assertNotIn(archive.SITE + empty_url, locs)
                self.assertIn('content="noindex,follow"', (output / empty_url.strip("/") / "index.html").read_text())

    def test_chinese_news_sitemap_uses_simplified_chinese_publication_code(self):
        ai = fixture("actual", "ai", "AI headline")
        with tempfile.TemporaryDirectory() as directory:
            archive.render_news_sitemap(Path(directory), {ai["published"].date(): [ai]}, now=ai["published"])
            xml = ElementTree.parse(Path(directory) / "news-sitemap.xml")
            self.assertEqual({n.text for n in xml.findall(".//{*}language")}, {"en", "zh-cn"})
