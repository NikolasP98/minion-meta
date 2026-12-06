---
id: 2026-12-05-hub-scope-save-migration-lock-tick-alert
title: "CRM account scope saves without losing edits; migrations stop waiting on long readers; a stopped tick can alert"
status: draft
created: 2026-12-05
updated: 2026-12-05
repos: [minion_hub]
tags: [data, migrations, infra]
effort: S
source: minion-backend-ddia-review-2026-12-05
---

# CRM account scope saves without losing edits; migrations stop waiting on long readers; a stopped tick can alert

Findings 4, 5 and 7 of the backend architecture review of 2026-12-05 (Kip memory,
`minion-backend-ddia-review-2026-12-05.md`). The owner approved building all three ("Yes, all
three"), as pull requests, no merge. One hub pull request per finding, base `master`. Code anchors
are hub master `9f74c76a6`; every anchor in the review still holds there.

## 1. CRM account scope (finding 4)

**AS-IS.** `addCrmAccount`, `removeCrmAccount`, `updateCrmAccount` and `ensureAccountInScope`
(`src/server/services/crm-contacts.service.ts:2375`, `:2623-2669`) read the saved account list,
change it in JavaScript and write the whole list back in a second transaction
(`persistConfigs`, `:2603`). Two saves that overlap lose one change: an admin pauses an account
while a Meta reconnect adds a page, and one of the two is gone. `getCrmSettings` (`:2356-2365`)
turns any read error into `accounts: null`, which means "legacy org, every account in scope": a
failed read during "remove" rebuilds the list from every linked account and saves it (removed
accounts come back, pauses are cleared); harvest pulls every account; a Meta connect silently
skips the new page.

**TO-BE.** Two overlapping scope saves both land. A failed read fails the request (the harvest
run, the account route, the Meta connect) and writes nothing. Invariants: an org with no saved
list is still legacy ("every account in scope"); the first save of a legacy org still snapshots
the live ledger; other keys in `crm_settings` (`winAnalysis`, `deposit`) are untouched.

**DELTA.**
- The write is a compare-and-set on the stored list: `insert … on conflict (org_id) do update set
  value = value || {accounts: new} where value->'accounts' is not distinct from <the list read>`.
  Zero rows written means someone else saved first: re-read, re-apply the change, retry, at most
  3 attempts, then HTTP 409 "settings changed, try again". The legacy ledger scan runs before the
  write, outside any transaction.
- `getCrmSettings` no longer catches read errors. A missing row still reads as legacy.
- Proof: a PGlite test forces the race (a second save lands between the first one's read and
  write); both changes survive. Unit tests: a read error during add, remove, pause, Meta connect
  and harvest rejects and writes nothing; a first save on an org with no row succeeds.

## 2. Migration lock timeout (finding 5)

**AS-IS.** `applyHubMigration` (`scripts/db-migrate-core.ts:12-25`) takes the migration advisory
lock and runs the file with no `lock_timeout`. An `ALTER TABLE messages` waits behind any long
reader, and every later query on `messages` queues behind the waiting ALTER for as long as that
reader runs (statements of 9–50 s on `messages` were recorded in production). Nothing stops a
migration that breaks the code still running (the previous Vercel deployment until the new one
is live, and the netcup hub worker until it is redeployed).

**TO-BE.** A production migration that cannot get its table lock within 5 s gives up, waits a
moment and tries again, and fails the build after 3 attempts; the previous deployment keeps
serving. Concurrent builds still wait for each other on the advisory lock. A pull request that
adds a contracting statement fails CI unless it carries the `contract-step` label. The hub
migration guidance states the expand-then-contract rule. Invariants: where and how migrations
run is unchanged.

**DELTA.**
- `set local lock_timeout = '5s'` right after `pg_advisory_xact_lock`; retry the file on SQLSTATE
  `55P03` (lock not available), 3 attempts.
- `scripts/qa/check-migration-compat.ts`, run in the existing `migration-seed-pairing` CI job:
  fails a changed migration with `drop column`, `drop table`, `rename`, `set not null`, a column
  type change, or a `drop constraint`/`drop index` whose name the same file does not re-create,
  unless the PR has the `contract-step` label.
- Hub `AGENTS.md`: expand, then contract; a release with migrations also redeploys the netcup
  worker.
- Proof: native PostgreSQL test (jobs lane): a migration blocked by a held lock fails after its
  retries; concurrent runner calls still serialize. Unit tests for the check: fails on
  `alter column … set not null`, passes with the label, passes a drop that the file re-creates.

## 3. Alert when the tick stops (finding 7)

**AS-IS.** `/api/jobs/tick` (`src/routes/api/jobs/tick/+server.ts`) runs every 30 minutes on the
netcup hub worker. It stores each sweep's error in the response and answers 200; nothing outside
the box notices when the tick stops running (nine netcup ticks were silently missing for seven
weeks in 2026). Two comments in the route still describe a 5-minute Vercel cron and a per-minute
netcup line; neither exists.

**TO-BE.** After a tick where nothing reported an error, the hub pings the URL in
`JOBS_TICK_HEARTBEAT_URL` (same pattern as the gateway's `BACKUP_HEARTBEAT_URL`). An external
dead-man check can then alert when pings stop. Unset means no ping and no error; a failed ping is
logged and never fails the tick. No service is chosen and the variable is set nowhere: the owner
has not picked the service or the alert recipient.

**DELTA.**
- The route pings with a 15 s timeout when the variable is set and no result carries an `error`.
  The two stale comments are corrected.
- Proof: route tests: ping on a clean tick; no ping when a sweep errors or a per-org result has an
  error; no ping when unset; a failing ping still returns 200 with the same body.
- Takes effect only after the netcup hub worker is redeployed (it runs a build from 2026-11-25)
  and the variable is set there.

## Out of scope

Choosing or signing up for the alert service, setting the variable, redeploying the netcup
worker, statement time limits (finding 8), testing the previous release's code against the new
schema in CI.
