# Implementation plan: Schedules (cron) apply settings changes in place

**Branch** `NikolasP98/cordis-timers-cron-heartbeat` (minion-meta, spec only) · **Date** 2026-12-11 · **Spec** [spec.md](spec.md) · **Contract** [contracts/cron-update-config.md](contracts/cron-update-config.md)

## Summary

Keep one cron scheduler for the gateway's whole life. Apply `cron.*` settings changes with a new `CronService.updateConfig`, the way heartbeat already works. This removes the two remaining reload faults: a reminder sent twice, and "off" not stopping the timer. A `cron.store` change waits for the next restart. Slice 1 is one minion-ai PR to `DEV`, with no switch and no Cordis.

## Technical context

- **Language and runtime:** TypeScript, Node 22+ (minion-ai gateway, pnpm workspace).
- **Code touched:** `src/platform/cron/` (service and timer) and `src/gateway/` (reload handler, cron wiring, reload rules).
- **Storage:** the schedule file (`jobs.json` or `cron.store`), unchanged in format. Running markers keep their meaning.
- **Testing:** Vitest. Unit tests use `createCronStoreHarness` (`src/platform/cron/service.test-harness.ts:27`). Gateway tests go in the gateway lane (`vitest.gateway.config.ts`, `src/gateway/**/*.test.ts`; not `*.e2e.test.ts`, which CI does not run). Run focused files only. Never run `pnpm test` at the gateway root.
- **Gates:** `pnpm tsgo` (run `pnpm baml:generate` first in a fresh worktree), oxlint and oxfmt on touched files, `pnpm build`, `pnpm release:check`, PR CI, and both full Linux Node shards through `gh workflow run ci.yml --ref <branch>`.
- **Scale:** one scheduler per gateway process. Settings changes are rare operator edits; frequency in production is unmeasured.

## Constitution check

| Principle | Status |
| --- | --- |
| I. Spec before code | Spec, plan and tasks come before any gateway code. This PR has no code |
| II. AS-IS, TO-BE, DELTA with evidence | AS-IS is line-pinned to `DEV` `0b263bff9e34`. T-1, T-2, T-7 and T-8 must fail on that commit before the change |
| III. Slice-scoped delivery | Slice 1 = one minion-ai PR to `DEV`, from its own worktree, with gates run before it opens |
| IV. Required build steps | No UI, route, endpoint or user-facing string is added. RBAC is unchanged because the `cron.*` methods and their scopes stay as they are |
| V. Security and data gates | Tagged `data`: the slice changes how running markers are cleared. Owner approval of this spec before code, and owner merge |

No violations. Nothing to justify under complexity tracking.

## Design

Files for slice 1, with what each one changes:

| File | Change |
| --- | --- |
| `src/platform/cron/service/state.ts` | Add `stopped` and `bootRecoveryDone` to `CronServiceState` |
| `src/platform/cron/service/ops.ts` | Add `updateConfig` (contract). `start()` sets `bootRecoveryDone`. `stop()` sets `stopped` |
| `src/platform/cron/service/timer.ts` | `onTimer` returns at entry when schedules are off. The run loop checks the flag before each job. Claimed jobs that never started get their marker cleared in the result section |
| `src/platform/cron/service.ts` | Expose `updateConfig` |
| `src/gateway/server-core/server-cron.ts` | Export `resolveCronLiveSettings`. Read webhook, token, default agent and session store from the current config at use |
| `src/gateway/server-core/server-reload-handlers.ts` | The cron branch calls `updateConfig` instead of stop, build and start |
| `src/gateway/config-reload.ts` | Add the `cron.store` rule with kind `none`, and the warning |
| `src/gateway/server.impl.ts` | Stop passing `stopCron`/`startCron` to the reload handler, if nothing else uses them |

No data model change: the file format, marker field and run log stay as they are. This plan therefore has no `data-model.md` and no `quickstart.md`. Verification is the test table in the spec.

## Research notes

The in-place evaluation of 10 December (OD-1 report) found:
- One scheduler removes both remaining faults.
- The in-process gateway restart, crash replay, the unreadable-file loop and the forced-run timeout are out of reach of this design. The spec lists them under "Not covered".

The owner chose this design on 11 December.

## Slices

- **Slice 1 (this plan):** everything in the spec's FR-01 to FR-07, with tests T-0 to T-9.
- **Later:** see "Direction after slice 1" in the spec. Each later item gets its own spec or revision.
