import json
import re
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import track_search_indexing as tracker


NOW = tracker.timestamp("2026-11-28T07:00:00Z")
URL = "https://polyemergence.com/en/archive/2026/11/27/article/"
ZH_URL = URL.replace("/en/", "/zh/")


class SearchIndexingTests(unittest.TestCase):
    def test_ai_sample_uses_completed_site_days_and_bilingual_article_urls(self):
        def story(key, score, published="2026-11-27T14:30:00Z", **extra):
            return {"id": key, "domain": "ai", "importance": score, "site_published_at": published,
                    "source_published_at": "2026-11-25T14:00:00Z",
                    "canonical_urls": {locale: f"{tracker.SITE}{locale}/archive/2026/11/25/{key}/"
                                       for locale in ("en", "zh")},
                    "en": {"title": "Example"}, "zh": {"title": "新闻"}, **extra}

        articles = [story("old", 99, "2026-11-19T14:00:00Z"), story("today", 99, "2026-11-27T16:00:00Z"),
                    story("source-only", 99, canonical_urls={"en": "https://elsewhere.example/"}),
                    story("no-url", 99, canonical_urls=None),
                    story("ranking", 99, date_basis="first_seen"), story("other", 98, domain="space_economy"),
                    story("fourth", 74), story("third", 78), story("first", 92), story("second", 85)]
        sample = list(tracker.ai_sample(articles, NOW))
        self.assertEqual([(locale, story["id"]) for locale, story, _ in sample],
                         [(locale, key) for key in ("first", "second", "third") for locale in ("en", "zh")])
        self.assertEqual({c for _, _, c in sample}, {"ai-sample:2026-11-27"})
        with tempfile.TemporaryDirectory() as directory:
            public = Path(directory)
            (public / "data").mkdir()
            (public / "data/articles.json").write_text(json.dumps({"items": articles}))
            (public / "en/fields/ai").mkdir(parents=True)
            (public / "en/fields/ai/index.html").write_text('<div id="lead-story" data-story-id="first"></div>')
            found = tracker.discover(public, NOW)
            self.assertEqual(len(found), 6)
            report = tracker.report([dict(row, checkpoints={}) for row in found.values()], NOW, "discovery_only")
            self.assertEqual(report["url_count"], 1)
            self.assertEqual(report["urls"][0]["cohorts"], ["field:ai"])
            self.assertEqual(report["ai_articles"]["story_count"], 3)
            self.assertEqual(report["ai_articles"]["url_count"], 6)
            self.assertEqual(report["ai_articles"]["rates_by_locale"]["all"]["24"]["upcoming"], 6)
            self.assertEqual(report["ai_search"]["status"], "unavailable")

    def test_enrollment_freezes_sample_without_changing_other_cohorts(self):
        old = "ai-sample:2026-11-26"
        new = "ai-sample:2026-11-27"
        def record(*cohorts):
            return {"cohorts": list(cohorts), "published_at": NOW, "title": "Sample", "locale": "en"}
        cursor = Mock()
        cursor.fetchall.return_value = [{"cohort": old}]
        tracker.enroll(cursor, {"existing": record(old, "field:ai"), "late-edit": record(old),
                                "new": record(new)}, NOW)
        self.assertEqual(cursor.execute.call_count, 3)
        leads, members = [json.loads(call.args[1][1]) for call in cursor.execute.call_args_list[1:]]
        self.assertEqual([item["url"] for item in leads], ["existing", "new"])
        self.assertEqual(members, [{"url": "existing", "cohort": "field:ai"}, {"url": "new", "cohort": new}])

    def test_unknown_missed_and_late_responses_do_not_depress_ai_indexing_rate(self):
        def record(key, age, status=None):
            return {"url": URL + key + "/", "locale": "en", "cohorts": ["ai-sample:2026-11-26"],
                    "published_at": NOW - timedelta(hours=age),
                    "checkpoints": {"24": {"status": status}} if status else {}}
        rows = [record("a", 38, "indexed"), record("b", 38, "not_indexed"), record("c", 32, "unknown"),
                record("d", 31), record("e", 29), record("f", 20)]
        with patch.object(tracker, "utcnow", return_value=NOW), patch.object(tracker, "inspect_url",
                return_value={"status": "indexed", "observed_at": (NOW + timedelta(hours=1)).isoformat()}):
            tracker.update_checks(Mock(), Mock(), rows, None)
        self.assertEqual(rows[4]["checkpoints"], {})
        data = tracker.report(rows, NOW, "google_measured")
        self.assertEqual(data["url_count"], 0)
        counts = data["ai_articles"]["rates_by_locale"]["all"]["24"]
        self.assertEqual(counts["index_rate"], 0.5)
        self.assertEqual(counts["measured"], 2)
        self.assertEqual(counts["measurement_coverage"], 0.5)
        self.assertEqual([counts[key] for key in ("unknown", "missed", "due", "upcoming")], [1, 1, 1, 1])

    def test_indexing_weeks_exclude_partially_measured_days(self):
        def lead(day, status):
            return {"url": URL + str(day), "published_at": tracker.timestamp(f"2026-11-{day}T23:59:00+08:00"),
                    "locale": "en", "cohorts": ["field:ai"], "checkpoints": {"72": {"status": status}}}
        rows = [lead(25, "indexed"), lead(24, "unknown"), lead(18, "indexed"), lead(17, "not_indexed")]
        weeks = tracker.report(rows, NOW, "test")["indexing_weeks"]
        self.assertEqual(weeks["current"]["end_date"], "2026-11-24")
        self.assertEqual(weeks["current"]["leads"]["url_count"], 2)
        self.assertEqual(weeks["current"]["leads"]["rates_by_locale"]["all"]["72"]["index_rate"], 1)
        self.assertEqual(weeks["previous"]["leads"]["rates_by_locale"]["all"]["72"]["index_rate"], 0)
        self.assertNotIn("urls", weeks["current"]["leads"])
        self.assertEqual(weeks["previous"]["ai_articles"]["rates_by_locale"], {})

    def test_ai_search_compares_equal_finalized_weeks_and_weights_positions(self):
        def row(day, impressions, clicks, position):
            return {"keys": [f"2026-11-{day:02d}"], "impressions": impressions,
                    "clicks": clicks, "position": position}
        data = {"rows": [row(25, 3, 0, 4), row(20, 1, 1, 8), row(18, 6, 0, 11), row(11, 20, 4, 9)]}
        def reply(session, endpoint, body):
            self.assertEqual(endpoint, tracker.ANALYTICS)
            self.assertEqual(body["dataState"], "final")
            self.assertEqual(body["dimensions"], ["date"])
            if "dimensionFilterGroups" not in body:
                self.assertEqual(body["endDate"], "2026-11-26")  # PT is still Nov 27.
                return data
            self.assertEqual((body["startDate"], body["endDate"]), ("2026-11-12", "2026-11-25"))
            f = body["dimensionFilterGroups"][0]["filters"][0]
            if f["dimension"] == "page":
                self.assertEqual(f["operator"], "equals")
                self.assertRegex(f["expression"], r"^https://polyemergence\.com/(en|zh)/(fields/(ai|robotics_autonomy)|topics/(anthropic|openai|gemini|deepseek))/$")
                return data
            self.assertEqual(f["operator"], "includingRegex")
            return {"rows": [row(25, 2, 0, 4)]} if re.search(f["expression"], "最新AI新闻") else {}
        with patch.object(tracker, "gsc_post", side_effect=reply) as request:
            result = tracker.ai_search_report(None, NOW)
            self.assertEqual(request.call_count, 12)
            self.assertIs(tracker.ai_search_report(None, NOW + timedelta(hours=11), result), result)
            self.assertEqual(request.call_count, 12)
            self.assertEqual(result["current"]["zh_anthropic"]["impressions"], 4)
            self.assertEqual(result["current"]["en_robotics"]["impressions"], 4)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["lag_days"], 2)
        self.assertEqual(result["previous"]["start_date"], "2026-11-12")
        self.assertEqual(result["previous"]["end_date"], "2026-11-18")
        self.assertEqual(result["current"]["start_date"], "2026-11-19")
        self.assertEqual(result["current"]["en_channel"], {
            "clicks": 1, "impressions": 4, "position": 5, "ctr": .25, "days_reported": 2})
        self.assertEqual(result["previous"]["zh_channel"]["impressions"], 6)
        self.assertEqual(result["current"]["zh_related"]["impressions"], 2)
        self.assertEqual(result["current"]["zh_related"]["clicks"], 0)
        self.assertIsNone(result["current"]["en_exact"]["impressions"])
        self.assertIsNone(result["current"]["zh_exact"]["ctr"])
        self.assertIsNone(result["previous"]["zh_related"]["position"])

    def test_ai_search_no_rows_and_api_errors_are_distinct(self):
        with patch.object(tracker, "gsc_post", return_value={}) as post:
            result = tracker.ai_search_report(None, NOW)
            self.assertEqual(result["status"], "no_final_site_data")
            post.assert_called_once()
        with patch.object(tracker, "gsc_post", side_effect=tracker.GSCError(403)):
            with self.assertRaises(tracker.GSCError):
                tracker.ai_search_report(None, NOW, result, force=True)

    def test_delayed_site_report_has_both_weeks_or_no_recent_data(self):
        today = NOW.astimezone(tracker.PACIFIC).date()
        day = today - timedelta(days=21)
        samples = {day - timedelta(days=13): {"impressions": 2, "clicks": 1, "position": 1}}
        with patch.object(tracker, "daily_performance", return_value=samples) as fetch:
            self.assertEqual(tracker.ai_search_report(None, NOW)["status"], "no_final_site_data")
            fetch.assert_called_once_with(None, day - timedelta(days=13), today - timedelta(days=1))
            samples[day] = {"impressions": 5, "clicks": 1, "position": 2}
            result = tracker.ai_search_report(None, NOW)
            self.assertEqual(result["previous"]["site"]["clicks"], 1)
            self.assertEqual(result["lag_days"], 21)

    def test_analytics_writes_once_per_batch_and_respects_cache(self):
        rows = [{"url": URL + str(i), "published_at": NOW - timedelta(days=2), "analytics": {}}
                for i in range(17)]
        conn, cursor = Mock(), Mock()
        with patch.object(tracker, "search_buckets", return_value={}):
            tracker.update_analytics(conn, cursor, rows, None, NOW)
            tracker.update_analytics(conn, cursor, rows, None, NOW + timedelta(hours=2))
        batches = [json.loads(call.args[1][0]) for call in cursor.execute.call_args_list]
        self.assertEqual([len(batch) for batch in batches], [16, 1])
        self.assertEqual(batches[1][0]["metrics"], {"checked_at": NOW.isoformat()})
        self.assertEqual(conn.commit.call_count, 2)

    def test_ai_keyword_filters_separate_exact_intent_and_company_names(self):
        def matched(text):
            return {key for key, (dim, _, pattern) in tracker.AI_SEARCH_FILTERS.items()
                    if dim == "query" and re.search(pattern, text)}
        self.assertEqual(matched("AI News"), {"en_exact", "en_related"})
        self.assertEqual(matched("ai news today new model launch"), {"en_related"})
        self.assertEqual(matched("AI 新闻"), {"zh_exact", "zh_related"})
        self.assertEqual(matched("人工智能新闻"), {"zh_exact", "zh_related"})
        self.assertEqual(matched("今日 AI 新闻"), {"zh_related"})
        self.assertEqual(matched("OpenAI News"), set())
        self.assertEqual(matched("openai新闻"), set())

    def test_actual_edition_and_visible_field_are_the_same_canonical_sample(self):
        with tempfile.TemporaryDirectory() as directory:
            public = Path(directory)
            def put(path, data):
                target = public / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(data, encoding="utf8")
            put("data/articles.json", json.dumps({"items": [{
                "id": "article", "canonical_urls": {"en": URL, "zh": ZH_URL},
                "published_at": "2026-11-24T16:35:00Z", "site_published_at": "2026-11-27T15:15:00Z",
                "en": {"title": "Example"}, "zh": {"title": "新闻"}
            }]}))
            for locale, suffix, url in (("en", "daily-ai-news", URL), ("zh", "ai-news-daily", ZH_URL)):
                ld = json.dumps({"@type": "CollectionPage", "name": "Edition", "datePublished": "2026-11-27T14:00:00+08:00",
                                 "url": f"{tracker.SITE}{locale}/{suffix}/2026-11-27/",
                                 "mainEntity": {"itemListElement": [
                    {"position": 2, "url": "never-selected"}, {"position": 1, "url": url}]}})
                put(f"{locale}/{suffix}/2026-11-27/index.html", f'<script type="application/ld+json">{ld}</script>')
                put(f"{locale}/fields/ai/index.html", '<div id="lead-story" data-story-id="article"></div>')
                put(f"{locale}/fields/empty/index.html", '<div id="lead-story" hidden data-story-id="old"></div>')
            found = tracker.discover(public, NOW)
            editions = {f"{tracker.SITE}en/daily-ai-news/2026-11-27/", f"{tracker.SITE}zh/ai-news-daily/2026-11-27/"}
            self.assertEqual(set(found), {URL, ZH_URL} | editions)
            for url in editions:
                self.assertEqual(found[url]["published_at"], NOW - timedelta(hours=25))
                self.assertEqual(found[url]["cohorts"], ["ai-edition"])
            for url in (URL, ZH_URL):
                row = found[url]
                self.assertEqual(row["published_at"], tracker.timestamp("2026-11-27T15:15:00Z"))
                self.assertEqual(row["cohorts"], ["daily-ai:2026-11-27", "field:ai"])
            rows = [dict(row, checkpoints={}) for row in found.values()]
            report = tracker.report(rows, NOW, "google_measured")
            self.assertEqual(report["url_count"], 2)
            self.assertEqual(report["cohort_memberships"], 4)
            self.assertEqual(report["rates_by_locale"]["all"]["24"]["upcoming"], 2)
            daily = report["ai_editions"]
            self.assertEqual(daily["url_count"], 2)
            for locale in ("en", "zh"):
                rates = daily["rates_by_locale"][locale]
                self.assertEqual(rates["24"]["due"], 1)
                self.assertEqual(rates["48"]["upcoming"], 1)
                self.assertEqual(rates["72"]["upcoming"], 1)

    def test_only_nonempty_published_editions_with_matching_url_are_measured(self):
        with tempfile.TemporaryDirectory() as directory:
            public = Path(directory)
            (public / "data").mkdir()
            (public / "data/articles.json").write_text(json.dumps({"items": [{
                "id": "article", "canonical_urls": {"en": URL}, "en": {"title": "Story"},
                "site_published_at": "2026-11-27T06:00:00Z"
            }]}))
            target = public / "en/daily-ai-news/2026-11-27/index.html"
            target.parent.mkdir(parents=True)
            edition = {"@type": "CollectionPage", "name": "Edition", "datePublished": NOW.isoformat(),
                       "url": f"{tracker.SITE}en/daily-ai-news/2026-11-27/",
                       "mainEntity": {"itemListElement": [{"position": 1, "url": URL}]}}
            for change in ({"mainEntity": {"itemListElement": []}}, {"datePublished": None},
                           {"datePublished": (NOW + timedelta(hours=1)).isoformat()}, {"url": URL}):
                with self.subTest(change=change):
                    ld = json.dumps({**edition, **change})
                    target.write_text(f'<script type="application/ld+json">{ld}</script>')
                    self.assertFalse(set(tracker.discover(public, NOW)) - {URL})

    def test_missed_windows_never_backfill_using_a_later_inspection(self):
        published = NOW - timedelta(hours=50)
        self.assertEqual(tracker.checkpoint_state(published, {}, 24, NOW), "missed")
        self.assertEqual(tracker.checkpoint_state(published, {}, 48, NOW), "due")
        self.assertEqual(tracker.checkpoint_state(published, {}, 72, NOW), "upcoming")
        row = {"url": URL, "published_at": published, "checkpoints": {}}
        conn = Mock()
        with patch.object(tracker, "utcnow", return_value=NOW), patch.object(
            tracker, "inspect_url", return_value={"status": "indexed", "observed_at": NOW.isoformat()}
        ) as inspect:
            for _ in range(2):
                tracker.update_checks(conn, Mock(), [row], None)
            inspect.assert_called_once_with(None, URL)
        self.assertEqual(set(row["checkpoints"]), {"48"})
        conn.commit.assert_called_once()

    def test_permission_probe_calls_both_readonly_endpoints_without_writing(self):
        with patch.object(tracker, "inspect_url") as inspect, patch.object(tracker, "search_buckets") as analytics:
            tracker.verify_access(None, URL, NOW)
        inspect.assert_called_once_with(None, URL)
        analytics.assert_called_once_with(None, {URL}, date(2026, 11, 23), date(2026, 11, 23), hourly=False)

    def test_inspection_errors_and_missing_data_do_not_become_negative_observations(self):
        session = Mock()
        session.post.return_value.ok = False
        session.post.return_value.status_code = 403
        with self.assertRaisesRegex(RuntimeError, "HTTP 403"):
            tracker.inspect_url(session, URL)
        session.post.return_value.ok = True
        session.post.return_value.json.return_value = {"inspectionResult": {"indexStatusResult": {"verdict": "VERDICT_UNSPECIFIED"}}}
        self.assertEqual(tracker.inspect_url(session, URL)["status"], "unknown")

    def test_rate_limit_retries_before_recording_observation(self):
        limited = Mock(ok=False, status_code=429)
        ok = Mock(ok=True)
        ok.json.return_value = {"rows": []}
        session = Mock()
        session.post.side_effect = [limited, limited, ok]
        with patch.object(tracker.time, "sleep") as delay:
            result = tracker.gsc_post(session, tracker.ANALYTICS, {})
        self.assertEqual(result, {"rows": []})
        self.assertEqual(delay.call_count, 2)

    def test_transient_url_error_preserves_siblings_and_remains_due(self):
        rows = [{"url": u, "published_at": NOW - timedelta(hours=25), "checkpoints": {}} for u in (URL, ZH_URL)]
        result = {"status": "not_indexed", "observed_at": NOW.isoformat()}
        conn = Mock()
        with patch.object(tracker, "utcnow", return_value=NOW), patch.object(
            tracker, "inspect_url", side_effect=[tracker.GSCError(503), result, result]
        ) as inspect:
            self.assertEqual(tracker.update_checks(conn, Mock(), rows, None), 1)
            self.assertEqual(rows[0]["checkpoints"], {})
            self.assertEqual(rows[1]["checkpoints"], {"24": result})
            self.assertEqual(tracker.update_checks(conn, Mock(), rows, None), 0)
        self.assertEqual(inspect.call_count, 3)
        self.assertEqual(conn.commit.call_count, 2)

    def test_rate_denominator_only_includes_measured_urls(self):
        make = lambda url, status: dict(url=url, locale="en", cohorts=["field:ai"], published_at=NOW-timedelta(hours=36),
                                        checkpoints={"24": {"status": status}} if status else {})
        rates = tracker.report([make("a", "indexed"), make("b", ""), make("c", "unknown"), make("d", "not_indexed")],
                               NOW, "google_measured")["rates_by_locale"]["en"]["24"]
        self.assertEqual(rates, {"indexed": 1, "missed": 1, "unknown": 1, "not_indexed": 1,
                                 "measured": 2, "index_rate": .5})

    def test_hour_buckets_and_reporting_lag(self):
        session = Mock()
        session.post.return_value.ok = True
        session.post.return_value.json.return_value = {"rows": [
            {"keys": [URL, "2026-11-18T17:00:00-08:00"], "impressions": 3},
            {"keys": [URL, "2026-11-18T09:00:00-08:00"], "impressions": 1},
            {"keys": [ZH_URL, "2026-11-18T08:00:00-08:00"], "impressions": 0},
        ]}
        result = tracker.search_buckets(session, {URL, ZH_URL}, date(2026, 11, 18), date(2026, 11, 20), hourly=True)
        self.assertEqual(result, {URL: "2026-11-18T17:00:00+00:00"})
        self.assertEqual(session.post.call_args.kwargs["json"]["dataState"], "hourly_all")
        row = {"url": URL, "published_at": NOW - timedelta(days=4), "analytics": {}}
        with patch.object(tracker, "search_buckets", side_effect=[{}, {}, {URL: "2026-11-25"}, {}]) as api:
            tracker.update_analytics(Mock(), Mock(), [row], None, NOW)
            self.assertNotIn("first_final_date_pt", row["analytics"])
            tracker.update_analytics(Mock(), Mock(), [row], None, NOW + timedelta(hours=3))
            self.assertEqual(api.call_count, 2)
            tracker.update_analytics(Mock(), Mock(), [row], None, NOW + timedelta(hours=12))
            self.assertEqual(api.call_count, 4)
        self.assertEqual(row["analytics"]["first_final_date_pt"], "2026-11-25")
        self.assertEqual(row["analytics"]["first_seen_in_api_at"], (NOW + timedelta(hours=12)).isoformat())


if __name__ == "__main__":
    unittest.main()
