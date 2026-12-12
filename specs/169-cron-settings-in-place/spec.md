# Feature specification: Schedules (cron) apply settings changes in place

**Feature branch** `NikolasP98/cordis-timers-cron-heartbeat` · **Created** 2026-12-10 · **Revised** 2026-12-12 · **Status** Draft · **Follows** minion-ai #411 (merged)

All gateway citations are pinned to minion-ai `DEV` [`0b263bff9e34`](https://github.com/NikolasP98/minion-ai/tree/0b263bff9e34bdada581b365d16d7752f56a7024), the merge of #411. Paths are relative to that repository's root and use `file:line` or `file:first-last`. `service/store.ts` means `src/platform/cron/service/store.ts`; `store.ts` alone means `src/platform/cron/store.ts`. The line-level code changes are listed once, in the [contract](contracts/cron-update-config.md).

## What a person sees

Two faults go away. Both happen today when someone changes a schedule setting (anything under `cron.*`, such as turning schedules off or changing the webhook) while the gateway is running:

1. **A reminder can be sent twice.** If the change lands while a one-time reminder is being sent, the reminder goes out again a moment later.
2. **"Schedules off" does not stop them.** After `cron.enabled` is set to `false`, scheduled jobs can keep running until the gateway restarts.

After this change, a settings change that the gateway applies without restarting (a hot reload) never sends a reminder twice, and switching schedules off stops new scheduled runs straight away. The gateway keeps one scheduler for its whole life, and a hot reload changes that scheduler's settings instead of starting a second one.

Stopping the gateway now always stops its scheduler, even when the scheduler failed to start. So when the gateway restarts inside the same process, the old scheduler no longer keeps running jobs (fault 2). Fault 1 can still happen on a restart; see [Direction](#direction-after-slice-1).

Two behaviours change:
- **A change to `cron.store`, the path of the schedule file, takes effect at the next gateway restart, not straight away.** Until that restart, schedules keep running from the current file and `cron.status` keeps reporting the current path. The gateway logs a warning that the new path applies at the next restart. No file is copied or moved.
- **A settings change no longer re-reads the schedule file.** Today a `cron.*` change builds a new scheduler, which reads the file again. After this change, an edit made to the file by hand is picked up by the next scheduled check (at least once a minute while schedules are on and a job is scheduled), not by the settings change. A request such as `cron.add` that arrives before that check works from the copy in memory and writes it back, so the hand edit is lost. Editing the file by hand while the gateway runs is not a supported path today either.

Everything else a person uses stays the same: Hub's schedule screens, the agents' cron tool, every `cron.*` method and the schedule file format.

## Terms

The **gateway** is the Node process that serves RPC and sockets. **Hub** is its management app. A **job** is one entry in the schedule file; a **one-shot** job has `schedule.kind: "at"` and runs once. The **schedule file** (the code calls it the store) is `~/.minion/cron/jobs.json` by default or the path in `cron.store` (`store.ts:8-19`, `src/gateway/server-core/server-cron.ts:72`). The **running marker** is `job.state.runningAtMs`, written to the file when a tick claims a job (`src/platform/cron/service/timer.ts:228-233`). A **tick** is one call of `onTimer` (`timer.ts:189-367`). The **scheduler** is one `CronService` instance (`src/platform/cron/service.ts:7-52`). **Boot recovery** is what `start()` does once a process starts: it clears markers left by a previous process and runs jobs that were missed (`src/platform/cron/service/ops.ts:32-64`). A **hot reload** is a settings change applied by `applyHotReload` (`src/gateway/server-core/server-reload-handlers.ts:95`) without restarting the gateway. An **in-process restart** is a gateway restart that shuts the server down and boots a new one inside the same Node process (`src/cli/gateway-cli/run-loop.ts:184-190`).

## Decisions already made

- **11 December, owner ("yes to all your picks").** The two remaining schedule faults are fixed in place: no Cordis and no switch. Schedules stay outside Cordis until cron moves into a plugin. The next Cordis work is Agent Builder (message checking and its own schedules), which is not part of this spec.
- **11 December, owner.** `cron.store` applies at the next restart (Q-1). A manual `cron.run` while schedules are off still runs (Q-2). The test changes listed in FR-02 are part of the fix (Q-3).
- **11 December.** minion-ai #411 is merged into `DEV` (`0b263bff9e34`). Cron RPCs and the agent tool now reach the current scheduler after a reload (`src/gateway/server.impl.ts:1531-1537`).
- **11 December, review call.** Fault 2 after an in-process restart is in scope on purpose: shutdown always calls `stop()`, and a stopped scheduler claims nothing, re-arms nothing and runs no more recovery (FR-05). Fault 1 after a restart stays out of scope.
- Heartbeat already applies its settings in place (see [AS-IS](#heartbeat-the-pattern-to-copy)). Nothing changes for heartbeat.

## AS-IS

### Cron reload today

- **Boot.** The gateway builds one scheduler from the boot config (`server.impl.ts:1199-1204`) and starts it after admission is ready (`server.impl.ts:1211-1244`, `server.impl.ts:1436-1439`).
- **Reload.** `cron` is a hot prefix with the action `restart-cron` (`src/gateway/config-reload.ts:62`). The file watcher and the inline `config.patch`/`config.apply` paths both reach `applyHotReload`. Its cron branch stops the current scheduler, builds a new one from the next config, and starts it without waiting (`server-reload-handlers.ts:117-131`). `setState` points the gateway at the new one (`server.impl.ts:1844-1851`). A cron reload is therefore a swap between two schedulers.
- **Settings are copied at build time.** `buildGatewayCronService` copies the file path (`server-cron.ts:72`), `cronEnabled` (`server-cron.ts:73`), `cronConfig`, which holds session retention (`server-cron.ts:131`), and the webhook URL and token (`server-cron.ts:226-227`). The scheduler reads `cronEnabled` at `ops.ts:34`, `ops.ts:74`, `ops.ts:77`, `ops.ts:128`, `timer.ts:153` and `service/store.ts:476`, and retention at `timer.ts:353`. Its `currentConfig` dependency is wired to `loadConfig` (`src/platform/cron/service/state.ts:38`, `server-cron.ts:133`) and used only to validate a job's agent binding (`ops.ts:112`, `ops.ts:151`, `timer.ts:461`).
- **`stop()` only clears the timer** (`service.ts:17-19`, `ops.ts:66-68`). The scheduler has no stopped flag.
- **Shutdown stops the scheduler on one path only.** The boot initializer's `finalize` calls it (`server.impl.ts:1241`). `registerInitializer` registers that `finalize` only after `initialize` resolves (`src/gateway/server-core/server-owned-resources.ts:463-521`). If boot `start()` throws, for example on a schedule file that does not parse (`store.ts:22-48`), shutdown never calls `stop()`. The close handler's own cron stop (`src/gateway/server-core/server-close.ts:92-99`) is unused, because `server.impl.ts:1910-1935` passes it no `cron`.
- **Boot recovery checks the flag once.** `start()` reads `cronEnabled` at entry (`ops.ts:34`). Its catch-up then runs every missed job one after another (`timer.ts:440-442`), with no flag check and no timeout.

### Fault 1: a reminder sent twice

`start()` treats every running marker it finds as left over from a crash, clears it, and skips that job in its catch-up (`ops.ts:40-51`). During a swap, the marked job is still running in the old scheduler. A one-shot job stays due until it succeeds (`src/platform/cron/service/jobs.ts:122-139`), so the new scheduler's first tick claims it and sends it again. A recurring job is moved on to its next time instead.

### Fault 2: "off" not stopping the timer

The old scheduler keeps its copy of `cronEnabled: true` and re-arms itself in three places:
- when a tick finishes (`timer.ts:363-365`);
- while a tick is running, through a `setTimeout` that never calls `armTimer` (`timer.ts:201-208`);
- after any mutation it still serves (`ops.ts:119`, `ops.ts:190`, `ops.ts:211`, `ops.ts:235`).

Since #411, requests no longer reach the old scheduler. Its own timer still runs, so after `cron.enabled: false` it can keep claiming and running jobs. The tick's result step re-reads the file (`timer.ts:299`), so when both schedulers use the same file, the old one also sees jobs that were added through the new one.

### How a tick claims and records jobs

A tick takes the file's lock, re-reads the file (`timer.ts:214`), finds due jobs, writes a running marker on each (`timer.ts:228-232`) and saves the file (`timer.ts:233`). It then runs the claimed jobs one after another outside the lock (`timer.ts:243-295`). Every claimed job adds one entry to `results`, whether it succeeds, fails or times out (`timer.ts:259-294`). The result step takes the lock again and records each result, which clears the markers (`timer.ts:297-330`). It runs only when `results` is not empty (`timer.ts:297`). A job that carries a marker is never claimed again (`timer.ts:393`), until the stuck-marker sweep clears markers older than 2 hours (`jobs.ts:28`, `jobs.ts:205-213`).

### Heartbeat: the pattern to copy

The gateway starts one heartbeat runner (`src/infra/heartbeat-runner.ts:1358`). A heartbeat settings change calls `updateConfig` on that runner (`config-reload.ts:56-61`, `server-reload-handlers.ts:111-113`). `updateConfig` is synchronous, returns early once the runner is stopped (`heartbeat-runner.ts:1419-1422`) and keeps each agent's last run time. `stop()` sets `stopped` and clears the timer (`heartbeat-runner.ts:1583-1593`). There is never a second runner.

### Tests that pin today's reload

- `src/gateway/server.reload.e2e.test.ts:219` ("applies hot reload actions and emits restart signal") asserts two scheduler instances, one `stop` and one `start` (`server.reload.e2e.test.ts:279-281`). Its mock scheduler has only `start` and `stop` (`server.reload.e2e.test.ts:18-24`).
- `src/gateway/server.reload-cron-context.test.ts:84` ("reach the new cron service and store path") asserts that a `cron.store` change switches the path live, for `cron.status`, `cron.add` (`:103-106`) and `cron.runs` (`:108-116`).
- `src/gateway/server.reload-cron-context.test.ts:123` ("never let the stopped service write its stale copy") loads reminder A into the boot scheduler (`:137`), reloads, rewrites the file without A from outside (`:144-145`), adds B, and expects only B (`:151`). It passes only because the reload builds a fresh scheduler with no copy in memory.
- `src/gateway/config-reload.test.ts:265-269` asserts `restartCron` for `cron.jobs`.
- `src/platform/cron/service.prevents-duplicate-timers.test.ts:17` asserts one run when two schedulers share a file.

### What the gateway test harness does

- `MINION_SKIP_CRON=1` is set once, when the mocks module loads (`src/gateway/test-helpers.mocks.ts:621-624`). The per-test reset sets `OPENCLAW_SKIP_CRON` instead (`src/gateway/test-helpers.server.ts:115`), which the gateway does not read, and sets `testState.cronEnabled = false` (`test-helpers.server.ts:153`).
- Harness gateways do call `start()`. The harness sets `OPENCLAW_TEST_MINIMAL_GATEWAY` (`test-helpers.server.ts:116`), but the gateway reads `MINION_TEST_MINIMAL_GATEWAY` (`server.impl.ts:307-308`), so the minimal-gateway branch at `server.impl.ts:1436` is not taken.
- The harness adds `testState.cronStorePath` only inside its mocked `loadConfig` (`test-helpers.mocks.ts:515-520`). A reload config built any other way, such as by `config.patch` (`test-helpers.mocks.ts:316-377`, `src/gateway/server-methods/config.ts:420-452`) or by hand, has no `cron.store`, so on `DEV` the reload's new scheduler uses the default file (`store.ts:8-19`).
- The way to make a tick claim a job in a gateway test is a `cron.add` sent after boot (`src/gateway/server.cron.e2e.test.ts:468-481`). A job placed in the file before boot runs inside boot recovery instead, under the file's lock (`src/platform/cron/service/locked.ts:10-21`), and never gets a marker on disk. A main-session `systemEvent` job never blocks (`timer.ts:466-528`); an isolated `agentTurn` job runs through the harness's `cronIsolatedRun` mock (`test-helpers.mocks.ts:170`, `:273-276`), which a test can make block. The harness only calls `mockClear()` on it between tests (`test-helpers.server.ts:163`).

## Design: one scheduler for the gateway's life

The gateway builds one `CronService` at boot and keeps it until shutdown. A hot reload of `cron.*` no longer stops it or builds a new one. The reload calls `cron.updateConfig({ cronEnabled })` on the same instance, the way heartbeat does:

- The flag is set at once, before `updateConfig` returns.
- Off clears the timer at once. It takes no lock.
- On takes no lock either. If boot has called `start()` but recovery has not run, it calls `start()`, which takes the lock as today. If recovery has run, it calls `armTimer`, which arms at delay 0 for a past-due job (`timer.ts:170-171`).

Every tick checks the flag inside its claim lock, after the file read and right before it marks any job, with no `await` in between. Boot recovery's catch-up stops when schedules go off or the scheduler stops. Retention and the webhook are read from the last cron settings the reload applied, so `updateConfig` carries only the flag. Shutdown always calls `stop()`.

Fault 1 needs a second `start()` that clears a marker a live run still owns. Fault 2 needs a scheduler whose flag never changes and that keeps re-arming. A hot reload creates neither: it never builds a second scheduler, and it changes the one flag that the claim, `armTimer` and the recovery loop read. An in-process restart still builds a second scheduler, but the old one is always stopped, and `stopped` is read in the same places.

## TO-BE

- Exactly one cron scheduler exists in a gateway process, from boot to shutdown, across any number of hot-reloaded `cron.*` changes.
- **R-1. No job is ever left with a running marker and no result.** A tick marks jobs only inside its claim lock while schedules are on and the scheduler is not stopped. Every job it marks gets a result recorded in the same tick.
- Switching schedules off stops new claims at once. A batch that a tick already claimed runs to its end and records its results, as a job already started does today. Boot recovery's catch-up finishes the job it is running and runs no more. Nothing new is claimed until schedules are switched on again.
- Switching schedules on arms the timer. Boot recovery runs exactly once per process, after admission, and never clears a marker that this process's own run still holds.
- Shutdown always stops the scheduler. A stopped scheduler claims nothing, re-arms nothing and runs no more recovery, so an in-process restart leaves no old scheduler ticking.
- Retention and webhook settings take effect at their next use, without a restart.
- A `cron.store` change takes effect at the next restart, with a warning.
- Every caller keeps today's path: the `cron.*` methods, the agent tool, boot, and the schedule file format. Shutdown gains one always-registered stop.

## Requirements (slice 1)

**FR-01 · Callers unchanged.** The `cron.*` RPC names, parameters, responses and authorization do not change (`src/gateway/server-methods/cron.ts`). The agent tool keeps calling them over RPC (`src/agents/tools/automation/cron-tool.ts:442`). Boot keeps starting the scheduler through an initializer after admission is ready (`server.impl.ts:1436-1439`). The schedule file format does not change. These existing tests stay green with no edits: `service.prevents-duplicate-timers.test.ts:17`, `config-reload.test.ts:265-269`, every other `src/platform/cron/*.test.ts` (including `service.issue-13992-regression.test.ts` and `service.issue-17852-daily-skip.test.ts`, which build `CronServiceState` objects by hand, so the new state fields are optional), and `src/gateway/server.cron.e2e.test.ts:98`, `:405` and `:502`. The e2e tests run locally with `vitest.e2e.config.ts`; CI does not run that config.

**FR-02 · One scheduler, and the intended test changes.** The reload's cron branch stops calling `stop`, `buildGatewayCronService` and `start`. It records the next cron settings (FR-06) and calls `updateConfig({ cronEnabled })` on the same scheduler, computing `cronEnabled` with the boot expression (`server-cron.ts:73`), exported once and used in both places. It does not await the promise and logs a rejection through `logCron`. `nextState.cronState` stays the same object. The gateway builds a `CronService` only at boot. The swap's plumbing is deleted; the contract lists it.

Three existing tests change on purpose, and the slice names them in its PR:
1. `server.reload.e2e.test.ts:279-281` expects one instance, `start` called once (by boot), `stop` not called by the reload, and `updateConfig` called once. Its mock (`:18-24`) gains `updateConfig = vi.fn(async () => {})`.
2. `server.reload-cron-context.test.ts:84` expects the old path after a `cron.store` change, plus the FR-07 warning. Its `cron.add` lines (`:103-106`) expect the job in the old file and the new file empty. Its `cron.runs` lines (`:108-116`) write the probe run log beside the old file. Its helper (`:56-62`) stays: `cron.store` still plans `restartCron`.
3. `server.reload-cron-context.test.ts:123` is deleted. The hazard it guarded, a second scheduler writing its stale copy, cannot happen once a reload builds no scheduler; T-1 asserts that. The test also hid a behaviour change, stated under [What a person sees](#what-a-person-sees): it rewrote the file from outside (`:144-145`) and relied on the reload to re-read it. After this change `ensureLoaded` keeps using the copy in memory (`service/store.ts:234`), and a cron reload no longer refreshes it.

**FR-03 · `updateConfig` contract.** See [contracts/cron-update-config.md](contracts/cron-update-config.md). In short:
- `updateConfig({ cronEnabled })` returns `Promise<void>`. The flag and the off path take effect before it returns.
- It does nothing after `stop()`, and nothing when the flag does not change.
- It never changes the file path or any other setting.

`MINION_SKIP_CRON=1` keeps schedules off whatever the config says (`server-cron.ts:73`).

**FR-04 · Off.** When `cronEnabled` becomes `false`:
- The timer is cleared, and the "scheduler disabled" warning is reset, so the next manual action while off logs it again (`service/store.ts:479-482`).
- A tick claims nothing and writes nothing. The check sits after the file read and before the mark, so it covers a tick waiting in the lock behind a manual `cron.run` (`ops.ts:219-237`) and "off" landing during the file read itself.
- Boot recovery's catch-up runs no further missed job. This is safe for R-1: `executeJob` keeps its marker in memory (`timer.ts:597`) and `start()` persists only after the loop, so no marker is left on disk. A one-shot left unrun stays due and runs on the first tick after schedules come back on. A recurring one is moved on to its next time by `start()`'s `recomputeNextRuns` (`jobs.ts:263-278`), as a job skipped by recovery is today.
- `armTimer` already returns while schedules are off (`timer.ts:153-156`), which covers the re-arm after a tick ends (`timer.ts:363-365`) and after each mutation. Clearing the timer also clears the running-tick re-arm (`timer.ts:201-208`), which lives in the same `state.timer`.
- A batch already claimed runs to its end, and the result step records every result. This is what keeps R-1: the run loop adds one result per claimed job (`timer.ts:259-294`), so `results` is empty only when nothing was claimed.
- A manual `cron.run` keeps today's behaviour while schedules are off: it logs the "scheduler disabled" warning and runs the job (`ops.ts:219-236`, `service/store.ts:475-486`).

No new code clears running markers. With the flag checked at the mark, no tick marks a job it will not run. T-3 proves it.

**FR-05 · On, boot recovery exactly once, and stop.** The scheduler records whether `start()` was called, whether boot recovery has run, and whether it was stopped.
- `start()` runs boot recovery at most once per instance and never after `stop()`. When schedules are off it logs "disabled" and returns, as today (`ops.ts:34-37`), and recovery stays pending. A recovery whose catch-up stopped early still counts as done.
- When `cronEnabled` becomes `true` and `start()` has not been called, `updateConfig` only records the flag. Boot calls `start()` after admission is ready (`server.impl.ts:1235-1236`), and `start()` then sees the flag. Recovery therefore never runs before admission.
- When `start()` has been called but recovery has not run (the gateway booted with schedules off), `updateConfig` calls `start()` and returns its promise. Clearing markers is safe at that point. A manual `cron.run` keeps its marker in memory and writes the file only after the job ends (`ops.ts:232-234`). A tick has normally not run in this process, so any marker on disk came from an earlier process. The one exception is a boot `start()` that threw, followed by a `cron.add` that armed a timer while schedules were on (`ops.ts:119`); then "off" and "on" can clear the marker of a tick still running. That is harmless: `state.running` is still set by the running tick, so no second tick starts (`timer.ts:190-211`), and the running tick's result step re-reads the file and records the result (`timer.ts:299`).
- When recovery has run, `updateConfig` calls `armTimer` and clears no marker. A job added with `cron.add` while schedules were off already has its next run time (`ops.ts:116`), so it is armed for; a past-due job is armed at delay 0.
- `stop()` sets the stopped state, then clears the timer. A stopped scheduler's `armTimer`, claim and catch-up do nothing. When the catch-up stopped because of `stop()`, `start()` skips `recomputeNextRuns` but still persists, so unrun recurring missed jobs stay missed for the next generation of an in-process restart, as they would on `DEV`.
- **Shutdown always stops the scheduler.** Right after boot builds the scheduler, the gateway registers `cron.stop()` as a `stopping-admission` task, the pattern used for the channel health monitor (`server.impl.ts:1429-1433`). This runs whether or not boot `start()` resolved. The boot initializer becomes "wait for admission, then `cron.start()`". `start()` keeps its stopped check, because a shutdown can stop the scheduler before the initializer's `start()` runs, and recovery must not then clear markers and run missed jobs.

**FR-06 · Settings read at use, from the last applied settings.** The gateway keeps the cron settings that the last reload applied, starting from the boot settings. Every `cron.*` change plans `restartCron` (`config-reload.ts:62`), so they follow every change to retention and the webhook. The session reaper reads retention from them (`timer.ts:353`), and the finished-event handler reads `cron.webhook` and `cron.webhookToken` from them when the event fires (`server-cron.ts:226-227`). A config with no `cron` section yields the reaper's defaults, not the boot value. The scheduler falls back to its boot copy only when the gateway does not wire the getter, as in the service unit tests. Neither reads `loadConfig()` at use: it returns `{}` when the config file is invalid or unreadable (`src/config/io.ts:739-743`), which would drop the webhook token while a person is mid-edit.

The default agent and the session-store path stay as they are. `agents` and `session` changes never trigger a cron reload (`config-reload.ts:77`, `:84`), so the swap only refreshed them as a side effect.

**FR-07 · `cron.store` applies at the next restart.**
- No reload rule changes. `cron.store` keeps the `restart-cron` action through the `cron` prefix (`config-reload.ts:62`).
- In the reload's cron branch, the gateway compares `resolveCronStorePath(nextConfig.cron?.store)` (`store.ts:11-20`) with the boot path. When they differ, it logs one warning through `logReload.warn` (`server-reload-handlers.ts:87`). The warning says the schedule file path changes at the next restart. It names neither path. Because the check runs on every cron reload, it also fires when the whole `cron` section is added or removed (`config-reload.ts:182-218`). It repeats on each later cron reload until the restart.
- `cron.status`, `cron.add` and `cron.runs` keep using the active path (`ops.ts:75`, `server.impl.ts:1535-1537`).
- A change that touches `cron.store` and other `cron.*` keys applies the other keys straight away.

## Success criteria

- **SC-1.** When a hot-reloaded settings change lands while a one-shot reminder is being sent, the reminder reaches the fake runner exactly once, and the reload builds 0 more `CronService` instances.
- **SC-2.** After schedules are switched off, no tick claims a job and boot recovery runs no further missed job. This holds for a tick already waiting for the file's lock, for a job added before the running batch ends, and for recovery in progress.
- **SC-3.** After every test in the DELTA table, no job in the schedule file has a running marker without a recorded result.
- **SC-4.** When schedules are switched on after a boot with them off, each leftover marker is cleared once and each missed job runs once. Boot recovery runs once per process.
- **SC-5.** A webhook or retention change takes effect on the next finished event or reaper sweep, with no restart.
- **SC-6.** After a `cron.store` change, `cron.status`, `cron.add` and `cron.runs` keep the old path until the next restart.
- **SC-7.** Gateway shutdown calls `stop()` once, also when boot `start()` failed.

## DELTA and verification

All tests use made-up orgs and agents, a fake runner that counts calls, and fixture state directories. The fixture directories come from `createCronStoreHarness` (`src/platform/cron/service.test-harness.ts:27`) or the gateway test hooks. No test uses a production host, Protopi or the hub database, and no test writes outside its fixture directories. Gateway-level tests go in the gateway lane (`src/gateway/*.test.ts`, never `*.e2e.test.ts`), so CI runs them.

Test rules:
- **Schedules on.** Gateway-lane tests set `process.env.MINION_SKIP_CRON = "0"` and `testState.cronEnabled = true` in their own `beforeEach`, which runs after the harness's per-test reset, and restore the env value in `afterEach`, as `server.reload-cron-context.test.ts:68-81` does.
- **Reloads.** Gateway-lane tests send every reload through the captured `onHotReload` callback, as `server.reload-cron-context.test.ts:14-29` and `:56-62` do, never through `config.patch`. The `nextConfig` always carries `cron.store` equal to `testState.cronStorePath`. Without it, on `DEV` the reload's new scheduler would use the default file: T-2 would pass on `DEV` and the run would write outside the fixture directories.
- **Blocking runner.** A blocking job is an isolated `agentTurn` job (`sessionTarget: "isolated"`). Its runner is the harness's `cronIsolatedRun` mock: the test sets `mockImplementation` to a function that blocks on a per-job deferred promise and records the job id. `afterEach` restores the default implementation, because the harness only calls `mockClear()`.
- **Claims.** A tick claims a job through a `cron.add` sent after boot: a past `at` for an immediate claim, a future `at` where the test needs a tick at a set moment.
- **Reaching the scheduler.** The test file `vi.mock`s `../platform/cron/service.js` with a subclass of the real `CronService` that counts constructions and captures each instance. Reads of `state.timer` and `state.running` go through a cast on the captured instance's private `state`, never the global count of timers: a running job also holds a timeout timer (`timer.ts:268`). Prototype spies (T-10) are restored in `afterEach`.
- **Timing.** Gateway-lane tests use real timers and poll for each awaited state with a bounded wait (`vi.waitFor`). An assertion that something does not happen waits a fixed window of 500 ms after the triggering step; on `DEV` the unwanted call arrives inside that window, because the scheduler that makes it arms at delay 0.
- **Service-level tests (T-4, T-4b, T-4c, T-9)** use `createCronStoreHarness` and may use fake timers. A fake clock advance stays under 10 minutes while a claimed job runs, or the job's own timeout turns it into an error result (`timer.ts:34`, `timer.ts:268`).

Write the tests marked "Yes" first, against `DEV` as it is. Each must fail on `0b263bff9e34` for the stated reason and pass after the change.

| Test | Covers | What it proves | Fails on `DEV` today |
| --- | --- | --- | --- |
| **T-0** callers unchanged | FR-01 | The FR-01 tests pass with no edits | No (guard) |
| **T-1** one-shot during a settings change | FR-02, SC-1 | Boot with schedules on. `cron.add` an isolated one-shot X with a past `at`; its runner blocks. Poll until the runner has been called once for X. Send a `cron.sessionRetention` hot reload whose `cron.store` is the fixture file, and wait 500 ms. Assert the runner was still called once for X and 0 new `CronService` instances were built. Release, poll until X's result is recorded, and assert no job in the file has a running marker | Yes, on both counts. The reload builds a second scheduler over the same fixture file. Its `start()` clears X's marker and skips X in its catch-up; X's past `at` keeps it due (`jobs.ts:122-139`, `:263-278`), so the new scheduler's first tick calls the runner for X a second time |
| **T-2** off during a run | FR-04, SC-2 | Boot with schedules on. `cron.add` an isolated one-shot X with a past `at`; its runner blocks. Poll until it is called. Send a `cron.enabled: false` hot reload with the fixture `cron.store`. `cron.add` an isolated one-shot Y with a past `at`, **before** releasing X. Release X and poll until X's result is recorded. Wait 500 ms. Assert Y's runner was never called and the scheduler's `state.timer` is `null` | Yes: Y goes into the shared fixture file through the new scheduler. The old scheduler's result step re-reads that file and sees Y (`timer.ts:299`), its `finally` re-arms at delay 0 (`timer.ts:363-365`), and its next tick runs Y |
| **T-3** R-1: a tick waiting for the lock when schedules go off | FR-04, SC-2, SC-3 | Boot with schedules on. Add an isolated job X with a far-future `at`. `cron.add` an isolated one-shot Y whose `at` is about 1 s ahead. Start a forced `cron.run` of X, whose runner blocks, so X holds the file's lock. Poll until X's runner has been called and assert Y's has not. Poll until the scheduler's `state.running` is `true`, so Y's tick waits for the lock; fail if it never is. Send a `cron.enabled: false` hot reload with the fixture `cron.store`. Release X and wait 500 ms. Assert Y's runner was never called, and no job in the file has a running marker | Yes: the old scheduler's waiting tick claims Y with its own `cronEnabled: true` and runs it after the change |
| **T-4** on before boot's start, and off/on during a run | FR-04, FR-05, SC-4 | Service level. Build with schedules off over a fixture file holding one leftover marker (job L) and one missed job (M). Call `updateConfig({ cronEnabled: true })` **before** `start()`: nothing is read and no timer is armed. Call `start()`: L's marker is cleared once and M runs once. Then start a run of a due job R that blocks; switch off and back on while it runs. R's marker is not cleared, R runs once, and recovery does not run again | — (`updateConfig` does not exist) |
| **T-4b** on after a disabled boot | FR-05, SC-4 | Service level. Same fixture, schedules off. Call `start()`, then `updateConfig({ cronEnabled: true })`: L's marker is cleared once and M runs once | — |
| **T-4c** recovery stops on off or stop | FR-04, FR-05, SC-2 | Service level. Fixture with two missed jobs, M1 and M2; M1's runner blocks. Call `start()` with schedules on. While M1 runs, call `updateConfig({ cronEnabled: false })`. Release M1. Assert M2's runner was never called and no job in the file has a running marker. Repeat with `stop()` instead of "off" | — for "off"; the `stop()` case fails on `DEV`: M2 runs |
| **T-6** settings read at use | FR-06, SC-5 | Change `cron.webhook` and `cron.webhookToken`; the next finished event posts to the new URL with the new token (fake fetch). Change retention, and assert the `cronConfig` that the next tick passes to a mocked `sweepCronRunSessions` (`vi.mock` of `../platform/cron/session-reaper.js` wrapping the real module). Remove the whole `cron` section; the next call gets no `cronConfig`, not the boot value. The mock sidesteps the 5-minute throttle inside the real function (`src/platform/cron/session-reaper.ts:18`, `:63-67`) | — |
| **T-7** `cron.store` at restart | FR-07, SC-6 | Intended change 2. The plan for `cron.store` still has `restartCron`. One warning is logged, naming no path. `cron.status`, `cron.add` and `cron.runs` keep the old path | Yes: the path switches live |
| **T-9** after stop | FR-03, FR-05 | Service level. After `stop()`: `updateConfig` arms nothing and writes nothing; a tick that was running when `stop()` was called does not re-arm when it ends; `start()` does nothing | — |
| **T-10** shutdown stops a scheduler that failed to start | FR-05, SC-7 | Gateway lane. Make boot `start()` reject (`vi.spyOn(CronService.prototype, "start").mockRejectedValue(...)`). Spy on `CronService.prototype.stop`. Close the gateway. Assert `stop` was called once | Yes: no `finalize` is registered when `initialize` rejects, so `stop` is never called |

**Acceptance for slice 1:** T-0 to T-10 pass, the intended test changes in FR-02 pass, the gateway CI shards pass, independent review passes, and a human approves at merge (tags include `data`, because the slice changes when running markers are written to the schedule file). Run the change on the dev gateway before the normal release.

## Direction after slice 1

These exist on `DEV` today and stay as they are. Each gets its own spec or revision before it is built.

- **Fault 1 after an in-process restart.** Shutdown calls `stop()`, which does not wait for a run in progress; a config-driven restart waits at most 30 seconds for embedded runs (`src/infra/restart.ts:17`). The new gateway's boot recovery can then clear the marker of a run that is still going and send that one-shot again. The paths are `gateway.reload.mode: "restart"` (`config-reload.ts:499-504`), `MINION_SKIP_INLINE_HOT_RELOAD` (`server-methods/config.ts:311-317`), and a change that also touches a restart key (`config-reload.ts:88`, `:90`). Next step: decide whether shutdown waits for or fences a run in progress.
- **Crash mid-send.** Boot recovery clears the marker of a one-shot that never finished, and that job stays due (`ops.ts:40-51`). Next step: delivery receipts per occurrence, with crash recovery (spec 162 slice 3 follow-up).
- **The 2-hour stuck-marker sweep.** It clears any marker older than 2 hours (`jobs.ts:28`, `jobs.ts:205-213`) on every tick and on `cron.status` and `cron.list` (`ops.ts:26`). A scheduled agent job with `timeoutSeconds <= 0` runs with no timeout (`timer.ts:252-256`), so a run longer than 2 hours can be claimed and run a second time. Next step: tie the sweep to the run's own timeout.
- **An unreadable schedule file.** `loadCronStore` throws (`store.ts:22-48`). In the claim lock, the tick's `finally` re-arms at delay 0 when a past-due job is in memory (`timer.ts:363-365`). In the result step (`timer.ts:299`), the throw leaves the claimed markers in the file until a restart or the 2-hour sweep: the one path outside R-1. Next step: back off and report the error through `cron.status`.
- **A forced run with no timeout.** `cron.run` holds the file's lock with no timeout (`ops.ts:219-237`, `timer.ts:587-625`); ticks, mutations and a first recovery started by "on" wait behind it. Next step: apply the scheduled-run timeout.
- **A tick armed before boot's `start()`.** A `cron.add` that reaches the scheduler before boot calls `start()` arms the timer (`ops.ts:119`), and boot recovery can then clear that tick's live marker. Whether admission lets an RPC in that early was not checked. Gating `armTimer` on `startCalled` would close it, but changes arming for every `CronService` used before `start()`, including unit tests. Next step: that change, with a sweep of those tests.

## Alternatives considered

| Alternative | Assessment |
| --- | --- |
| **Cordis generation slot behind a switch** (the 10 December draft) | Fixes the same faults, but needs handover rules, a switch and a new failure state. Set aside by the owner on 11 December |
| **`updateConfig` under the lock for both directions, with a file re-read on "on"** | "Off" waits behind a manual forced run, and the re-read adds an error contract. The synchronous flag does the same job with less |
| **Keep `stopped` only as `updateConfig`'s early return, as heartbeat does** | Smaller, but the old scheduler of an in-process restart then keeps ticking, as on `DEV`. Not taken: fault 2 after a restart is in scope |
| **Keep the swap and patch it** | Keeps two schedulers alive during a reload and needs rules about who owns which marker. Rejected |
| **Restart the gateway on any `cron.*` change** | Drops every socket for a settings edit, and hits the restart gap above during a run. Rejected |
| **Make `cron.store` switch live on the one scheduler** | Needs a second lock and a handover between two files, which brings back the swap problem. Rejected (FR-07) |

## Risks

| Risk | Mitigation |
| --- | --- |
| A batch claimed just before "off" still runs after the change | Accepted and stated in TO-BE. Skipping claimed jobs instead strands markers. T-3 pins the case where the change lands before the claim |
| "Off" during boot recovery moves a missed recurring job on to its next time without running it | Accepted. "Off" means do not run; a one-shot stays due. T-4c pins that no marker is left |
| A job running when settings change finishes on the settings it started with, such as an old webhook token for that one event | Accepted. FR-06 reads the webhook when the finished event fires |
| An outside edit to the schedule file is lost by a request that arrives before the next tick | Stated under What a person sees. Hand edits while the gateway runs are not a supported path |
| Someone expects `cron.store` to switch live | The warning in FR-07, plus this spec. T-7 pins the behaviour |

**Rollback.** Revert the slice PR. The file format and marker meaning do not change, so no data migration is needed in either direction. After a revert, the two faults return.

## Out of scope

Heartbeat changes. The `agents.list` heartbeat reload gap (`config-reload.ts:77`), which stays a separate small spec. The default agent and session-store path used by the session reaper. Everything under [Direction](#direction-after-slice-1). A file format change or migration. Cordis. Agent Builder's scheduler. Production data and production rollout.

## Owner questions (settled 11 December)

| ID | Question | Answer |
| --- | --- | --- |
| **Q-1** | Should a `cron.store` change take effect at the next restart, or restart the gateway itself? | **Next restart, with a warning** |
| **Q-2** | While schedules are off, should a manual "run now" (`cron.run`) still run the job? | **Yes, as today, with the warning** |
| **Q-3** | Are the intended test changes acceptable within this slice? | **Yes, they are part of the fix.** FR-02 lists all three |

## Assumptions

- `cron.*` settings change rarely in production. This is unmeasured; this spec does not read production.
- Hub and the agent tool do not depend on the schedule file path changing live. Hub was not read for this spec.
- The gateway-lane vitest config picks up a new `src/gateway/*.test.ts` file. The config file was not read.

## Cited gateway files

`src/gateway/config-reload.ts`, `src/gateway/config-reload.test.ts`, `src/gateway/server.impl.ts`, `src/gateway/server.reload.e2e.test.ts`, `src/gateway/server.reload-cron-context.test.ts`, `src/gateway/server.cron.e2e.test.ts`, `src/gateway/test-helpers.mocks.ts`, `src/gateway/test-helpers.server.ts`, `src/gateway/server-core/server-reload-handlers.ts`, `src/gateway/server-core/server-cron.ts`, `src/gateway/server-core/server-close.ts`, `src/gateway/server-core/server-owned-resources.ts`, `src/gateway/server-methods/config.ts`, `src/gateway/server-methods/cron.ts`, `src/config/io.ts`, `src/platform/cron/service.ts`, `src/platform/cron/store.ts`, `src/platform/cron/session-reaper.ts`, `src/platform/cron/service/ops.ts`, `src/platform/cron/service/timer.ts`, `src/platform/cron/service/jobs.ts`, `src/platform/cron/service/locked.ts`, `src/platform/cron/service/store.ts`, `src/platform/cron/service/state.ts`, `src/platform/cron/service.prevents-duplicate-timers.test.ts`, `src/platform/cron/service.test-harness.ts`, `src/agents/tools/automation/cron-tool.ts`, `src/infra/heartbeat-runner.ts`, `src/infra/restart.ts`, `src/cli/gateway-cli/run-loop.ts`.
