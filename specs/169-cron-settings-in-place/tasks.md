# Tasks: Schedules (cron) apply settings changes in place — slice 1

**Input:** [spec.md](spec.md), [plan.md](plan.md), [contracts/cron-update-config.md](contracts/cron-update-config.md)
**Repository:** minion-ai, branch from `DEV`, one PR to `DEV`. Paths are relative to that repository.
**Format:** `[ID] [P?] description`. `[P]` means the task can run in parallel with the other `[P]` tasks in its phase.

Tests come first. Commit T-1, T-2, T-3, T-7 and T-8 failing on `DEV` before writing any fix. Record each failure output in the PR body.

Gateway-lane tests must boot a gateway that calls `start()` on the scheduler. A minimal test gateway skips it (`server.impl.ts:1436`), and after this change a reload no longer starts a scheduler. Timer checks read the scheduler's own `state.timer`, never the global fake-timer count: a running job also holds a timeout timer (`timer.ts:268`).

## Phase 1: Tests that reproduce the faults (must fail on `DEV`)

- [ ] S001 [P] T-1: in `src/gateway/server.reload-cron-schedules.test.ts` (gateway lane), boot with a real `CronService` and a fixture file holding one due one-shot job. Block its runner on a deferred promise. Send a `cron.sessionRetention` hot reload. **Before** releasing the runner, advance the fake clock so any scheduler armed by the reload ticks, and assert the runner was called once. Then release, flush, and assert one send and no running marker in the file. On `DEV` the runner is called twice before release.
- [ ] S002 [P] T-2: in the same file, start a job with a blocked runner and send a `cron.enabled: false` hot reload. **Release** the runner and flush. Then `cron.add` a recurring job over RPC and advance the clock past several of its due times. Assert the added job's runner is never called and the scheduler's `state.timer` is `null`. On `DEV` the old scheduler re-arms after the run and runs the added job.
- [ ] S003 [P] T-3 (rule R-1): in the same file, start a manual `cron.run` of job X whose runner blocks, so X holds the file's lock. Make job Y due and advance the clock so a tick passes its entry check and waits for the lock. Send a `cron.enabled: false` hot reload. Release X and flush. Assert Y's runner is never called, and no job in the file has `runningAtMs` set. On `DEV` the old scheduler's waiting tick claims and runs Y.
- [ ] S004 [P] T-7: rewrite `src/gateway/server.reload-cron-context.test.ts:84` (intended change 2). After a `cron.store` change, assert:
  - `buildGatewayReloadPlan(["cron.store"]).restartCron` is still `true` (the helper at `:56-62` stays);
  - one warning through `logReload.warn`, naming no path;
  - `cron.status` and the request context keep the old path;
  - a job in the old file still runs.

  Add a case where the reload adds the whole `cron` section with a new `store`; it warns too. On `DEV` the path switches live.
- [ ] S005 [P] T-8: in `src/gateway/server.reload-cron-schedules.test.ts`, spy on `CronService` construction. After boot, make three hot reloads: off, on, and a retention change. Assert 0 new constructions. On `DEV` there are 3.
- [ ] S006 Run the five tests on `DEV` and save their failure output: `pnpm exec vitest run --config vitest.gateway.config.ts <file>`.

## Phase 2: Scheduler changes (`src/platform/cron/`)

- [ ] S007 In `service/state.ts`, add `stopped`, `startCalled` and `bootRecoveryDone` (all `boolean`, `false` at creation).
- [ ] S008 In `service/ops.ts`:
  - `start()` sets `startCalled` before the lock; inside it, returns at once when `bootRecoveryDone` or `stopped` is set; sets `bootRecoveryDone` after recovery.
  - `stop()` sets `stopped`, then clears the timer.
  - Add `updateConfig` per the contract, and expose it on `CronService` in `service.ts`.
- [ ] S009 In `service/timer.ts`:
  - `onTimer` returns at entry when schedules are off or `stopped` is set (before `:190`).
  - The claim's first step inside the lock (`:213`) returns `[]` when schedules are off or `stopped` is set.
  - `armTimer` also returns when `stopped` is set (`:153`).
  - Retention at `:353` reads `state.deps.currentConfig?.().cron ?? state.deps.cronConfig`.
  - Leave the run loop and the result step as they are.
- [ ] S010 [P] Unit tests with `createCronStoreHarness`:
  - T-4: on after a disabled boot: `updateConfig` before `start()` reads nothing and arms nothing; `start()` recovers once; a later off/on and a second `start()` do not recover again.
  - T-5: off and on during a run.
  - T-9: after `stop()`, `updateConfig` and `start()` do nothing, and a tick running at `stop()` does not re-arm when it ends.

## Phase 3: Gateway wiring (`src/gateway/`)

- [ ] S011 In `server-core/server-cron.ts`:
  - Read `cron.webhook` and `cron.webhookToken` from `loadConfig()` in the finished-event handler (`:226-227`).
  - Remove `cronEnabled` from `GatewayCronState` (`:26`) and from the return value (`:327`).
- [ ] S012 In `server-core/server-reload-handlers.ts`:
  - Replace the cron branch (`:117-131`) with the contract's caller: the `cron.store` warning through `logReload.warn`, then a non-awaited `updateConfig`. Log rejections through `logCron`. Keep `nextState.cronState` as it is.
  - Remove the `stopCron` and `startCron` parameters (`:88-89`) and the `buildGatewayCronService` import (`:31`). Keep the `GatewayCronState` type import.
- [ ] S013 In `server.impl.ts`, delete `stopOwnedCron` (`:1245-1252`), `cronOwners` (`:1209`, `:1231`), `cronOwnershipSequence` (`:1210`) and the `stopCron`/`startCron` arguments (`:1860-1862`). Change the getter comment at `:1531` to say the scheduler and path are fixed for the process.
- [ ] S014 [P] T-6: a gateway-lane test that changes `cron.webhook` and retention and checks their next use (fake fetch, fake reaper clock).
- [ ] S015 Intended change 3: rewrite `server.reload-cron-context.test.ts:123`. Add reminder A, make a hot reload that keeps schedules on, run A with `cron.run` in `force` mode so its own run removes it (`deleteAfterRun`), add B, and expect only `["reminder-b"]`. Remove the outside file rewrite at `:144-145`.
- [ ] S016 Intended change 1: in `server.reload.e2e.test.ts`, add `updateConfig = vi.fn(async () => {})` to the mock (`:18-24`), and change `:279-281` to one instance, `updateConfig` called once, and no `stop` or `start` from the reload. Run it locally with `vitest.e2e.config.ts`.

## Phase 4: Gates and PR

- [ ] S017 T-0: run the FR-01 tests unchanged:
  - every `src/platform/cron/*.test.ts` file, including `service.prevents-duplicate-timers.test.ts`;
  - `src/gateway/config-reload.test.ts`;
  - `src/gateway/server.cron.e2e.test.ts`, locally with `vitest.e2e.config.ts`.
- [ ] S018 Run `pnpm tsgo`, then oxlint and `oxfmt --check` on the touched files.
- [ ] S019 Run `pnpm build`, then `pnpm release:check`. Quote the last line.
- [ ] S020 Open a draft PR to `DEV`. The body includes the S006 failure output, the three intended test changes, and the "Not covered" list. Run `gh workflow run ci.yml --ref <branch>` and wait for both full Linux Node shards. The `secrets` job always fails on a manual run.
- [ ] S021 Mark the PR ready once it is green. A human merges it, because the slice is tagged `data`.

## Dependencies

- S006 needs S001 to S005.
- Phase 2 and Phase 3 start after S006.
- S009 and S010 need S007 and S008.
- S012 needs S008. S013 needs S012.
- Phase 4 needs everything before it.
