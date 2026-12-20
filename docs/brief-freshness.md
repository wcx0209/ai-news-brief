# How the rolling brief stays current

The daily workflow collects at 06:00 and 18:00 UTC. The timestamp in
`config/daily-last-success.txt` identifies the slot committed with the last
successful collection. Republishing from the database leaves this file alone.
The slot gate runs after obtaining the daily workflow's concurrency lock and
reads current main. A manual run with no recovery slot still forces a run.

At minute 17 each hour the watchdog checks for missed collections and checks
the live site. A missing slot is eligible after 15 minutes. It will not start
a second queued or running job. Only one recovery may be requested per slot.
An ordinary delayed run skips a slot already published by a recovery.
GitHub can delay both schedules. Manual watchdog runs default to audit only.
The audit checks both AI pages and feeds, latest JSON, the news sitemap and
the last successful export. Allow 20 minutes for deployment. A feed older
than a day fails the check even if all the live editions have rolled to empty.

Cloudflare Pages serves a pre-rendered edition for each requested time.
The generator stores shared HTML fragments in the adjacent rolling.json.
The initial snapshot and every retained version use the same template. Both
languages use original publication time for the 48-hour brief and AI RSS.
The news sitemap uses the time PolyEmergence first published the story.
Archive pages, dated editions and permanent archive feeds retain older news.
While healthy, the watchdog needs no model, database, git push or extra build.
Only a real missing collection uses the usual daily collection resources.

Editorial comparisons in src/ai_article_context.py and src/ai_topic_notes.py
are tied to specific reports. Check the original sources and translations
before adding a new pair. Update the comparison revision timestamp for newly
edited notes only. Topic timelines follow the public archive on every export.
