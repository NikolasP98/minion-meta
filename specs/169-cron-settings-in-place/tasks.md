# Tasks: Schedules (cron) apply settings changes in place — slice 1

**Input:** [spec.md](spec.md), [plan.md](plan.md), [contracts/cron-update-config.md](contracts/cron-update-config.md)
**Repository:** minion-ai, branch from `DEV`, one PR to `DEV`. Paths are relative to that repository.
**Format:** `[ID] [P?] description`. `[P]` means the task can run in parallel with the other `[P]` tasks in its phase.

Tests come first. Commit T-1, T-2, T-3, T-7, T-10 and the `stop()` case of T-4c failing on `DEV` before writing any fix. Record each failure output in the PR body.

Every gateway-lane test follows the spec's test rules (DELTA). In short:
- Set `process.env.MINION_SKIP_CRON = "0"` and `testState.cronEnabled = true` in the test's own `beforeEach`, and restore the env value in `afterEach` (`server.reload-cron-context.test.ts:68-81`).
- Send every reload through the captured `onHotReload` (`server.reload-cron-context.test.ts:14-29`, `:56-62`) with a `nextConfig` whose `cron.store` equals `testState.cronStorePath`. Never use `config.patch`.
- Blocking jobs are isolated `agentTurn` jobs run by the harness's `cronIsolatedRun` mock (`test-helpers.mocks.ts:170`). Set its implementation per test and restore the default in `afterEach`.
- `vi.mock` `../platform/cron/service.js` with a `CronService` subclass that counts constructions and captures instances. Read `state.timer` and `state.running` through a cast on the captured instance. Restore prototype spies in `afterEach`.
- Use real timers, `vi.waitFor` for awaited states, and a 500 ms window for "never happens" assertions.

## Phase 1: Tests that reproduce the faults (must fail on `DEV`)

- [ ] S001 [P] T-1 in `src/gateway/server.reload-cron-schedules.test.ts` (gateway lane), as in the spec table. On `DEV` the reload's second scheduler, over the same fixture file, clears X's marker and calls the runner for X again, and the construction count is 1.
- [ ] S002 [P] T-2 in the same file. Add Y **before** releasing X. On `DEV` the old scheduler's result step re-reads the fixture file, re-arms at delay 0 and runs Y.
- [ ] S003 [P] T-3 in the same file. Y's `at` is about 1 s ahead. Before the reload, assert X's runner was called and Y's was not, then poll until `state.running` is `true`. On `DEV` the old scheduler's waiting tick claims and runs Y.
- [ ] S004 [P] T-7 (intended change 2): edit `src/gateway/server.reload-cron-context.test.ts:84`. Assert `restartCron` is still planned, one `logReload.warn` naming no path, and the old path for `cron.status`, `cron.add` (`:103-106`: job in the old file, new file empty) and `cron.runs` (`:108-116`: probe run log beside the old file). On `DEV` the path switches live.
- [ ] S005 [P] T-10 in the new gateway file: boot `start()` rejects (`vi.spyOn(CronService.prototype, "start").mockRejectedValue(new Error("boot failed"))`); close the gateway; `CronService.prototype.stop` was called once. On `DEV` it is never called.
- [ ] S006 [P] The `stop()` case of T-4c, service level with `createCronStoreHarness`: two missed jobs, M1 blocking; `start()`; `stop()` while M1 runs; release; M2 never runs and no job in the file has `runningAtMs`. On `DEV` M2 runs.
- [ ] S007 Run the six tests on `DEV` and save their failure output: `pnpm exec vitest run --config vitest.gateway.config.ts <file>` for the gateway file, plain `pnpm exec vitest run <file>` for the service test.

## Phase 2: Scheduler changes (`src/platform/cron/`)

- [ ] S008 Apply the contract's "Scheduler changes": `state.ts`, `ops.ts` (`start`, `stop`, `updateConfig`), `service.ts`, `timer.ts` (`armTimer`, claim, catch-up, retention). Do not edit `service.issue-13992-regression.test.ts` or `service.issue-17852-daily-skip.test.ts`.
- [ ] S009 [P] Unit tests with `createCronStoreHarness`, as in the spec table: T-4, T-4b, the "off" case of T-4c, and T-9.

## Phase 3: Gateway wiring (`src/gateway/`)

- [ ] S010 Apply the contract's "Gateway changes" to `server-core/server-cron.ts`.
- [ ] S011 Apply them to `server-core/server-reload-handlers.ts`.
- [ ] S012 Apply them to `server.impl.ts`, including the `const` bindings and the deletion of the `setState` cron assignments (`:1847-1849`).
- [ ] S013 [P] T-6 in the new gateway file, as in the spec table: fake fetch for the webhook; for retention, assert the `cronConfig` passed to a mocked `sweepCronRunSessions` (`vi.mock` of `../platform/cron/session-reaper.js` wrapping the real module).
- [ ] S014 Intended change 3: delete the test at `server.reload-cron-context.test.ts:123`. The PR body names it and the behaviour change it hid (spec FR-02).
- [ ] S015 Intended change 1: in `server.reload.e2e.test.ts`, add `updateConfig = vi.fn(async () => {})` to the mock (`:18-24`). Change `:279-281` to one instance, `start` called once (by boot), `stop` not called by the reload, and `updateConfig` called once. Run it locally with `vitest.e2e.config.ts`.

## Phase 4: Gates and PR

- [ ] S016 T-0: run the FR-01 tests unchanged: every `src/platform/cron/*.test.ts`, `src/gateway/config-reload.test.ts`, and `src/gateway/server.cron.e2e.test.ts` locally with `vitest.e2e.config.ts`.
- [ ] S017 Run `pnpm tsgo`, then oxlint and `oxfmt --check` on the touched files.
- [ ] S018 Run `pnpm build`, then `pnpm release:check`. Quote the last line.
- [ ] S019 Open a draft PR to `DEV`. The body includes the S007 failure output, the intended test changes and the spec's Direction list. Run `gh workflow run ci.yml --ref <branch>` and wait for both full Linux Node shards. The `secrets` job always fails on a manual run.
- [ ] S020 Mark the PR ready once it is green. A human merges it, because the slice is tagged `data`.

## Dependencies

- S007 needs S001 to S006.
- Phase 2 and Phase 3 start after S007.
- S009 needs S008. S011 needs S008 and S010. S012 needs S011.
- Phase 4 needs everything before it.
