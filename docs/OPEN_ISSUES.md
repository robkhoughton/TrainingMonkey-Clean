# Open Issues

Tracked follow-ups that aren't yet closed out. Remove an entry once resolved.

## Drop `weekly_recommendation` / `pattern_insights` columns from `llm_recommendations`

**Opened:** 2026-07-16
**Target review date:** 2026-07-23 (~1 week)

**Context:** Two bugs were fixed 2026-07-16 — a legacy 3-section daily-Rx prompt and a
platform-wide stale rest-day placeholder (206 rows across ~50 users, see
[[project_daily_rx_and_restday_bugs_july2026]] in Open Brain / auto-memory). As part of
that cleanup, all in-code plumbing that generated or forwarded `weekly_recommendation`
and `pattern_insights` was removed — every producer and consumer across
`llm_recommendations_module.py` and `strava_app.py` now omits these keys, and
`save_llm_recommendation()` writes `NULL` for both going forward.

**Deliberate choice — schema left untouched.** The `weekly_recommendation TEXT` and
`pattern_insights TEXT` columns in `llm_recommendations` were NOT dropped, as risk
avoidance in case something was missed and needs a quick rollback.

**Action:** If the app has been running cleanly for about a week with no
KeyError/DB-write regressions tied to this change, drop both columns via a migration
(`ALTER TABLE llm_recommendations DROP COLUMN weekly_recommendation, DROP COLUMN pattern_insights;`).
If anything surfaced in the meantime, investigate before dropping.

## Cloud SQL v4 cutover: follow-through

**Opened:** 2026-12-04

**State:** Production runs on `train-monk-db-v4` (PostgreSQL 17, 10 GB, auto-resize off). `train-monk-db-v3` is stopped. Instance-name edits were committed 2026-12-04; `app/deploy_strava_force.bat` (gitignored) is updated locally. `DATABASE_RULES_UPDATED.md`, `database_schema_rules.md` and `docs/_archive/` still name v3.

**Verified on v4 by Rob 2026-12-04:** login and Strava sync. **Not yet verified:** AI generation, the 1 am sync and 2 am recommendations (first runs 2026-12-05).

**Rollback (while v3 exists):** start v3, `ALTER DATABASE "train-d" RESET default_transaction_read_only` (from a read-write session), restore `database-url` version 53, set the Cloud Run service back to v3, and copy across anything written to v4.

**Cleanup, not before about 2026-12-11, each deletion confirmed by Rob:** instance `train-monk-db-v3`; bucket `dev-ruler-460822-e8-db-migration` (full user data; decide whether to keep `archive/timeart-final-2026-12-04.sql.gz`); Cloud Run `timeart-web` (ingress now internal); paused `timeart-*` scheduler jobs; `timeart-*` secrets.

**Errors seen when exercising GET routes (present on the old database too):**
- `/api/landing-chart-data` logs "cannot access local variable 'datetime'" (still returns 200).
- `/api/user/onboarding-status` 500: `'list' object has no attribute 'get'`; onboarding progress also logs an invalid `OnboardingStep` value `'onboarding_step'`.
- `/api/activities-management` 500: `unsupported type for timedelta days component: str`.
- `/api/tutorials/stats` 500: syntax error at `onboarding_tutorial_system.py` line 1456.
- User journey funnel SQL: "aggregate function calls cannot contain window function calls".
- Legal status: `'str' object has no attribute 'isoformat'`.
- Admin and migration routes import missing modules `existing_user_migration`, `trimp_deployment_monitor`, `historical_trimp_recalculation`.

## Conditional / later

Plain bullets, not tasks. When a condition is met, the next step becomes an item in the vault's YTM tracker (`YTM_Admin/Open_Items.md`).

- Optional (from the 2026-10-29 daily note): a `docs/reference/` paired doc for `app/coaching_context/late_race_pacing.md`, now that its sources are in Zotero.
