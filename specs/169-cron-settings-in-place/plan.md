# Implementation plan: Schedules (cron) apply settings changes in place

**Branch** `NikolasP98/cordis-timers-cron-heartbeat` (minion-meta, spec only) · **Date** 2026-12-12 · **Spec** [spec.md](spec.md) · **Contract** [contracts/cron-update-config.md](contracts/cron-update-config.md)

## Summary

Keep one cron scheduler for the gateway's whole life. Apply hot-reloaded `cron.*` settings changes with a new synchronous `CronService.updateConfig({ cronEnabled })`, the way heartbeat already works. Check the flag inside the tick's claim lock right before the mark, and in boot recovery's catch-up loop. Register `cron.stop()` at shutdown unconditionally. This removes the two remaining reload faults on hot reloads (a reminder sent twice, and "off" not stopping the timer) and stops fault 2 from following an in-process restart. A `cron.store` change waits for the next restart, with a warning. Slice 1 is one minion-ai PR to `DEV`, with no switch and no Cordis.

## Technical context

- **Language and runtime:** TypeScript, Node 22+ (minion-ai gateway, pnpm workspace).
- **Code touched:** `src/platform/cron/service/` (`state.ts`, `ops.ts`, `timer.ts`), `src/platform/cron/service.ts`, and in `src/gateway/` the reload handler, `server-cron.ts` and `server.impl.ts`. The contract lists every change by line. No reload rule changes.
- **Storage:** the schedule file (`jobs.json` or `cron.store`), unchanged in format. Running markers keep their meaning.
- **Testing:** Vitest. Unit tests use `createCronStoreHarness` (`src/platform/cron/service.test-harness.ts:27`) and may use fake timers. Gateway tests follow the spec's test rules: schedules switched on in the harness, reloads through the captured `onHotReload` with the fixture `cron.store`, a blocking isolated runner, a mocked `CronService` subclass to reach the scheduler, real timers with bounded polling. Gateway tests go in the gateway lane (`vitest.gateway.config.ts`, `src/gateway/**/*.test.ts`; not `*.e2e.test.ts`, which CI does not run). Run focused files only. Never run `pnpm test` at the gateway root.
- **Gates:** `pnpm tsgo` (run `pnpm baml:generate` first in a fresh worktree), oxlint and oxfmt on touched files, `pnpm build`, `pnpm release:check`, PR CI, and both full Linux Node shards through `gh workflow run ci.yml --ref <branch>`.
- **Scale:** one scheduler per gateway process. Settings changes are rare operator edits; frequency in production is unmeasured.

## Constitution check

| Principle | Status |
| --- | --- |
| I. Spec before code | Spec, plan and tasks come before any gateway code. This PR has no code |
| II. AS-IS, TO-BE, DELTA with evidence | AS-IS is line-pinned to `DEV` `0b263bff9e34`. T-1, T-2, T-3, T-7, T-10 and the `stop()` case of T-4c must fail on that commit before the change |
| III. Slice-scoped delivery | Slice 1 = one minion-ai PR to `DEV`, from its own worktree, with gates run before it opens |
| IV. Required build steps | No UI, route, endpoint or user-facing string is added. RBAC is unchanged because the `cron.*` methods and their scopes stay as they are |
| V. Security and data gates | Tagged `data`: the slice changes when running markers are written to the schedule file (rule R-1). Owner approval of this spec before code, and owner merge |

No violations. Nothing to justify under complexity tracking.

## Design

The [contract](contracts/cron-update-config.md) lists the changes per file and line. In short: the scheduler gains `updateConfig`, three optional state flags and a stopped state; the reload calls `updateConfig` instead of swapping schedulers; the gateway keeps the last applied cron settings for retention and the webhook; shutdown always stops the scheduler. The intended test changes are in spec FR-02.

No data model change: the file format, marker field and run log stay as they are. This plan therefore has no `data-model.md` and no `quickstart.md`. Verification is the test table in the spec.

## Slices

- **Slice 1 (this plan):** everything in the spec's FR-01 to FR-07, with tests T-0 to T-10.
- **Later:** see "Direction after slice 1" in the spec. Each later item gets its own spec or revision.
