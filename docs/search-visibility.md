# Google visibility for AI news, channels and lead articles

The [monitor workflow](../.github/workflows/search-visibility.yml) is scheduled every three hours at minute 37 UTC. After a successful push, the daily brief explicitly requests a check of the published `main` branch with `after_publication=true`. This also covers watchdog recoveries. A skipped or unchanged edition never requests a check. GitHub can delay scheduled runs. A manual dispatch with the default settings probes both read-only APIs and requests a fresh comparison.

The private Supabase report covers three overlapping groups. It counts English and Chinese canonical URLs separately within each group.

* Lead articles from field pages and the dated AI editions
* The dated AI edition pages themselves
* The three highest-importance AI stories per completed Singapore publication day, including both language versions when available as a pair

For that last group, the first registration freezes each day's sample. Ties use earliest site publication time and then story ID. The selection uses PolyEmergence publication time because a source may have published earlier. The monitor looks back seven completed days during registration and retains the last 35 days in its report. Stories already under observation reuse the same URL checkpoints. An outage or initial registration can leave historical windows without observations.

## Read the report

Open the SQL editor in the project's Supabase dashboard and run this query as the database owner. The breakdown covers headlines published in the past 35 days.

```sql
select generated_at, report->>'mode' as mode,
       report->'rates_by_locale' as lead_rates,
       report->'ai_editions'->'rates_by_locale' as edition_rates,
       report->'ai_articles'->'story_count' as ai_stories,
       report->'ai_articles'->'url_count' as ai_urls,
       report->'ai_articles'->'rates_by_locale'->'all'->'24' as ai_24h_checkpoint,
       report->'indexing_weeks' as completed_checkpoints,
       report->'ai_search' as search_comparison
from search_monitor_private.latest_report
where id = 1;
```

Each group has a `urls` array with individual status and observation times. The 24-, 48- and 72-hour checkpoints each allow six hours for an observation. For example, the 24-hour checkpoint records Google's status at an inspection from age 24 hours up to, but excluding, 30 hours. It cannot tell when Google first indexed the URL. A late check never backfills a missed checkpoint.

`index_rate` is the fraction indexed among measured URLs. The denominator excludes upcoming, due, missed and unknown results. The AI sample's `measurement_coverage` divides measured URLs by measured, missed and unknown URLs combined. Always read the counts alongside the fractions. A null rate means no conclusive measurement was available. The earliest reported impression has an hourly estimate in UTC when available, a finalized calendar date in Pacific time when available, and a timestamp for when the API first returned it.

## AI news performance

`ai_search` compares adjacent seven-day periods using finalized Google Web Search data. They end on the latest reported property date in the previous 21 Pacific days. Check `lag_days` and both date ranges. Each metric includes reported days, clicks, impressions, CTR as a fraction, and impression-weighted average position. Google can withhold low-volume queries. Missing rows have null values. A reported zero clicks means impressions occurred without a click.

| Metric | Scope |
| --- | --- |
| `site` | Entire property |
| `en_channel`, `zh_channel` | Exact canonical URLs of the English and Chinese AI field pages, across all queries |
| `en_robotics`, `zh_anthropic`, `zh_deepseek`, `en_openai`, `en_gemini` | Exact robotics field and company or model topic pages in the indicated languages |
| `en_exact`, `zh_exact` | Exact AI news phrase, ignoring case. Chinese includes AI 新闻, AI新闻 and 人工智能新闻 |
| `en_related`, `zh_related` | Broader AI news phrases, including the exact terms. English includes artificial intelligence news. Chinese includes phrases such as 今日 AI 新闻 and 人工智能动态 |

Query groups overlap with page totals. Summing them would double count impressions. The monitor requests daily aggregates without collecting individual search terms. It refreshes these comparisons at most once every 12 hours on automatic runs, with up to twelve Search Analytics requests per refresh.

The private report also compares `indexing_weeks.current` and `indexing_weeks.previous`. Each covers seven Singapore publication dates whose 72-hour checkpoint and six-hour grace period have closed. Inspect the date ranges and measured, missed and unknown counts for leads, AI editions and sampled AI articles. Empty groups contain no rates. These cohorts reuse the existing inspections.

`status` can be `ok`, `no_final_site_data`, `stale` or `unavailable`. A stale result keeps its original `checked_at` so a failed refresh cannot be mistaken for new data. Read the report-level `mode` to identify incomplete article inspections.

## Cloud access

The workflow uses the existing `INBRIEF_SUPABASE_DB_URL` GitHub Actions secret. Configure the following repository **variables** for Google Workload Identity Federation.

| Variable | Value |
| --- | --- |
| `GSC_WIF_PROVIDER` | Full workload identity provider resource name, beginning with `projects/<project-number>/locations/global/workloadIdentityPools/` |
| `GSC_SERVICE_ACCOUNT` | Google service account email with access to the `https://polyemergence.com/` Search Console property |

Enable the Search Console API for that project. Restrict the provider to this repository's numeric ID, `refs/heads/main`, and this workflow's path. Grant that identity `roles/iam.workloadIdentityUser` on the service account. The monitor requests `webmasters.readonly` and GitHub obtains short-lived credentials for each run.

While the two variables are being configured, the workflow can register newly published headlines. The Actions job summary indicates when only discovery ran. Individual page results and search metrics stay in the private database.
