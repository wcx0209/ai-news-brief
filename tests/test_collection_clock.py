import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from collection_clock import utc_slot, stamp, due_for_collection, allow_recovery
from verify_freshness import verify_export


class CollectionClockTest(unittest.TestCase):
    def test_stale_deployment_and_grace_period(self):
        now = datetime(2026, 12, 20, 9, tzinfo=timezone.utc)
        slot = utc_slot(now)
        old = now - timedelta(hours=12)
        verify_export(old, now, now - timedelta(minutes=10), slot)
        verify_export(now, now, slot, slot)
        with self.assertRaises(ValueError):
            verify_export(old, now, now - timedelta(minutes=22), slot)
        with self.assertRaises(ValueError):
            stale = now - timedelta(days=3)
            verify_export(stale, now, stale, stale)

    def test_slots_and_utc_rollover(self):
        for hour, expected in [(0, "19T18"), (5, "19T18"), (6, "20T06"), (17, "20T06"), (18, "20T18")]:
            now = datetime(2026, 12, 20, hour, tzinfo=timezone.utc)
            self.assertEqual(stamp(utc_slot(now)), f"2026-12-{expected}:00:00Z")

    def test_published_and_delayed_dispatches(self):
        now = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
        last = utc_slot(now)
        previous = last.replace(day=19, hour=18)
        self.assertFalse(due_for_collection(now, last)[0])
        self.assertTrue(due_for_collection(now, previous)[0])
        self.assertFalse(due_for_collection(now, previous, stamp(previous))[0])
        self.assertTrue(due_for_collection(now, previous, stamp(last))[0])

    def test_automatic_attempts_are_bounded(self):
        now = datetime(2026, 12, 20, 6, 17, tzinfo=timezone.utc)
        self.assertFalse(allow_recovery(now.replace(minute=14), [])[0])
        self.assertTrue(allow_recovery(now, [])[0])
        for status in ("queued", "in_progress", "waiting", "pending"):
            self.assertFalse(allow_recovery(now, [{"status": status}])[0])
        failed = dict(status="completed", conclusion="failure", createdAt=stamp(now), displayTitle="Normal")
        self.assertTrue(allow_recovery(now, [failed])[0])
        self.assertFalse(allow_recovery(now, [failed, failed])[0])
        backup = dict(failed, displayTitle="Recover " + stamp(utc_slot(now)))
        self.assertFalse(allow_recovery(now, [backup])[0])
        self.assertTrue(allow_recovery(now.replace(hour=19), [backup])[0])
