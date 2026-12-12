# Implementation plan: Schedules (cron) apply settings changes in place

**Branch** `NikolasP98/cordis-timers-cron-heartbeat` (minion-meta, spec only) · **Date** 2026-12-11 (round 3) · **Spec** [spec.md](spec.md) · **Contract** [contracts/cron-update-config.md](contracts/cron-update-config.md)

## Summary

Keep one cron scheduler for the gateway's whole life. Apply hot-reloaded `cron.*` settings changes with a new synchronous `CronService.updateConfig({ cronEnabled })`, the way heartbeat already works. Check the flag inside the tick's claim lock right before the mark, and in boot recovery's catch-up loop. Register `cron.stop()` at shutdown unconditionally. This removes the two remaining reload faults on hot reloads (a reminder sent twice, and "off" not stopping the timer) and stops fault 2 from following an in-process restart. A `cron.store` change waits for the next restart, with a warning. Slice 1 is one minion-ai PR to `DEV`, with no switch and no Cordis.

## Technical context

- **Language and runtime:** TypeScript, Node 22+ (minion-ai gateway, pnpm workspace).
- **Code touched:** `src/platform/cron/` (state, ops, timer, service) and `src/gateway/` (reload handler, cron wiring, `server.impl.ts`). No reload rule changes.
- **Storage:** the schedule file (`jobs.json` or `cron.store`), unchanged in format. Running markers keep their meaning.
- **Testing:** Vitest. Unit tests use `createCronStoreHarness` (`src/platform/cron/service.test-harness.ts:27`) and may use fake timers. Gateway tests set `MINION_SKIP_CRON=0` and `testState.cronEnabled = true`, get jobs claimed through a `cron.add` sent after boot, and use real timers with bounded polling (spec, test rules). Gateway tests go in the gateway lane (`vitest.gateway.config.ts`, `src/gateway/**/*.test.ts`; not `*.e2e.test.ts`, which CI does not run). Run focused files only. Never run `pnpm test` at the gateway root.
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

Files for slice 1, with what each one changes:

| File | Change |
| --- | --- |
| `src/platform/cron/service/state.ts` | Add optional `stopped?`, `startCalled?` and `bootRecoveryDone?` to `CronServiceState`, read as `false` when absent. Add optional `appliedCronConfig?` to `CronServiceDeps` |
| `src/platform/cron/service/ops.ts` | Add `updateConfig` (contract). `start()` sets `startCalled`, returns early once recovery has run or after stop, and sets `bootRecoveryDone`. `stop()` sets `stopped` |
| `src/platform/cron/service/timer.ts` | `onTimer` returns at entry when off or stopped. The claim returns `[]` when off or stopped, after `ensureLoaded` and right before the mark. `runMissedJobs` stops when off or stopped. `armTimer` also returns when stopped; its `setTimeout` block becomes `scheduleTick(state, delayMs)`. Retention at `:353` reads `appliedCronConfig()` when wired, else the boot copy. Run loop and result step unchanged |
| `src/platform/cron/service.ts` | Expose `updateConfig` |
| `src/gateway/server-core/server-cron.ts` | Export `resolveCronEnabled(cfg)` (the `:73` expression) and use it at boot. Keep `appliedCron`, wire `appliedCronConfig`, read the webhook and token from `appliedCron` at the finished event, and return `applyCronConfig` in place of the unread `GatewayCronState.cronEnabled` |
| `src/gateway/server-core/server-reload-handlers.ts` | The cron branch warns on a `cron.store` change, calls `applyCronConfig`, then `updateConfig`, instead of stop, build and start. Import `resolveCronStorePath` and `resolveCronEnabled`. Remove the `stopCron`/`startCron` parameters and the `buildGatewayCronService` import |
| `src/gateway/server.impl.ts` | Register `cron.stop()` at `stopping-admission` right after boot builds the scheduler. Reduce `startOwnedCron` to "wait for admission, then `cron.start()`" with a no-op `finalize`. Delete `OwnedCron`, `stopOwnedCron`, `cronOwners`, `cronOwnershipSequence` and the two reload arguments. Fix the getter comment at `:1531` |
| `src/gateway/server.reload.e2e.test.ts`, `src/gateway/server.reload-cron-context.test.ts` | The intended test changes in FR-02: two edits and one deletion |

No data model change: the file format, marker field and run log stay as they are. This plan therefore has no `data-model.md` and no `quickstart.md`. Verification is the test table in the spec.

## Research notes

The in-place evaluation of 10 December (OD-1 report) found:
- One scheduler removes both remaining faults.
- Review round 1 (11 December) found a stranded-marker path in the first contract, a third test that pins the swap, and a smaller synchronous design. This plan follows the round 1 direction.
- Review round 2 (11 December) found that a tick could still claim after "off" landed during its file read, that boot recovery's catch-up ignored "off" and `stop()`, that shutdown skipped `stop()` when boot `start()` threw, and that T-1 and T-2 would pass on `DEV` as written. The claim check moved to the mark, the catch-up checks the flag, `stop()` is always registered, and the gateway tests follow the proven `cron.add`-after-boot pattern.
- Fault 1 after an in-process gateway restart, crash replay, the 2-hour stuck-marker sweep, the unreadable-file loop, the forced-run timeout and a tick armed before boot's `start()` are out of reach of this design. The spec lists them under "Not covered". Fault 2 after an in-process restart is in scope on purpose.

The owner chose this design on 11 December.

## Slices

- **Slice 1 (this plan):** everything in the spec's FR-01 to FR-07, with tests T-0 to T-10.
- **Later:** see "Direction after slice 1" in the spec. Each later item gets its own spec or revision.
