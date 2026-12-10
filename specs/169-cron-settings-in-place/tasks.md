# Tasks: Schedules (cron) apply settings changes in place — slice 1

**Input:** [spec.md](spec.md), [plan.md](plan.md), [contracts/cron-update-config.md](contracts/cron-update-config.md)
**Repository:** minion-ai, branch from `DEV`, one PR to `DEV`. Paths are relative to that repository.
**Format:** `[ID] [P?] description`. `[P]` means the task can run in parallel with the other `[P]` tasks in its phase.

Tests come first. Commit T-1, T-2, T-7 and T-8 failing on `DEV` before writing any fix. Record each failure output in the PR body.

## Phase 1: Tests that reproduce the faults (must fail on `DEV`)

- [ ] S001 [P] T-1: in `src/gateway/server.reload-cron-schedules.test.ts` (gateway lane), boot with a real `CronService` and a fixture file holding one one-shot job. Block the runner on a deferred promise and send a `cron.sessionRetention` change. Release the runner and advance timers. Assert one send on the fake channel.
- [ ] S002 [P] T-2: in the same file, send `cron.enabled: false` during a run. Then call `cron.add` over RPC and advance the clock past several due times. Assert that no job starts after the change and that no tick timer is pending.
- [ ] S003 [P] T-7: in the same file, send a `cron.store` change. Assert:
  - the plan has no `restartCron`;
  - one warning is logged;
  - `cron.status` keeps the old path;
  - a job in the old file still runs.

  Rewrite `src/gateway/server.reload-cron-context.test.ts:84` to these assertions, and point its helper at `:59-60` to a `cron.enabled` change.
- [ ] S004 [P] T-8: in the same file, apply 100 mixed `cron.*` changes, each with a due job and a concurrent `cron.add`. Assert:
  - one `CronService` instance (spy on the constructor);
  - at most one tick timer;
  - each occurrence sent once.
- [ ] S005 Run the four tests on `DEV` and save their failure output: `pnpm exec vitest run --config vitest.gateway.config.ts <file>`.

## Phase 2: Scheduler changes (`src/platform/cron/`)

- [ ] S006 Add `stopped: boolean` and `bootRecoveryDone: boolean` to `CronServiceState` in `service/state.ts`, both starting `false`.
- [ ] S007 In `service/ops.ts`:
  - `start()` sets `bootRecoveryDone = true` once it gets past its enabled check.
  - `stop()` sets `stopped = true` before it clears the timer.
- [ ] S008 Add `updateConfig` to `service/ops.ts` per the contract, and expose it on `CronService` in `service.ts`.
- [ ] S009 In `service/timer.ts`:
  - `onTimer` returns at entry when `state.deps.cronEnabled` is `false`.
  - The run loop (`timer.ts:243`) stops starting jobs once the flag is `false`.
  - Claimed jobs that never started get `runningAtMs` cleared in the result lock section, and keep `nextRunAtMs`.
- [ ] S010 [P] Unit tests with `createCronStoreHarness`:
  - T-3: claimed but not started.
  - T-4: on after a disabled boot, and a second off/on clears nothing.
  - T-5: off and on during a run.
  - T-9: `updateConfig` after `stop()`.

## Phase 3: Gateway wiring (`src/gateway/`)

- [ ] S011 In `server-core/server-cron.ts`:
  - Export `resolveCronLiveSettings(cfg)`, using the rule at `:73`.
  - Read `cron.webhook` and `cron.webhookToken` from the current config in the finished-event handler (`:226-227`).
  - Resolve the default agent and session-store path from the current config at use (`:120-125`).
- [ ] S012 In `server-core/server-reload-handlers.ts:117-131`, replace stop, build and start with a non-awaited `updateConfig` call. Log rejections through `logCron`. Keep `nextState.cronState` as it is.
- [ ] S013 In `config-reload.ts`, add `{ prefix: "cron.store", kind: "none" }` before the `cron` rule. Log the restart warning once per reload plan that includes `cron.store`. The warning names no path.
- [ ] S014 In `server.impl.ts`, remove the `stopCron`/`startCron` reload parameters (`:1860-1862`) if nothing else uses them; otherwise leave them in place.
- [ ] S015 [P] T-6: a gateway-lane test that changes `cron.webhook` and retention and checks their next use (fake fetch, fake reaper clock).
- [ ] S016 Update `server.reload.e2e.test.ts:279-281` to one instance with `updateConfig` called once. Run it locally with `vitest.e2e.config.ts`.

## Phase 4: Gates and PR

- [ ] S017 T-0: run the FR-01 tests unchanged:
  - `src/platform/cron/service.prevents-duplicate-timers.test.ts`
  - `src/gateway/config-reload.test.ts`
  - `src/gateway/server.reload-cron-context.test.ts` (the test at `:123`)
  - `src/gateway/server.cron.e2e.test.ts`, locally with `vitest.e2e.config.ts`
- [ ] S018 Run `pnpm tsgo`, then oxlint and `oxfmt --check` on the touched files.
- [ ] S019 Run `pnpm build`, then `pnpm release:check`. Quote the last line.
- [ ] S020 Open a draft PR to `DEV`. The body includes the S005 failure output, the two test assertions changed on purpose, and the "Not covered" list. Run `gh workflow run ci.yml --ref <branch>` and wait for both full Linux Node shards. The `secrets` job always fails on a manual run.
- [ ] S021 Mark the PR ready once it is green. A human merges it, because the slice is tagged `data`.

## Dependencies

- S005 needs S001 to S004.
- Phase 2 and Phase 3 start after S005.
- S009 needs S006 and S007.
- S012 needs S008 and S011.
- Phase 4 needs everything before it.
