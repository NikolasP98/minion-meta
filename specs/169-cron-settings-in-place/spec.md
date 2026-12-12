# Feature specification: Schedules (cron) apply settings changes in place

**Feature branch** `NikolasP98/cordis-timers-cron-heartbeat` · **Created** 2026-12-10 · **Revised** 2026-12-11 (round 3: claim check at the mark, recovery stops on off, stop always registered, tests rebuilt on the proven gateway pattern, after review round 2) · **Status** Draft for independent review · **Follows** minion-ai #411 (merged)

All gateway citations are pinned to minion-ai `DEV` [`0b263bff9e34`](https://github.com/NikolasP98/minion-ai/tree/0b263bff9e34bdada581b365d16d7752f56a7024), the merge of #411. Paths are relative to that repository's root and use `file:line` or `file:first-last`. `service/store.ts` means `src/platform/cron/service/store.ts`; `store.ts` alone means `src/platform/cron/store.ts`.

## What a person sees

Two faults go away. Both happen today when someone changes a schedule setting (anything under `cron.*`, such as turning schedules off or changing the webhook) while the gateway is running:

1. **A reminder can be sent twice.** If the change lands while a one-time reminder is being sent, the reminder goes out again a moment later.
2. **"Schedules off" does not stop them.** After `cron.enabled` is set to `false`, scheduled jobs can keep running until the gateway restarts.

After this change, a settings change that the gateway applies without restarting (a hot reload) never sends a reminder twice, and switching schedules off stops new scheduled runs straight away. The gateway keeps one scheduler for its whole life, and a hot reload changes that scheduler's settings instead of starting a second one.

Stopping the gateway now always stops its scheduler, even when the scheduler failed to start. So when the gateway restarts inside the same process, the old scheduler no longer keeps running jobs (fault 2). Fault 1 can still happen on a restart; see [Not covered](#not-covered-these-exist-today-and-stay-as-they-are).

Two behaviours change:
- **A change to `cron.store`, the path of the schedule file, takes effect at the next gateway restart, not straight away.** Until that restart, schedules keep running from the current file and `cron.status` keeps reporting the current path. The gateway logs a warning that the new path applies at the next restart. No file is copied or moved.
- **A settings change no longer re-reads the schedule file.** Today a `cron.*` change builds a new scheduler, which reads the file again. After this change, an edit made to the file by hand is picked up by the next scheduled check (at least once a minute while schedules are on and a job is scheduled), not by the settings change. A request such as `cron.add` that arrives before that check works from the copy in memory and writes it back, so the hand edit is lost. Editing the file by hand while the gateway runs is not a supported path today either.

Everything else a person uses stays the same: Hub's schedule screens, the agents' cron tool, every `cron.*` method and the schedule file format.

## Terms

The **gateway** is the Node process that serves RPC and sockets. **Hub** is its management app. A **job** is one entry in the schedule file; a **one-shot** job has `schedule.kind: "at"` and runs once. The **schedule file** (the code calls it the store) is `~/.minion/cron/jobs.json` by default or the path in `cron.store` (`store.ts:8-19`, `src/gateway/server-core/server-cron.ts:72`). The **running marker** is `job.state.runningAtMs`, written to the file when a tick claims a job (`src/platform/cron/service/timer.ts:228-233`). A **tick** is one call of `onTimer` (`timer.ts:189-367`). The **scheduler** is one `CronService` instance (`src/platform/cron/service.ts:7-52`). **Boot recovery** is what `start()` does once a process starts: it clears markers left by a previous process and runs jobs that were missed (`src/platform/cron/service/ops.ts:32-64`). A **hot reload** is a settings change applied by `applyHotReload` (`src/gateway/server-core/server-reload-handlers.ts:95`) without restarting the gateway. An **in-process restart** is a gateway restart that shuts the server down and boots a new one inside the same Node process (`src/cli/gateway-cli/run-loop.ts:184-190`).

## Decisions already made

- **11 December, owner ("yes to all your picks").** The two remaining schedule faults are fixed in place: no Cordis and no switch. Cordis goes next to finishing Agent Builder (message checking and schedules). That work is not part of this spec.
- **11 December, owner.** `cron.store` applies at the next restart (Q-1). A manual `cron.run` while schedules are off still runs (Q-2). The test changes listed in FR-02 are part of the fix (Q-3).
- **11 December.** minion-ai #411 is merged into `DEV` (`0b263bff9e34`). Cron RPCs and the agent tool now reach the current scheduler after a reload (`src/gateway/server.impl.ts:1531-1537`). That removed the third fault from the earlier draft, where a stopped scheduler wrote back a reminder that had already been sent.
- **11 December, review round 2 call.** Fault 2 after an in-process restart is in scope on purpose: the `stopped` flag stays in `armTimer`, `onTimer`, the claim and the recovery loop, and shutdown always calls `stop()` (FR-05). Fault 1 after a restart stays out of scope.
- Heartbeat already applies its settings in place (see [AS-IS](#heartbeat-the-pattern-to-copy)). Nothing changes for heartbeat.

## AS-IS

### Cron reload today

- **Boot.** The gateway builds one scheduler from the boot config (`server.impl.ts:1199-1204`) and starts it after admission is ready (`server.impl.ts:1211-1244`, `server.impl.ts:1436-1439`).
- **Reload.** `cron` is a hot prefix with the action `restart-cron` (`src/gateway/config-reload.ts:62`). The file watcher and the inline `config.patch`/`config.apply` paths both reach `applyHotReload`. Its cron branch stops the current scheduler, builds a new one from the next config, and starts it without waiting (`server-reload-handlers.ts:117-131`). `setState` points the gateway at the new one (`server.impl.ts:1844-1851`). A cron reload is therefore a swap between two schedulers.
- **Settings are copied at build time.** `buildGatewayCronService` copies the file path (`server-cron.ts:72`), `cronEnabled` (`server-cron.ts:73`), `cronConfig`, which holds session retention (`server-cron.ts:131`), and the webhook URL and token (`server-cron.ts:226-227`). The scheduler reads `cronEnabled` at `ops.ts:34`, `ops.ts:74`, `ops.ts:77`, `ops.ts:128`, `timer.ts:153` and `service/store.ts:476`, and retention at `timer.ts:353`. Its `currentConfig` dependency is wired to `loadConfig` (`src/platform/cron/service/state.ts:38`, `server-cron.ts:133`) and used only to validate a job's agent binding (`ops.ts:112`, `ops.ts:151`, `timer.ts:461`). The isolated agent run already reads the current config at every run (`server-cron.ts:75-79`, `server-cron.ts:163-174`).
- **`stop()` only clears the timer** (`service.ts:17-19`, `ops.ts:66-68`). The scheduler has no stopped flag.
- **Shutdown stops the scheduler on one path only.** The boot initializer's `finalize` calls it (`server.impl.ts:1241`). `registerInitializer` registers that `finalize` only after `initialize` resolves (`src/gateway/server-core/server-owned-resources.ts:463-521`). If boot `start()` throws, for example on a schedule file that does not parse (`store.ts:22-48`), shutdown never calls `stop()`. The close handler's own cron stop (`src/gateway/server-core/server-close.ts:92-99`) is unused, because `server.impl.ts:1910-1935` passes it no `cron`.
- **Boot recovery checks the flag once.** `start()` reads `cronEnabled` at entry (`ops.ts:34`). Its catch-up then runs every missed job one after another (`timer.ts:440-442`), with no flag check and no timeout.

### Fault 1: a reminder sent twice

`start()` treats every running marker it finds as left over from a crash, clears it, and skips that job in its catch-up (`ops.ts:40-51`). During a swap, the marked job is still running in the old scheduler. A one-shot job stays due until it succeeds, so the new scheduler's first tick claims it and sends it again. A recurring job is moved on to its next time instead.

### Fault 2: "off" not stopping the timer

The old scheduler keeps its copy of `cronEnabled: true` and re-arms itself in three places:
- when a tick finishes (`timer.ts:363-365`);
- while a tick is running, through a `setTimeout` that never calls `armTimer` (`timer.ts:201-208`);
- after any mutation it still serves (`ops.ts:119`, `ops.ts:190`, `ops.ts:211`, `ops.ts:235`).

Since #411, requests no longer reach the old scheduler. Its own timer still runs, so after `cron.enabled: false` it can keep claiming and running jobs. The tick's result step re-reads the file (`timer.ts:299`), so the old scheduler also sees jobs that were added through the new one.

### How a tick claims and records jobs

A tick takes the file's lock, re-reads the file (`timer.ts:214`), finds due jobs, writes a running marker on each (`timer.ts:228-232`) and saves the file (`timer.ts:233`). It then runs the claimed jobs one after another outside the lock (`timer.ts:243-295`). Every claimed job adds one entry to `results`, whether it succeeds, fails or times out (`timer.ts:259-294`). The result step takes the lock again and records each result, which clears the markers (`timer.ts:297-330`). It runs only when `results` is not empty (`timer.ts:297`). A job that carries a marker is never claimed again (`timer.ts:393`), until the stuck-marker sweep clears markers older than 2 hours (`src/platform/cron/service/jobs.ts:28`, `jobs.ts:205-213`).

### Heartbeat: the pattern to copy

The gateway starts one heartbeat runner (`src/infra/heartbeat-runner.ts:1358`). A heartbeat settings change calls `updateConfig` on that runner (`config-reload.ts:56-61`, `server-reload-handlers.ts:111-113`). `updateConfig` is synchronous, returns early once the runner is stopped (`heartbeat-runner.ts:1419-1422`) and keeps each agent's last run time. `stop()` sets `stopped` and clears the timer (`heartbeat-runner.ts:1583-1593`). There is never a second runner.

### Tests that pin today's reload

- `src/gateway/server.reload.e2e.test.ts:219` ("applies hot reload actions and emits restart signal") asserts two scheduler instances, one `stop` and one `start` (`server.reload.e2e.test.ts:279-281`). Its mock scheduler has only `start` and `stop` (`server.reload.e2e.test.ts:18-24`).
- `src/gateway/server.reload-cron-context.test.ts:84` ("reach the new cron service and store path") asserts that a `cron.store` change switches the path live.
- `src/gateway/server.reload-cron-context.test.ts:123` ("never let the stopped service write its stale copy") loads reminder A into the boot scheduler (`:137`), reloads, rewrites the file without A from outside (`:144-145`), adds B, and expects only B (`:151`). It passes only because the reload builds a fresh scheduler with no copy in memory.
- `src/gateway/config-reload.test.ts:265-269` asserts `restartCron` for `cron.jobs`.
- `src/platform/cron/service.prevents-duplicate-timers.test.ts:17` asserts one run when two schedulers share a file.

### What the gateway test harness does

- It boots with schedules off: `MINION_SKIP_CRON=1` (`src/gateway/test-helpers.mocks.ts:622`, `:624`) and `testState.cronEnabled = false` (`src/gateway/test-helpers.server.ts:153`). A test that needs schedules sets both back, as `server.reload-cron-context.test.ts:69-72` does for the env value.
- Harness gateways do call `start()`. The harness sets `OPENCLAW_TEST_MINIMAL_GATEWAY` (`test-helpers.server.ts:116`), but the gateway reads `MINION_TEST_MINIMAL_GATEWAY` (`server.impl.ts:307-308`), so the minimal-gateway branch at `server.impl.ts:1436` is not taken.
- The proven way to make a tick claim a job in a gateway test is a `cron.add` whose `at` is already past, sent after boot, with real timers and polling (`src/gateway/server.cron.e2e.test.ts:468-481`). A job placed in the file before boot runs inside boot recovery instead, under the file's lock (`src/platform/cron/service/locked.ts:10-21`), and never gets a marker on disk.

## Design: one scheduler for the gateway's life

The gateway builds one `CronService` at boot and keeps it until shutdown. A hot reload of `cron.*` no longer stops it or builds a new one. The reload calls `cron.updateConfig({ cronEnabled })` on the same instance, the way heartbeat does:

- The flag is set at once, before `updateConfig` returns.
- Off clears the timer at once. It takes no lock.
- On takes no lock either. If boot recovery has not run and boot has called `start()`, it calls `start()`, which takes the lock as today. If recovery has run, it arms a 0 ms tick, so the first tick re-reads the file.

Every tick checks the flag inside its claim lock, after the file read and right before it marks any job, with no `await` in between. Boot recovery's catch-up stops when schedules go off. Retention and the webhook are read from the last cron settings the reload applied, so `updateConfig` carries only the flag. Shutdown always calls `stop()`.

Fault 1 needs a second `start()` that clears a marker a live run still owns. Fault 2 needs a scheduler whose flag never changes and that keeps re-arming. A hot reload creates neither: it never builds a second scheduler, and it changes the one flag that the claim, `armTimer` and the recovery loop read. An in-process restart still builds a second scheduler, but the old one is always stopped, and `stopped` is read in the same places.

## TO-BE

- Exactly one cron scheduler exists in a gateway process, from boot to shutdown, across any number of hot-reloaded `cron.*` changes.
- **R-1. No job is ever left with a running marker and no result.** A tick marks jobs only inside its claim lock while schedules are on and the scheduler is not stopped. Every job it marks gets a result recorded in the same tick.
- Switching schedules off stops new claims at once. A batch that a tick already claimed runs to its end and records its results, as a job already started does today. Boot recovery's catch-up finishes the job it is running and runs no more. Nothing new is claimed until schedules are switched on again.
- Switching schedules on arms a 0 ms tick. Boot recovery runs exactly once per process, after admission, and never clears a marker that this process's own run still holds.
- Shutdown always stops the scheduler. A stopped scheduler claims nothing, re-arms nothing and runs no more recovery, so an in-process restart leaves no old scheduler ticking.
- Retention and webhook settings take effect at their next use, without a restart.
- A `cron.store` change takes effect at the next restart, with a warning.
- Every caller keeps today's path: the `cron.*` methods, the agent tool, boot, and the schedule file format. Shutdown gains one always-registered stop.

## Requirements (slice 1)

**FR-01 · Callers unchanged.** The `cron.*` RPC names, parameters, responses and authorization do not change (`src/gateway/server-methods/cron.ts`). The agent tool keeps calling them over RPC (`src/agents/tools/automation/cron-tool.ts:442`). Boot keeps starting the scheduler through an initializer after admission is ready (`server.impl.ts:1436-1439`); FR-05 simplifies that initializer and moves its stop to an always-registered task. The schedule file format does not change. These existing tests stay green with no edits: `service.prevents-duplicate-timers.test.ts:17`, `config-reload.test.ts:265-269`, every other `src/platform/cron/*.test.ts` (including `service.issue-13992-regression.test.ts` and `service.issue-17852-daily-skip.test.ts`, which build `CronServiceState` objects by hand, so the new state fields are optional), and `src/gateway/server.cron.e2e.test.ts:98`, `:405` and `:502`. The e2e tests run locally with `vitest.e2e.config.ts`; CI does not run that config.

**FR-02 · One scheduler, and the intended test changes.** The reload's cron branch (`server-reload-handlers.ts:117-131`) stops calling `stop`, `buildGatewayCronService` and `start`. It calls `state.cronState.applyCronConfig(nextConfig.cron)` (FR-06), then `state.cronState.cron.updateConfig({ cronEnabled: resolveCronEnabled(nextConfig) })`. `resolveCronEnabled` is the boot expression at `server-cron.ts:73` (`process.env.MINION_SKIP_CRON !== "1" && cfg.cron?.enabled !== false`), exported from `server-cron.ts` and used in both places. The branch does not await the returned promise and logs a rejection through `logCron`, as it does for `start` today (`server-reload-handlers.ts:128-130`). `nextState.cronState` stays the same object. The gateway builds a `CronService` only at boot.

Code that becomes unused is deleted:
- `stopOwnedCron` (`server.impl.ts:1245-1252`), used only at `server.impl.ts:1860`;
- the `OwnedCron` type, the `cronOwners` map and its one write (`server.impl.ts:1205-1209`, `:1231`), and the `started`/`stopRequested`/`stopped` bookkeeping in `startOwnedCron` (`server.impl.ts:1212-1230`); FR-05 says what replaces them;
- `cronOwnershipSequence` (`server.impl.ts:1210`), which only feeds the reload's start parameter (`:1862`);
- the `stopCron` and `startCron` reload parameters (`server-reload-handlers.ts:88-89`, passed at `server.impl.ts:1860-1862`);
- the `buildGatewayCronService` import in the reload handlers (`server-reload-handlers.ts:31`); the `GatewayCronState` type import stays, and `resolveCronEnabled` is imported beside it;
- the stale `GatewayCronState.cronEnabled` field (`server-cron.ts:26`, returned at `:327`), which nothing reads.

The comment on the request getters (`server.impl.ts:1531`) says a cron reload replaces the service and path; it changes to say the scheduler and path are fixed for the process.

Three existing tests change on purpose, and the slice names them in its PR:
1. `server.reload.e2e.test.ts:279-281` expects one instance, `start` called once (by boot), `stop` not called by the reload, and `updateConfig` called once. Its mock (`:18-24`) gains `updateConfig = vi.fn(async () => {})`.
2. `server.reload-cron-context.test.ts:84` expects the old path after a `cron.store` change, plus the FR-07 warning. Its `cron.add` lines (`:103-106`) expect the job in the old file and the new file empty. Its helper (`:56-62`) stays: `cron.store` still plans `restartCron`.
3. `server.reload-cron-context.test.ts:123` is deleted. The hazard it guarded, a second scheduler writing its stale copy, cannot happen once a reload builds no scheduler; T-1 asserts that. The test also hid a behaviour change, stated under [What a person sees](#what-a-person-sees): it rewrote the file from outside (`:144-145`) and relied on the reload to re-read it. After this change `ensureLoaded` keeps using the copy in memory (`service/store.ts:234`), and a cron reload no longer refreshes it, so an outside edit is picked up only by the next tick (`timer.ts:214`).

**FR-03 · `updateConfig` contract.** See [contracts/cron-update-config.md](contracts/cron-update-config.md). In short:
- `updateConfig({ cronEnabled })` returns `Promise<void>`. The flag and the off path take effect before it returns.
- It does nothing after `stop()`, and nothing when the flag does not change.
- It never changes the file path or any other setting.

`MINION_SKIP_CRON=1` keeps schedules off whatever the config says (`server-cron.ts:73`).

**FR-04 · Off.** When `cronEnabled` becomes `false`:
- `updateConfig` clears the timer and resets `warnedDisabled`, so the next manual action while off logs the warning again (`service/store.ts:479-482`).
- The claim checks the flag and `stopped` inside its lock, after `ensureLoaded` returns (`timer.ts:214`) and before `findDueJobs`, with no `await` between the check and the marking loop (`timer.ts:228-232`). If schedules are off, the tick claims nothing and writes nothing. This closes the path in which a tick waits in the lock behind a manual `cron.run` (`ops.ts:219-237`) while schedules go off, and the path in which "off" lands during the file read itself.
- Boot recovery's catch-up loop (`timer.ts:440-442`) checks the flag and `stopped` before each missed job and stops when either says so. This is safe for R-1: `executeJob` keeps its marker in memory (`timer.ts:597`) and `start()` persists only after the loop, so no marker is left on disk. A one-shot that the stop leaves unrun stays due and runs on the first tick after schedules come back on. A recurring one is moved on to its next time by `start()`'s `recomputeNextRuns` (`jobs.ts:263-278`), as a job skipped by recovery is today.
- `onTimer` returns at entry while schedules are off or the scheduler is stopped (`timer.ts:189`). No path arms a timer in either state: off and `stop()` clear `state.timer`, which also holds the running-tick re-arm (`timer.ts:201-208`), and `armTimer` refuses. The entry check is a one-line backstop for an arm path added later that bypasses `armTimer`; no test is written for it.
- `armTimer` already returns while schedules are off (`timer.ts:153-156`), which covers the re-arm after a tick ends (`timer.ts:363-365`) and after each mutation.
- The run loop does not check the flag. A batch already claimed runs to its end (`timer.ts:243-295`), and the result step records every result (`timer.ts:297-330`). This is what keeps R-1: the run loop adds one result per claimed job (`timer.ts:259-294`), so `results` is empty only when nothing was claimed.
- A manual `cron.run` keeps today's behaviour while schedules are off: it logs the "scheduler disabled" warning and runs the job (`ops.ts:219-236`, `service/store.ts:475-486`).

No new code clears running markers. An earlier draft let the run loop skip claimed jobs and then clear their markers; review round 1 showed that left markers with no result when `results` was empty (`timer.ts:297`). With the flag checked at the mark, no tick marks a job it will not run, so no clearing is needed. T-3 proves it.

**FR-05 · On, boot recovery exactly once, and stop.** The scheduler gains three optional fields on `CronServiceState` (`state.ts:91-100`): `startCalled?`, `bootRecoveryDone?` and `stopped?`, each read as `false` when absent. They are optional so the two tests that build the state by hand (FR-01) still type-check.
- `start()` sets `startCalled` before it takes the lock. Inside the lock it returns at once when `bootRecoveryDone` or `stopped` is set. When schedules are off it logs "disabled" and returns, as today (`ops.ts:34-37`). Otherwise it runs boot recovery as today (`ops.ts:38-54`), with the FR-04 loop check, and sets `bootRecoveryDone`, also when the loop stopped early.
- When `cronEnabled` becomes `true` and `start()` has not been called, `updateConfig` only records the flag. Boot calls `start()` after admission is ready (`server.impl.ts:1235-1236`), and `start()` then sees the flag. Recovery therefore never runs before admission.
- When `start()` has been called but recovery has not run (the gateway booted with schedules off), `updateConfig` calls `start()` and returns its promise. Clearing markers is safe at that point: no tick has run in this process, and a manual `cron.run` keeps its marker in memory and writes the file only after the job ends (`ops.ts:232-234`), so any marker on disk came from an earlier process.
- When recovery has run, `updateConfig` takes no lock and clears no marker. It clears the timer and arms a 0 ms tick through the same callback `armTimer` uses (`timer.ts:178-182`). That tick re-reads the file (`timer.ts:214`), so it also sees jobs that were added to the file while schedules were off, even when the copy in memory has no next run time.
- `stop()` sets `stopped`, then clears the timer. `armTimer` returns at once when `stopped` is set.
- **Shutdown always stops the scheduler.** Right after boot builds the scheduler (`server.impl.ts:1204`), the gateway registers `resources.register({ component: "cron", phase: "stopping-admission", run: () => cron.stop() })`, the pattern used for the channel health monitor (`server.impl.ts:1429-1433`). This runs whether or not boot `start()` resolved. The boot initializer becomes "wait for admission, then `cron.start()`", with a `finalize` that does nothing. The `stopped` guard in `start()` stays: a shutdown can stop the scheduler before the initializer's `start()` runs, and recovery must not then clear markers and run missed jobs.

**FR-06 · Settings read at use, from the last applied settings.**
- `buildGatewayCronService` keeps `let appliedCron = params.cfg.cron` and returns `applyCronConfig(next)` on `GatewayCronState`, which sets it. The reload's cron branch calls it before `updateConfig` (FR-02). Every `cron.*` change plans `restartCron` (`config-reload.ts:62`), so `appliedCron` follows every change to retention and the webhook.
- `CronServiceDeps` gains an optional `appliedCronConfig?: () => CronConfig | undefined`, wired to `() => appliedCron`. The session reaper reads `state.deps.appliedCronConfig ? state.deps.appliedCronConfig() : state.deps.cronConfig` (`timer.ts:353`). The boot copy is used only when the getter is not wired, as in the service unit tests. A config with no `cron` section yields `undefined` and the reaper's defaults, not the boot value.
- The finished-event handler reads `cron.webhook` and `cron.webhookToken` from `appliedCron` when the event fires, not from the boot copy (`server-cron.ts:226-227`).
- Neither reads `loadConfig()` at use. `loadConfig()` returns `{}` when the config file is invalid or unreadable (`src/config/io.ts:739-743`), which would drop the webhook token while a person is mid-edit. The `currentConfig` dependency keeps its one job, the agent-binding check.

The default agent and the session-store path stay as they are. `agents` and `session` changes never trigger a cron reload (`config-reload.ts:77`, `:84`), so the swap only refreshed them as a side effect.

**FR-07 · `cron.store` applies at the next restart.**
- No reload rule changes. `cron.store` keeps the `restart-cron` action through the `cron` prefix (`config-reload.ts:62`).
- In the reload's cron branch, the gateway compares `resolveCronStorePath(nextConfig.cron?.store)` (`store.ts:11-20`, imported into the reload handlers) with `state.cronState.storePath`. When they differ, it logs one warning through `logReload.warn` (`server-reload-handlers.ts:87`). The warning says the schedule file path changes at the next restart. It names neither path. Because the check runs on every cron reload, it also fires when the whole `cron` section is added or removed, which yields the path `cron` and not `cron.store` (`config-reload.ts:182-218`). It repeats on each later cron reload until the restart.
- `cron.status` keeps returning the active path (`ops.ts:75`).
- A change that touches `cron.store` and other `cron.*` keys applies the other keys straight away.

## Success criteria

- **SC-1.** When a hot-reloaded settings change lands while a one-shot reminder is being sent, the reminder reaches the fake runner exactly once, and the reload builds 0 more `CronService` instances.
- **SC-2.** After schedules are switched off, no tick claims a job and boot recovery runs no further missed job. This holds for a tick already waiting for the file's lock, for a job added before the running batch ends, and for recovery in progress.
- **SC-3.** After every test in the DELTA table, no job in the schedule file has a running marker without a recorded result.
- **SC-4.** When schedules are switched on after a boot with them off, each leftover marker is cleared once and each missed job runs once. Boot recovery runs once per process.
- **SC-5.** A webhook or retention change takes effect on the next finished event or reaper sweep, with no restart.
- **SC-6.** After a `cron.store` change, `cron.status` reports the old path and `cron.add` writes to the old file until the next restart.
- **SC-7.** Gateway shutdown calls `stop()` once, also when boot `start()` failed.

## DELTA and verification

All tests use made-up orgs and agents, a fake runner that counts calls, and fixture state directories. The fixture directories come from `createCronStoreHarness` (`src/platform/cron/service.test-harness.ts:27`) or the gateway test hooks. No test uses a production host, Protopi or the hub database. Gateway-level tests go in the gateway lane (`src/gateway/*.test.ts`, never `*.e2e.test.ts`), so CI runs them.

Test rules:
- **Gateway-lane tests (T-1, T-2, T-3, T-6, T-7, T-10)** set `process.env.MINION_SKIP_CRON = "0"` and `testState.cronEnabled = true` in their own `beforeEach`, after the harness resets them, and restore the env value afterwards. They get a job claimed by a tick through a `cron.add` sent after boot (past-due `at` for an immediate claim, a short future `at` where the test needs a tick at a set moment). They use real timers and poll for each awaited state with a bounded wait (`vi.waitFor` or the `waitForNonEmptyFile` style of `server.cron.e2e.test.ts:481`). An assertion that something does not happen waits a fixed window of 500 ms after the triggering step is applied; on `DEV` the unwanted call arrives inside that window, because the scheduler that makes it arms at delay 0.
- **Service-level tests (T-4, T-4b, T-4c, T-9)** use `createCronStoreHarness` and may use fake timers. A fake clock advance stays under 10 minutes while a claimed job runs, or the job's own timeout turns it into an error result (`timer.ts:34`, `timer.ts:268`).
- Tests that check timers read the scheduler's own `state.timer` (and `state.running`), through a cast on the `CronService` instance's private `state`, never the global count of timers: a running job also holds a timeout timer (`timer.ts:268`).

Write the tests marked "Yes" first, against `DEV` as it is. Each must fail on `0b263bff9e34` for the stated reason and pass after the change.

| Test | Covers | What it proves | Fails on `DEV` today |
| --- | --- | --- | --- |
| **T-0** callers unchanged | FR-01 | The FR-01 tests pass with no edits | No (guard) |
| **T-1** one-shot during a settings change | FR-02, SC-1 | Boot with schedules on. Count `CronService` constructions from here on. `cron.add` a one-shot X with a past `at`; its runner blocks on a deferred promise. Poll until the runner has been called once. Send a `cron.sessionRetention` hot reload and wait 500 ms. Assert the runner was still called once and 0 new `CronService` instances were built. Release, poll until X's result is recorded, and assert no job in the file has a running marker | Yes: the reload builds a second scheduler, its `start()` clears X's marker, and its first tick calls the runner a second time |
| **T-2** off during a run | FR-04, SC-2 | Boot with schedules on. `cron.add` a one-shot X with a past `at`; its runner blocks. Poll until it is called. Send a `cron.enabled: false` hot reload. `cron.add` a one-shot Y with a past `at`, **before** releasing X. Release X and poll until X's result is recorded. Wait 500 ms. Assert Y's runner was never called and the scheduler's `state.timer` is `null` | Yes: the old scheduler's result step re-reads the file and sees Y (`timer.ts:299`), its `finally` re-arms at delay 0 (`timer.ts:363-365`), and its next tick runs Y |
| **T-3** R-1: a tick waiting for the lock when schedules go off | FR-04, SC-2, SC-3 | Boot with schedules on. `cron.add` a one-shot Y whose `at` is about 300 ms ahead. Start a forced `cron.run` of job X whose runner blocks, so X holds the file's lock. Poll until the scheduler's `state.running` is `true`, so a tick has passed its entry check and waits for the lock; fail the test if it is not. Send a `cron.enabled: false` hot reload. Release X and wait 500 ms. Assert Y's runner was never called, and no job in the file has a running marker | Yes: the old scheduler's waiting tick claims Y with its own `cronEnabled: true` and runs it after the change |
| **T-4** on before boot's start, and off/on during a run | FR-04, FR-05, SC-4 | Service level. Build with schedules off over a fixture file holding one leftover marker (job L) and one missed job (M). Call `updateConfig({ cronEnabled: true })` **before** `start()`: nothing is read and no timer is armed. Call `start()`: L's marker is cleared once and M runs once. Then start a run of a due job R that blocks; switch off and back on while it runs. R's marker is not cleared, R runs once, and recovery does not run again | — (`updateConfig` does not exist) |
| **T-4b** on after a disabled boot | FR-05, SC-4 | Service level. Build with schedules off over the same fixture. Call `start()`: it logs "disabled" and reads nothing. Write a due one-shot D into the file from outside. Call `updateConfig({ cronEnabled: true })`: L's marker is cleared once, M runs once, D runs once. Switch off and on again: no marker is cleared, recovery does not run again, and `state.timer` is armed at 0 ms | — |
| **T-4c** recovery stops on off or stop | FR-04, FR-05, SC-2 | Service level. Fixture with two missed jobs, M1 and M2; M1's runner blocks. Call `start()` with schedules on. While M1 runs, call `updateConfig({ cronEnabled: false })`. Release M1. Assert M2's runner was never called and no job in the file has a running marker. Repeat with `stop()` instead of "off" | — for "off"; the `stop()` case fails on `DEV`: M2 runs |
| **T-6** settings read at use | FR-06, SC-5 | Change `cron.webhook` and `cron.webhookToken`; the next finished event posts to the new URL with the new token (fake fetch). Change retention; the next sweep uses it. Remove the whole `cron` section; the next sweep uses the default retention, not the boot value | — |
| **T-7** `cron.store` at restart | FR-07, SC-6 | Intended change 2. The plan for `cron.store` still has `restartCron`. One warning is logged, naming no path. `cron.status` keeps the old path, and `cron.add` writes to the old file | Yes: the path switches live |
| **T-9** after stop | FR-03, FR-05 | Service level. After `stop()`: `updateConfig` arms nothing and writes nothing; a tick that was running when `stop()` was called does not re-arm when it ends; `start()` does nothing | — |
| **T-10** shutdown stops a scheduler that failed to start | FR-05, SC-7 | Gateway lane. Make boot `start()` reject (`vi.spyOn(CronService.prototype, "start").mockRejectedValue(...)`). Spy on `CronService.prototype.stop`. Close the gateway. Assert `stop` was called once | Yes: no `finalize` is registered when `initialize` rejects, so `stop` is never called |

T-5 and T-8 from round 2 are folded in: T-5's off/on during a run is the second half of T-4, and T-8's construction count is one assertion in T-1.

**Acceptance for slice 1:** T-0 to T-10 pass, the intended test changes in FR-02 pass, the gateway CI shards pass, independent review passes, and a human approves at merge (tags include `data`, because the slice changes when running markers are written to the schedule file). Run the change on the dev gateway before the normal release.

## Not covered: these exist today and stay as they are

Each of these needs its own fix. This spec does not fix them. The one part it changes on purpose is fault 2 after an in-process restart, named in the first item.

- **Settings changes that restart the gateway.** These paths build a second scheduler:
  - `gateway.reload.mode: "restart"` sends every change, `cron.*` included, to a gateway restart (`config-reload.ts:499-504`);
  - `MINION_SKIP_INLINE_HOT_RELOAD` turns `config.patch` and `config.apply` into a restart (`src/gateway/server-methods/config.ts:311-317`);
  - a change that also touches a restart key, such as `plugins.*` or `gateway.*` (`config-reload.ts:88`, `:90`), restarts the gateway.

  When a full respawn is off or fails, the restart happens inside the same process (`run-loop.ts:184-190`). Shutdown calls `stop()`, which does not wait for a run in progress. A config-driven restart waits at most 30 seconds for embedded runs (`src/infra/restart.ts:17`). The new gateway's boot recovery can then clear the marker of a run that is still going, and send that one-shot again: **fault 1 still follows an in-process restart.** **Fault 2 does not, after this change, and that is in scope on purpose:** shutdown now always calls `stop()` (FR-05), including when boot `start()` threw, and a stopped scheduler claims nothing, re-arms nothing and runs no more recovery. On `DEV` the old scheduler kept ticking whenever boot `start()` had thrown, because no stop was registered (T-10).
- **A reminder re-sent after a crash mid-send.** Boot recovery clears the marker of a one-shot that never finished, and that job stays due (`ops.ts:40-51`). A crash during the send therefore sends it again after restart. The fix is a delivery receipt per occurrence, which belongs to crash recovery (spec 162 slice 3 follow-up), not here.
- **The 2-hour stuck-marker sweep, and runs with no timeout.** The sweep clears any marker older than 2 hours (`jobs.ts:28`, `jobs.ts:205-213`). It runs on every tick and on every `cron.status` and `cron.list` (`ops.ts:26`), with no regard to whether the run is still going. A scheduled agent job with `timeoutSeconds <= 0` runs with no timeout (`timer.ts:252-256`), so a run longer than 2 hours loses its marker and its job can be claimed and run a second time, with no settings change involved. A forced `cron.run` (next item) holds the file's lock for its whole run, so no sweep can run during it.
- **An unreadable schedule file.** If the file cannot be parsed, `loadCronStore` throws (`store.ts:22-48`). In the claim lock (`timer.ts:213-214`), the tick's `finally` then re-arms from the copy in memory (`timer.ts:363-365`); with a past-due job in that copy, the delay is 0 and the tick repeats at once. In the result step (`timer.ts:299`), the throw leaves the claimed markers in the file until the next restart or until the stuck-marker sweep clears them after 2 hours. This is the one path outside R-1, and it exists on `DEV` today.
- **A manual forced run with no timeout.** `cron.run` runs the job through `executeJob` (`timer.ts:587-625`) with no timeout, while it holds the file's lock (`ops.ts:219-237`). Ticks, mutations and a first boot recovery started by "on" wait behind it. "Off" and the later "on" paths take no lock, so they do not wait. Scheduled runs time out after 10 minutes by default (`timer.ts:34`, `timer.ts:248-280`).
- **A tick armed before boot's `start()`.** A `cron.add` that reaches the scheduler before boot calls `start()` arms the timer (`ops.ts:119`). Its tick can claim a due job and write a marker, and boot recovery then clears that live marker (fault 1). This needs the RPC to land before boot's `start()` call; whether admission allows that was not checked. Gating `armTimer` on `startCalled` would close it, because a tick only ever comes from a timer that `armTimer` armed (the running-tick re-arm at `timer.ts:201-208` needs an earlier timer). This slice does not include it: it changes arming for every `CronService` used before `start()`, including unit tests that add jobs without calling `start()`, and that needs its own test sweep. It is listed under [Direction](#direction-after-slice-1).

## Cordis

Schedules stay outside Cordis for now. The in-place design removes both faults with one scheduler and no handover between instances, so a Cordis generation slot would add nothing a person sees today. What a slot would add is groundwork for moving cron into a plugin later, plus a new fail-closed "unavailable" state. It would also add a second code path and handover rules the in-place design never needs. The owner has put the next Cordis work on Agent Builder: message checking, and Agent Builder's own schedules (`schedules.json`). Agent Builder's schedules are separate from this cron service. Revisit Cordis for cron when cron moves into a plugin.

## Alternatives considered

| Alternative | Assessment |
| --- | --- |
| **Cordis generation slot behind a switch** (the 10 December draft of this spec) | Fixes the same faults, but needs handover rules, a switch and a new failure state. Nothing a person sees improves over the in-place design. Set aside by the owner on 11 December |
| **`updateConfig` under the lock for both directions, with a file re-read on "on"** (round 1 of this spec) | "Off" waits behind a manual forced run, and the re-read adds an error contract. The synchronous flag does the same job with less. Replaced after review round 1 |
| **Keep `stopped` only as `updateConfig`'s early return, as heartbeat does** (review round 2, zoom-out M-1) | Smaller, but the old scheduler of an in-process restart then keeps ticking, as on `DEV`. Not taken: fault 2 after an in-process restart is in scope on purpose |
| **Keep the swap and patch it**: a stopped flag, no marker clearing on a non-boot `start()`, load before stop | Keeps two schedulers alive during a reload and needs rules about who owns which marker. Rejected |
| **Restart the gateway on any `cron.*` change** | Simple, but it drops every socket for a settings edit, and it hits the restart gap above during a run. Rejected |
| **Make `cron.store` switch live on the one scheduler** | Needs a second lock and a handover between two files, which brings back the swap problem. Rejected; the path changes at restart (FR-07) |

## Risks

| Risk | Mitigation |
| --- | --- |
| A batch claimed just before "off" still runs after the change | Accepted and stated in TO-BE. The alternative, skipping claimed jobs, strands markers (review round 1, B1). T-3 pins the case where the change lands before the claim |
| "Off" during boot recovery moves a missed recurring job on to its next time without running it | Accepted. "Off" means do not run; a one-shot stays due. T-4c pins that no marker is left |
| A job running when settings change finishes on the settings it started with, such as an old webhook token for that one event | Accepted. FR-06 reads the webhook when the finished event fires, so only an event already being handled uses the old value |
| An outside edit to the schedule file is lost by a request that arrives before the next tick | Stated under What a person sees. Hand edits while the gateway runs are not a supported path |
| Someone expects `cron.store` to switch live | The warning in FR-07, plus this spec. T-7 pins the behaviour |

**Rollback.** Revert the slice PR. The file format and marker meaning do not change, so no data migration is needed in either direction. After a revert, the two faults return.

## Direction after slice 1

Each item below gets its own spec or revision before it is built.

- **Restart during a run.** Decide whether shutdown waits for or fences a run in progress, so boot recovery after an in-process restart cannot clear a live marker.
- **Tick armed before boot's `start()`.** Gate `armTimer` on `startCalled`, after checking every `CronService` caller that adds jobs before `start()`.
- **Stuck-marker sweep.** Tie the 2-hour sweep to the run's own timeout, or skip markers whose run is still going in this process.
- **Unreadable schedule file.** Back off instead of re-arming at delay 0, and report the error through `cron.status`.
- **Forced-run timeout.** Apply the scheduled-run timeout to `cron.run`.
- **Delivery receipts per occurrence.** With crash recovery, so a crash mid-send does not resend a one-shot.
- **Cron as a plugin.** If and when that comes, it is where a Cordis slot would fit.

## Out of scope

Heartbeat changes. The `agents.list` heartbeat reload gap: an edit to a listed agent's heartbeat waits for a restart (`config-reload.ts:77`), and that stays a separate small spec. The default agent and session-store path used by the session reaper (FR-06). Everything under [Not covered](#not-covered-these-exist-today-and-stay-as-they-are), apart from fault 2 after an in-process restart. A file format change or migration. Cordis. Agent Builder's scheduler. Production data and production rollout.

## Owner questions (settled 11 December)

| ID | Question | Answer |
| --- | --- | --- |
| **Q-1** | Should a `cron.store` change take effect at the next restart, or restart the gateway itself? | **Next restart, with a warning** |
| **Q-2** | While schedules are off, should a manual "run now" (`cron.run`) still run the job? | **Yes, as today, with the warning** |
| **Q-3** | Are the intended test changes acceptable within this slice? | **Yes, they are part of the fix.** Review round 2 turned the third (`server.reload-cron-context.test.ts:123`) from a rewrite into a deletion; FR-02 lists all three |

## Assumptions

- `cron.*` settings change rarely in production. This is unmeasured; this spec does not read production.
- Hub and the agent tool do not depend on the schedule file path changing live. Hub was not read for this spec.
- The gateway-lane vitest config picks up a new `src/gateway/*.test.ts` file. The config file was not read for this revision.

## Cited gateway files

`src/gateway/config-reload.ts`, `src/gateway/config-reload.test.ts`, `src/gateway/server.impl.ts`, `src/gateway/server.reload.e2e.test.ts`, `src/gateway/server.reload-cron-context.test.ts`, `src/gateway/server.cron.e2e.test.ts`, `src/gateway/test-helpers.mocks.ts`, `src/gateway/test-helpers.server.ts`, `src/gateway/server-core/server-reload-handlers.ts`, `src/gateway/server-core/server-cron.ts`, `src/gateway/server-core/server-close.ts`, `src/gateway/server-core/server-owned-resources.ts`, `src/gateway/server-methods/config.ts`, `src/gateway/server-methods/cron.ts`, `src/config/io.ts`, `src/platform/cron/service.ts`, `src/platform/cron/store.ts`, `src/platform/cron/service/ops.ts`, `src/platform/cron/service/timer.ts`, `src/platform/cron/service/jobs.ts`, `src/platform/cron/service/locked.ts`, `src/platform/cron/service/store.ts`, `src/platform/cron/service/state.ts`, `src/platform/cron/service.prevents-duplicate-timers.test.ts`, `src/platform/cron/service.test-harness.ts`, `src/agents/tools/automation/cron-tool.ts`, `src/infra/heartbeat-runner.ts`, `src/infra/restart.ts`, `src/cli/gateway-cli/run-loop.ts`.
