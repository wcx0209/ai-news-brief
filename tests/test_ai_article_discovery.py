"""Search metadata and navigation for AI model coverage."""

import html
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import export_archive as archive


def record(identifier, category="models", domain="ai"):
    published = archive.parse_datetime("2026-11-24T02:00:00Z")
    return {
        "id": identifier, "url": "https://example.org/coverage/" + identifier,
        "source": "Example Research", "category": category, "domain": domain,
        "published": published, "source_published": published, "site_published": published,
        "importance": 80, "scores": dict.fromkeys(["signal", "structure", "consequence", "confidence", "momentum"], 80),
        "tags": [], "en": {"title": identifier, "summary": "A model is now available.", "full": ""},
        "zh": {"title": "发布模型", "summary": "新模型已经开放使用。", "full": ""},
    }


def schema(page):
    return json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)[1])


def article(record):
    with tempfile.TemporaryDirectory() as temporary:
        output = Path(temporary)
        archive.render_article(output, "en", record)
        return next(output.rglob("index.html")).read_text()


class AIArticleDiscoveryTests(unittest.TestCase):
    def test_ai_archive_routes_link_once_to_latest_news_and_keep_their_own_canonical(self):
        item = record("release")
        day = item["published"].astimezone(archive.LOCAL_TZ).date()
        items = [item, record("second")]
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            for locale, label in (("en", "Latest AI news"), ("zh", "最新 AI 新闻")):
                archive.render_article(output, locale, item)
                archive.render_daily_brief(output, locale, day, items)
                archive.render_edition_directory(output, locale, {day: items})
                archive.render_archive_field(output, locale, "ai", items)
                article_path = archive.article_path(locale, day, item)
                dated = archive.daily_brief_path(locale, day)
                collection = archive.archive_field_path(locale, "ai")
                for path in (article_path, dated, archive.daily_brief_path(locale), collection):
                    with self.subTest(path=path):
                        page = (output / path.strip("/") / "index.html").read_text()
                        self.assertIn(f'<link rel="canonical" href="{archive.SITE}{path}">', page)
                        main = page.split('<main class="archive-main">')[1].split('</main>')[0]
                        href = f'href="/{locale}/fields/ai/"'
                        self.assertEqual(main.count(href), 1)
                        self.assertIn(f'<a {href}>{label}{" →" if path == collection else ""}</a>', main)
                        if path == article_path:
                            self.assertIn(f'href="{dated}"', main)
                            self.assertIn(f'href="{collection}"', main)

    def test_unrelated_articles_keep_their_own_field_navigation(self):
        page = article(record("autonomy", domain="robotics_autonomy"))
        main = page.split('<main class="archive-main">')[1].split('</main>')[0]
        self.assertIn('href="/en/fields/robotics_autonomy/"', main)
        self.assertNotIn('href="/en/fields/ai/"', main)

    def test_model_topic_agrees_with_its_collection_and_links_to_ai(self):
        samples = [record("ai-model"), record("other-field", domain="robotics_autonomy"),
                   record("other-angle", category="research")]
        with tempfile.TemporaryDirectory() as temporary:
            for language, title, link in (("en", "AI Model News", "Latest AI news"), ("zh", "AI 模型新闻", "最新 AI 新闻")):
                with self.subTest(language=language):
                    output = Path(temporary)
                    archive.render_topic(output, language, "models", samples)
                    page = (output / language / "topics/models/index.html").read_text()
                    self.assertIn(f"<h1>{title}", page)
                    self.assertIn(f'<a href="/{language}/fields/ai/">{link}</a>', page)
                    self.assertEqual(re.findall(r'<article[^>]*data-story-id="([^"]+)"', page), ["ai-model"])
                    listing = schema(page)["mainEntity"]
                    self.assertEqual(listing["numberOfItems"], 1)
                    self.assertTrue(listing["itemListElement"][0]["url"].endswith("/ai-model/"))

    def test_source_candidates_match_body_schema_and_social_tags(self):
        item = record("candidate")
        image = "https://images.example.org/news.jpg?v=2&crop=full"
        original = "https://images.example.org/failed.jpg"
        item.update(image_url=original, image_source_url=item["url"], image_candidates=[image],
                    image_rejected_urls=[original])
        page = article(item)
        self.assertEqual(schema(page)["image"], [image])
        escaped = html.escape(image, quote=True)
        self.assertIn(f'data-source-image src="{escaped}"', page)
        self.assertIn(f'property="og:image" content="{escaped}"', page)
        self.assertIn(f'name="twitter:image" content="{escaped}"', page)

    def test_absent_unbound_and_brand_images_keep_only_social_fallback(self):
        item = record("no-source-image")
        for fields in ({}, {"image_url": "https://images.example.org/other.jpg", "image_source_url": "https://example.org/other"},
                       {"image_url": archive.SITE + "/assets/social-preview.png"}):
            with self.subTest(fields=fields):
                page = article({**item, **fields})
                self.assertNotIn("image", schema(page))
                self.assertIn('class="archive-figure is-editorial-visual"', page)
                self.assertIn(f'property="og:image" content="{archive.SITE}/assets/social-preview.png"', page)
                self.assertIn(f'name="twitter:image" content="{archive.SITE}/assets/social-preview.png"', page)

    def test_complete_source_claim_survives_in_description(self):
        item = record("description")
        sentence = "The U.S. research team measured a 2.5% improvement on its held-out benchmark."
        item["en"]["summary"] = sentence + " " + "The company has not yet disclosed all test conditions " * 9 + "."
        page = article(item)
        self.assertEqual(schema(page)["description"], sentence)
        self.assertIn(f'<meta name="description" content="{sentence}">', page)
        self.assertEqual(archive.ai_search_description("无公开独立评测。" + "这项研究仍在继续" * 40, "模型发布"), "无公开独立评测。")
        self.assertEqual(archive.ai_search_description("A model " * 60, "Model release"), "Model release")

    def test_github_ranking_has_no_daily_edition_link(self):
        item = record("trending")
        item["source"] = "GitHub Trending"
        self.assertNotIn('href="/en/daily-ai-news/2026-11-24/"', article(item))


if __name__ == "__main__":
    unittest.main()
