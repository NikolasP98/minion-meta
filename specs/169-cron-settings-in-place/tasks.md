# Tasks: Schedules (cron) apply settings changes in place — slice 1

**Input:** [spec.md](spec.md), [plan.md](plan.md), [contracts/cron-update-config.md](contracts/cron-update-config.md)
**Repository:** minion-ai, branch from `DEV`, one PR to `DEV`. Paths are relative to that repository.
**Format:** `[ID] [P?] description`. `[P]` means the task can run in parallel with the other `[P]` tasks in its phase.

Tests come first. Commit T-1, T-2, T-3, T-7 and T-10 failing on `DEV` before writing any fix. Record each failure output in the PR body.

Follow the spec's test rules. In short:
- Gateway-lane tests set `process.env.MINION_SKIP_CRON = "0"` and `testState.cronEnabled = true` in their own `beforeEach`, after the harness resets them (`src/gateway/test-helpers.mocks.ts:622`, `src/gateway/test-helpers.server.ts:153`), and restore the env value afterwards. Harness gateways call `start()`: the harness sets `OPENCLAW_TEST_MINIMAL_GATEWAY` (`test-helpers.server.ts:116`), not the `MINION_TEST_MINIMAL_GATEWAY` the gateway reads (`server.impl.ts:307-308`).
- A tick claims a job through a `cron.add` sent after boot, as `server.cron.e2e.test.ts:468-481` does. Never put the job in the file before boot: boot recovery would run it under the lock, with no marker on disk.
- Gateway-lane tests use real timers and bounded polling. A "never happens" assertion waits 500 ms after the triggering step.
- Timer checks read the scheduler's own `state.timer` and `state.running` through a cast on the instance's private `state`, never the global timer count: a running job also holds a timeout timer (`timer.ts:268`). Service-level tests may use fake timers, with each advance under 10 minutes while a job runs.

## Phase 1: Tests that reproduce the faults (must fail on `DEV`)

- [ ] S001 [P] T-1: in `src/gateway/server.reload-cron-schedules.test.ts` (gateway lane), boot with schedules on and spy on `CronService` construction. `cron.add` a one-shot X with a past `at`, whose runner blocks on a deferred promise. Poll until the runner has been called once. Send a `cron.sessionRetention` hot reload and wait 500 ms. Assert the runner was called once and 0 `CronService` instances were built after boot. Release, poll until X's result is recorded, and assert no job in the file has `runningAtMs` set. On `DEV` the reload builds a second scheduler, whose first tick calls the runner again.
- [ ] S002 [P] T-2: in the same file, boot with schedules on. `cron.add` a one-shot X with a past `at` and a blocking runner; poll until it is called. Send a `cron.enabled: false` hot reload. `cron.add` a one-shot Y with a past `at`, **before** releasing X. Release X, poll until X's result is recorded, and wait 500 ms. Assert Y's runner was never called and the scheduler's `state.timer` is `null`. On `DEV` the old scheduler's result step re-reads the file, re-arms at delay 0 and runs Y.
- [ ] S003 [P] T-3 (rule R-1): in the same file, boot with schedules on. Add job X with a far-future `at`. `cron.add` a one-shot Y whose `at` is about 300 ms ahead. Start a forced `cron.run` of X whose runner blocks, so X holds the file's lock. Poll until the scheduler's `state.running` is `true`; fail if it does not become `true`. Send a `cron.enabled: false` hot reload. Release X and wait 500 ms. Assert Y's runner was never called and no job in the file has `runningAtMs` set. On `DEV` the old scheduler's waiting tick claims and runs Y.
- [ ] S004 [P] T-7 (intended change 2): edit `src/gateway/server.reload-cron-context.test.ts:84`. After a `cron.store` change, assert:
  - `buildGatewayReloadPlan(["cron.store"]).restartCron` is still `true` (the helper at `:56-62` stays);
  - one warning through `logReload.warn`, naming no path;
  - `cron.status` and the request context keep the old path;
  - the `cron.add` lines at `:103-106` expect the job in the old file and the new file empty.

  On `DEV` the path switches live.
- [ ] S005 [P] T-10: in `src/gateway/server.reload-cron-schedules.test.ts`, make boot `start()` reject with `vi.spyOn(CronService.prototype, "start").mockRejectedValue(new Error("boot failed"))`, spy on `CronService.prototype.stop`, close the gateway, and assert `stop` was called once. On `DEV` it is never called.
- [ ] S006 Run the five tests on `DEV` and save their failure output: `pnpm exec vitest run --config vitest.gateway.config.ts <file>`.

## Phase 2: Scheduler changes (`src/platform/cron/`)

- [ ] S007 In `service/state.ts`, add optional `stopped?`, `startCalled?` and `bootRecoveryDone?` to `CronServiceState`, and optional `appliedCronConfig?: () => CronConfig | undefined` to `CronServiceDeps`. Do not edit `service.issue-13992-regression.test.ts` or `service.issue-17852-daily-skip.test.ts`; they must type-check as they are.
- [ ] S008 In `service/ops.ts`:
  - `start()` sets `startCalled` before the lock; inside it, returns at once when `bootRecoveryDone` or `stopped` is set; sets `bootRecoveryDone` after recovery, also when the catch-up stopped early.
  - `stop()` sets `stopped`, then clears the timer.
  - Add `updateConfig` per the contract (no lock on either path; "on" after recovery calls `stopTimer` then `scheduleTick(state, 0)`), and expose it on `CronService` in `service.ts`.
- [ ] S009 In `service/timer.ts`:
  - Move the `setTimeout` block at `:178-182` into `scheduleTick(state, delayMs)`; `armTimer` calls it.
  - `armTimer` also returns when `stopped` is set (`:153`).
  - `onTimer` returns at entry when schedules are off or `stopped` is set (before `:190`).
  - In the claim, after `await ensureLoaded(...)` (`:214`) and before `findDueJobs`, return `[]` when schedules are off or `stopped` is set. Add no `await` between the check and the marking loop (`:228-232`).
  - In `runMissedJobs` (`:440-442`), stop the loop before a job when schedules are off or `stopped` is set.
  - Retention at `:353` reads `state.deps.appliedCronConfig ? state.deps.appliedCronConfig() : state.deps.cronConfig`.
  - Leave the run loop and the result step as they are.
- [ ] S010 [P] Unit tests with `createCronStoreHarness`:
  - T-4: `updateConfig(true)` before `start()` reads nothing and arms nothing; `start()` clears L's marker once and runs M once; off and on during a blocked run of R leaves R's marker, runs R once and does not recover again.
  - T-4b: `start()` while off reads nothing; a due one-shot D is written to the file from outside; `updateConfig(true)` clears L once and runs M and D once each; a later off/on recovers nothing and leaves `state.timer` armed at 0 ms.
  - T-4c: recovery with missed jobs M1 (blocking) and M2; "off" during M1 means M2 never runs and no marker is left in the file. Repeat with `stop()`. The `stop()` case fails on `DEV`; record it with S006.
  - T-9: after `stop()`, `updateConfig` and `start()` do nothing, and a tick running at `stop()` does not re-arm when it ends.

## Phase 3: Gateway wiring (`src/gateway/`)

- [ ] S011 In `server-core/server-cron.ts`:
  - Export `resolveCronEnabled(cfg)`, the expression at `:73`, and use it at `:73`.
  - Keep `let appliedCron = params.cfg.cron`. Pass `appliedCronConfig: () => appliedCron` to `CronService`. Read `cron.webhook` and `cron.webhookToken` from `appliedCron` in the finished-event handler (`:226-227`).
  - Replace `cronEnabled` in `GatewayCronState` (`:26`) and in the return value (`:327`) with `applyCronConfig: (next) => { appliedCron = next; }`.
- [ ] S012 In `server-core/server-reload-handlers.ts`:
  - Replace the cron branch (`:117-131`) with the contract's caller: the `cron.store` warning through `logReload.warn`, `applyCronConfig(nextConfig.cron)`, then a non-awaited `updateConfig({ cronEnabled: resolveCronEnabled(nextConfig) })`. Log rejections through `logCron`. Keep `nextState.cronState` as it is.
  - Import `resolveCronStorePath` from `../../platform/cron/store.js` and `resolveCronEnabled` beside the `GatewayCronState` type import.
  - Remove the `stopCron` and `startCron` parameters (`:88-89`) and the `buildGatewayCronService` import (`:31`).
- [ ] S013 In `server.impl.ts`:
  - Right after the scheduler is built (`:1199-1204`), add `resources.register({ component: "cron", phase: "stopping-admission", run: () => cron.stop() })`, unconditionally.
  - Reduce `startOwnedCron` (`:1211-1244`) to an initializer that waits for admission and calls `cron.start()`, with `finalize: () => {}`. Delete `OwnedCron` and `cronOwners` (`:1205-1209`, `:1231`), `cronOwnershipSequence` (`:1210`), `stopOwnedCron` (`:1245-1252`) and the `stopCron`/`startCron` arguments (`:1860-1862`).
  - Change the getter comment at `:1531` to say the scheduler and path are fixed for the process.
- [ ] S014 [P] T-6: a gateway-lane test that changes `cron.webhook` and `cron.webhookToken` and checks the next finished event (fake fetch), changes retention and checks the next sweep, then removes the whole `cron` section and checks that the next sweep uses the default retention, not the boot value.
- [ ] S015 Intended change 3: delete the test at `server.reload-cron-context.test.ts:123`. The PR body names it and the behaviour change it hid (FR-02).
- [ ] S016 Intended change 1: in `server.reload.e2e.test.ts`, add `updateConfig = vi.fn(async () => {})` to the mock (`:18-24`). Change `:279-281` to one instance, `start` called once (by boot), `stop` not called by the reload, and `updateConfig` called once. Run it locally with `vitest.e2e.config.ts`.

## Phase 4: Gates and PR

- [ ] S017 T-0: run the FR-01 tests unchanged:
  - every `src/platform/cron/*.test.ts` file, including `service.prevents-duplicate-timers.test.ts`;
  - `src/gateway/config-reload.test.ts`;
  - `src/gateway/server.cron.e2e.test.ts`, locally with `vitest.e2e.config.ts`.
- [ ] S018 Run `pnpm tsgo`, then oxlint and `oxfmt --check` on the touched files.
- [ ] S019 Run `pnpm build`, then `pnpm release:check`. Quote the last line.
- [ ] S020 Open a draft PR to `DEV`. The body includes the S006 failure output, the intended test changes, and the "Not covered" list. Run `gh workflow run ci.yml --ref <branch>` and wait for both full Linux Node shards. The `secrets` job always fails on a manual run.
- [ ] S021 Mark the PR ready once it is green. A human merges it, because the slice is tagged `data`.

## Dependencies

- S006 needs S001 to S005.
- Phase 2 and Phase 3 start after S006.
- S009 and S010 need S007 and S008.
- S012 needs S008 and S011. S013 needs S012.
- Phase 4 needs everything before it.
