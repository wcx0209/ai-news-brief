"""Gate automatic runs using UTC slots, independent of the age of any article."""
import argparse
import json
import os
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path


def utc_slot(now):
    utc = now.astimezone(timezone.utc)
    morning = utc.replace(hour=6, minute=0, second=0, microsecond=0)
    if utc < morning:
        return morning - timedelta(hours=12)
    return morning + timedelta(hours=12) if utc >= morning + timedelta(hours=12) else morning


def stamp(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def due_for_collection(now, last, requested=""):
    slot = utc_slot(now)
    if last >= slot:
        return False, "already published"
    if requested and requested != stamp(slot):
        return False, "recovery request expired"
    return True, "missing publication"


def allow_recovery(now, runs):
    slot = utc_slot(now)
    if now < slot + timedelta(minutes=15):
        return False, "within normal start window"
    if any(r["status"] != "completed" for r in runs):
        return False, "collection queued or running"
    recent = [r for r in runs if r["createdAt"] >= stamp(slot)]
    if any(r["displayTitle"] == "Recover " + stamp(slot) for r in recent):
        return False, "one recovery already attempted"
    if sum(r["conclusion"] == "failure" for r in recent) >= 2:
        return False, "automatic attempt limit reached"
    return True, "one recovery permitted"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--watch", action="store_true")
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    last = datetime.fromisoformat(Path("config/daily-last-success.txt").read_text().strip().replace("Z", "+00:00"))
    due, reason = due_for_collection(now, last, os.getenv("REQUESTED_SLOT", ""))
    if args.watch and due:
        recent = subprocess.check_output([
            "gh", "run", "list", "--repo", os.environ["GITHUB_REPOSITORY"],
            "--workflow", "daily-brief.yml", "--branch", "main", "--limit", "20",
            "--json", "createdAt,displayTitle,status,conclusion",
        ], text=True)
        due, reason = allow_recovery(now, json.loads(recent))
    slot = stamp(utc_slot(now))
    message = f"Last published collection {stamp(last)}. Current slot {slot}. Decision — {reason}."
    print(message)
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            print(f"due={str(due).lower()}\nslot={slot}", file=out)
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            print(message, file=out)


if __name__ == "__main__":
    main()
