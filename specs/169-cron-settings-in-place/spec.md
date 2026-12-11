# Feature specification: Schedules (cron) apply settings changes in place

**Feature branch** `NikolasP98/cordis-timers-cron-heartbeat` · **Created** 2026-12-10 · **Revised** 2026-12-11 (round 2: synchronous `updateConfig`, after review round 1) · **Status** Draft for independent review · **Follows** minion-ai #411 (merged)

All gateway citations are pinned to minion-ai `DEV` [`0b263bff9e34`](https://github.com/NikolasP98/minion-ai/tree/0b263bff9e34bdada581b365d16d7752f56a7024), the merge of #411. Paths are relative to that repository's root and use `file:line` or `file:first-last`.

## What a person sees

Two faults go away. Both happen today when someone changes a schedule setting (anything under `cron.*`, such as turning schedules off or changing the webhook) while the gateway is running:

1. **A reminder can be sent twice.** If the change lands while a one-time reminder is being sent, the reminder goes out again a moment later.
2. **"Schedules off" does not stop them.** After `cron.enabled` is set to `false`, scheduled jobs can keep running until the gateway restarts.

After this change, a settings change that the gateway applies without restarting (a hot reload) never sends a reminder twice, and switching schedules off stops new scheduled runs straight away. The gateway keeps one scheduler for its whole life, and a hot reload changes that scheduler's settings instead of starting a second one. Changes that restart the gateway are a different path; see [Not covered](#not-covered-these-exist-today-and-stay-as-they-are).

One behaviour changes. **A change to `cron.store`, the path of the schedule file, takes effect at the next gateway restart, not straight away.** Until that restart, schedules keep running from the current file and `cron.status` keeps reporting the current path. The gateway logs a warning that the new path applies at the next restart. No file is copied or moved.

Everything else a person uses stays the same: Hub's schedule screens, the agents' cron tool, every `cron.*` method and the schedule file format.

## Terms

The **gateway** is the Node process that serves RPC and sockets. **Hub** is its management app. A **job** is one entry in the schedule file; a **one-shot** job has `schedule.kind: "at"` and runs once. The **schedule file** (the code calls it the store) is `~/.minion/cron/jobs.json` by default or the path in `cron.store` (`src/platform/cron/store.ts:8-19`, `src/gateway/server-core/server-cron.ts:72`). The **running marker** is `job.state.runningAtMs`, written to the file when a tick claims a job (`src/platform/cron/service/timer.ts:228-233`). A **tick** is one call of `onTimer` (`timer.ts:189-367`). The **scheduler** is one `CronService` instance (`src/platform/cron/service.ts:7-52`). **Boot recovery** is what `start()` does once a process starts: it clears markers left by a previous process and runs jobs that were missed (`src/platform/cron/service/ops.ts:32-64`). A **hot reload** is a settings change applied by `applyHotReload` (`src/gateway/server-core/server-reload-handlers.ts:95`) without restarting the gateway.

## Decisions already made

- **11 December, owner ("yes to all your picks").** The two remaining schedule faults are fixed in place: no Cordis and no switch. Cordis goes next to finishing Agent Builder (message checking and schedules). That work is not part of this spec.
- **11 December, owner.** `cron.store` applies at the next restart (Q-1). A manual `cron.run` while schedules are off still runs (Q-2). The test changes listed in FR-02 are part of the fix (Q-3).
- **11 December.** minion-ai #411 is merged into `DEV` (`0b263bff9e34`). Cron RPCs and the agent tool now reach the current scheduler after a reload (`src/gateway/server.impl.ts:1531-1537`). That removed the third fault from the earlier draft, where a stopped scheduler wrote back a reminder that had already been sent.
- Heartbeat already applies its settings in place (see [AS-IS](#heartbeat-the-pattern-to-copy)). Nothing changes for heartbeat.

## AS-IS

### Cron reload today

- **Boot.** The gateway builds one scheduler from the boot config (`server.impl.ts:1199-1204`) and starts it after admission is ready (`server.impl.ts:1211-1244`, `server.impl.ts:1436-1439`).
- **Reload.** `cron` is a hot prefix with the action `restart-cron` (`src/gateway/config-reload.ts:62`). The file watcher and the inline `config.patch`/`config.apply` paths both reach `applyHotReload`. Its cron branch stops the current scheduler, builds a new one from the next config, and starts it without waiting (`server-reload-handlers.ts:117-131`). `setState` points the gateway at the new one (`server.impl.ts:1844-1851`). A cron reload is therefore a swap between two schedulers.
- **Settings are copied at build time.** `buildGatewayCronService` copies the file path (`server-cron.ts:72`), `cronEnabled` (`server-cron.ts:73`), `cronConfig`, which holds session retention (`server-cron.ts:131`), and the webhook URL and token (`server-cron.ts:226-227`). The scheduler reads `cronEnabled` at `ops.ts:34`, `ops.ts:74`, `ops.ts:77`, `ops.ts:128`, `timer.ts:153` and `src/platform/cron/service/store.ts:476`, and retention at `timer.ts:353`. It already has a `currentConfig` dependency wired to `loadConfig` (`src/platform/cron/service/state.ts:38`, `server-cron.ts:133`). The isolated agent run already reads the current config at every run (`server-cron.ts:75-79`, `server-cron.ts:163-174`).
- **`stop()` only clears the timer** (`service.ts:17-19`, `ops.ts:66-68`). The scheduler has no stopped flag.

### Fault 1: a reminder sent twice

`start()` treats every running marker it finds as left over from a crash, clears it, and skips that job in its catch-up (`ops.ts:40-51`). During a swap, the marked job is still running in the old scheduler. A one-shot job stays due until it succeeds, so the new scheduler's first tick claims it and sends it again. A recurring job is moved on to its next time instead.

### Fault 2: "off" not stopping the timer

The old scheduler keeps its copy of `cronEnabled: true` and re-arms itself in three places:
- when a tick finishes (`timer.ts:363-365`);
- while a tick is running, through a `setTimeout` that never calls `armTimer` (`timer.ts:201-208`);
- after any mutation it still serves (`ops.ts:119`, `ops.ts:190`, `ops.ts:211`, `ops.ts:235`).

Since #411, requests no longer reach the old scheduler. Its own timer still runs, so after `cron.enabled: false` it can keep claiming and running jobs.

### How a tick claims and records jobs

A tick takes the file's lock, re-reads the file, finds due jobs, writes a running marker on each and saves the file (`timer.ts:213-239`). It then runs the claimed jobs one after another outside the lock (`timer.ts:243-295`). Every claimed job adds one entry to `results`, whether it succeeds, fails or times out (`timer.ts:259-294`). The result step takes the lock again and records each result, which clears the markers (`timer.ts:297-330`). It runs only when `results` is not empty (`timer.ts:297`). A job that carries a marker is never claimed again (`timer.ts:393`).

### Heartbeat: the pattern to copy

The gateway starts one heartbeat runner (`src/infra/heartbeat-runner.ts:1358`). A heartbeat settings change calls `updateConfig` on that runner (`config-reload.ts:56-61`, `server-reload-handlers.ts:111-113`). `updateConfig` is synchronous, returns early once the runner is stopped (`heartbeat-runner.ts:1419-1422`) and keeps each agent's last run time. `stop()` sets `stopped` and clears the timer (`heartbeat-runner.ts:1583-1593`). There is never a second runner.

### Tests that pin today's reload

- `src/gateway/server.reload.e2e.test.ts:219` ("applies hot reload actions and emits restart signal") asserts two scheduler instances, one `stop` and one `start` (`server.reload.e2e.test.ts:279-281`). Its mock scheduler has only `start` and `stop` (`server.reload.e2e.test.ts:18-24`).
- `src/gateway/server.reload-cron-context.test.ts:84` ("reach the new cron service and store path") asserts that a `cron.store` change switches the path live.
- `src/gateway/server.reload-cron-context.test.ts:123` ("never let the stopped service write its stale copy") loads reminder A into the boot scheduler (`:137`), reloads, rewrites the file without A from outside (`:144-145`), adds B, and expects only B (`:151`). It passes only because the reload builds a fresh scheduler with no copy in memory.
- `src/gateway/config-reload.test.ts:265-269` asserts `restartCron` for `cron.jobs`.
- `src/platform/cron/service.prevents-duplicate-timers.test.ts:17` asserts one run when two schedulers share a file.

## Design: one scheduler for the gateway's life

The gateway builds one `CronService` at boot and keeps it until shutdown. A hot reload of `cron.*` no longer stops it or builds a new one. The reload calls `cron.updateConfig({ cronEnabled })` on the same instance, the way heartbeat does:

- The flag is set at once, before `updateConfig` returns.
- Off clears the timer at once. It takes no lock.
- On is the only path that takes the file's lock: it runs boot recovery if it has never run, or arms the timer.

Every tick checks the flag inside its claim lock, before it marks any job. Retention and the webhook are read from the current config when they are used, so `updateConfig` carries only the flag.

Fault 1 needs a second `start()` that clears a marker a live run still owns. Fault 2 needs a scheduler whose flag never changes and that keeps re-arming. A hot reload creates neither: it never builds a second scheduler, and it changes the one flag that the claim, `armTimer` and the tick entry all read.

## TO-BE

- Exactly one cron scheduler exists in a gateway process, from boot to shutdown, across any number of hot-reloaded `cron.*` changes.
- **R-1. No job is ever left with a running marker and no result.** A tick marks jobs only inside its claim lock while schedules are on. Every job it marks gets a result recorded in the same tick.
- Switching schedules off stops new claims at once. A batch that a tick already claimed runs to its end and records its results, as a job already started does today. Nothing new is claimed until schedules are switched on again.
- Switching schedules on arms the timer. Boot recovery runs exactly once per process, after admission, and never clears a marker that this process's own run still holds.
- Retention and webhook settings take effect at their next use, without a restart.
- A `cron.store` change takes effect at the next restart, with a warning.
- Every caller keeps today's path: the `cron.*` methods, the agent tool, boot, shutdown, and the schedule file format.

## Requirements (slice 1)

**FR-01 · Callers unchanged.** The `cron.*` RPC names, parameters, responses and authorization do not change (`src/gateway/server-methods/cron.ts`). The agent tool keeps calling them over RPC (`src/agents/tools/automation/cron-tool.ts:442`). Boot keeps `startOwnedCron` (`server.impl.ts:1211-1244`, `:1436-1439`), and shutdown keeps its current stop path (`src/gateway/server-core/server-close.ts:94-98`). The schedule file format does not change. These existing tests stay green with no edits: `service.prevents-duplicate-timers.test.ts:17`, `config-reload.test.ts:265-269`, every other `src/platform/cron/*.test.ts`, and `src/gateway/server.cron.e2e.test.ts:98`, `:405` and `:502`. The e2e tests run locally with `vitest.e2e.config.ts`; CI does not run that config.

**FR-02 · One scheduler, and three intended test changes.** The reload's cron branch (`server-reload-handlers.ts:117-131`) stops calling `stop`, `buildGatewayCronService` and `start`. It calls `state.cronState.cron.updateConfig({ cronEnabled })` with `cronEnabled = process.env.MINION_SKIP_CRON !== "1" && nextConfig.cron?.enabled !== false`, the same expression as boot (`server-cron.ts:73`). It does not await the returned promise and logs a rejection through `logCron`, as it does for `start` today (`server-reload-handlers.ts:128-130`). `nextState.cronState` stays the same object. The gateway builds a `CronService` only at boot.

Code that becomes unused is deleted:
- `stopOwnedCron` (`server.impl.ts:1245-1252`), used only at `server.impl.ts:1860`;
- the `cronOwners` map and its one write (`server.impl.ts:1209`, `:1231`), read only by `stopOwnedCron`;
- `cronOwnershipSequence` (`server.impl.ts:1210`), which only feeds the reload's start parameter (`:1862`);
- the `stopCron` and `startCron` reload parameters (`server-reload-handlers.ts:88-89`, passed at `server.impl.ts:1860-1862`);
- the `buildGatewayCronService` import in the reload handlers (`server-reload-handlers.ts:31`); the `GatewayCronState` type import stays;
- the stale `GatewayCronState.cronEnabled` field (`server-cron.ts:26`, returned at `:327`), which nothing reads.

The comment on the request getters (`server.impl.ts:1531`) says a cron reload replaces the service and path; it changes to say the scheduler and path are fixed for the process.

Three existing tests change on purpose, and the slice names them in its PR:
1. `server.reload.e2e.test.ts:279-281` expects one instance, `updateConfig` called once, and no `stop` or `start` from the reload. Its mock (`:18-24`) gains `updateConfig = vi.fn(async () => {})`.
2. `server.reload-cron-context.test.ts:84` expects the old path after a `cron.store` change, plus the FR-07 warning. Its helper (`:56-62`) stays: `cron.store` still plans `restartCron`.
3. `server.reload-cron-context.test.ts:123` is rewritten so the one scheduler runs reminder A itself. It adds A, makes a hot reload that keeps schedules on, runs A with `cron.run` in `force` mode (A has `deleteAfterRun`, so its own run removes it: `timer.ts:612-624`), adds B, and expects only `["reminder-b"]` in the file. The outside rewrite of the file (`:144-145`) is removed; it stood for a run by a second scheduler that no longer exists.

**FR-03 · `updateConfig` contract.** See [contracts/cron-update-config.md](contracts/cron-update-config.md). In short:
- `updateConfig({ cronEnabled })` returns `Promise<void>`. The flag and the off path take effect before it returns.
- It does nothing after `stop()`, and nothing when the flag does not change.
- It never changes the file path or any other setting.

`MINION_SKIP_CRON=1` keeps schedules off whatever the config says (`server-cron.ts:73`).

**FR-04 · Off.** When `cronEnabled` becomes `false`:
- `updateConfig` clears the timer and resets `warnedDisabled`, so the next manual action while off logs the warning again (`store.ts:479-482`).
- The claim checks the flag first inside its lock (`timer.ts:213`). If schedules are off, the tick claims nothing and writes nothing. This closes the path in which a tick waits in the lock behind a manual `cron.run` (`ops.ts:219-237`) while schedules go off.
- `onTimer` returns at entry while schedules are off (`timer.ts:189`). This also stops the re-arm while a tick is running, which bypasses `armTimer` (`timer.ts:201-208`).
- `armTimer` already returns while schedules are off (`timer.ts:153-156`), which covers the re-arm after a tick ends (`timer.ts:363-365`) and after each mutation.
- The run loop does not check the flag. A batch already claimed runs to its end (`timer.ts:243-295`), and the result step records every result (`timer.ts:297-330`). This is what keeps R-1: the run loop adds one result per claimed job (`timer.ts:259-294`), so `results` is empty only when nothing was claimed.
- A manual `cron.run` keeps today's behaviour while schedules are off: it logs the "scheduler disabled" warning and runs the job (`ops.ts:219-236`, `store.ts:475-486`).

No new code clears running markers. An earlier draft let the run loop skip claimed jobs and then clear their markers; review round 1 showed that left markers with no result when `results` was empty (`timer.ts:297`). With the flag checked inside the claim, no tick marks a job it will not run, so no clearing is needed. T-3 proves it.

**FR-05 · On, and boot recovery exactly once.** The scheduler gains three flags: `startCalled`, `bootRecoveryDone` and `stopped` (`state.ts:91-100`).
- `start()` sets `startCalled` before it takes the lock. Inside the lock it returns at once when `bootRecoveryDone` is set or the scheduler is stopped. When schedules are off it logs "disabled" and returns, as today (`ops.ts:34-37`). Otherwise it runs boot recovery as today (`ops.ts:38-54`) and sets `bootRecoveryDone`.
- When `cronEnabled` becomes `true` and `start()` has not been called, `updateConfig` only records the flag. Boot calls `start()` after admission is ready (`server.impl.ts:1235-1236`), and `start()` then sees the flag. Recovery therefore never runs before admission.
- When `start()` has been called but recovery has not run (the gateway booted with schedules off), `updateConfig` calls `start()`. Clearing markers is safe at that point: no tick has run in this process, and a manual `cron.run` keeps its marker in memory and writes the file only after the job ends (`ops.ts:232-234`), so any marker on disk came from an earlier process.
- When recovery has run, `updateConfig` arms the timer inside the lock and clears no marker. Past-due jobs run on the first tick, which re-reads the file (`timer.ts:214`).

**FR-06 · Settings read at use.**
- The session reaper reads retention from `state.deps.currentConfig?.().cron`, with the boot copy as fallback (`timer.ts:353`).
- The finished-event handler reads `cron.webhook` and `cron.webhookToken` from `loadConfig()` when the event fires, not from the boot copy (`server-cron.ts:226-227`).

The default agent and the session-store path stay as they are. `agents` and `session` changes never trigger a cron reload (`config-reload.ts:77`, `:84`), so the swap only refreshed them as a side effect.

**FR-07 · `cron.store` applies at the next restart.**
- No reload rule changes. `cron.store` keeps the `restart-cron` action through the `cron` prefix (`config-reload.ts:62`).
- In the reload's cron branch, the gateway compares `resolveCronStorePath(nextConfig.cron?.store)` (`store.ts:11-20`) with `state.cronState.storePath`. When they differ, it logs one warning through `logReload.warn` (`server-reload-handlers.ts:87`). The warning says the schedule file path changes at the next restart. It names neither path. Because the check runs on every cron reload, it also fires when the whole `cron` section is added or removed, which yields the path `cron` and not `cron.store` (`config-reload.ts:182-218`). It repeats on each later cron reload until the restart.
- `cron.status` keeps returning the active path (`ops.ts:75`).
- A change that touches `cron.store` and other `cron.*` keys applies the other keys straight away.

## Success criteria

- **SC-1.** When a hot-reloaded settings change lands while a one-shot reminder is being sent, the reminder reaches the fake channel exactly once.
- **SC-2.** After schedules are switched off, no tick claims a job. This holds for a tick already waiting for the file's lock, for a job added afterwards, and while the clock moves past several due times.
- **SC-3.** After boot, a few hot reloads (off, on, a retention change) build 0 more `CronService` instances.
- **SC-4.** After every test in the DELTA table, no job in the schedule file has a running marker without a recorded result.
- **SC-5.** When schedules are switched on after a boot with them off, each leftover marker is cleared once and each missed job runs once. Boot recovery runs once per process.
- **SC-6.** A webhook or retention change takes effect on the next finished event or reaper sweep, with no restart.
- **SC-7.** After a `cron.store` change, 0 jobs are lost or run twice, and `cron.status` reports the old path until the next restart.

## DELTA and verification

All tests use made-up orgs and agents, a fake runner or channel stub that counts sends, fixture state directories, and fake timers. The fixture directories come from `createCronStoreHarness` (`src/platform/cron/service.test-harness.ts:27`) or the gateway test hooks. No test uses a production host, Protopi or the hub database. Gateway-level tests go in the gateway lane (`src/gateway/*.test.ts`, never `*.e2e.test.ts`), so CI runs them.

Write the tests marked "Yes" first, against `DEV` as it is. Each must fail on `0b263bff9e34` for the stated reason and pass after the change. Tests that check timers read the scheduler's own `state.timer`, never the global count of fake timers: a running job also holds a 10-minute timeout timer (`timer.ts:268`).

| Test | Covers | What it proves | Fails on `DEV` today |
| --- | --- | --- | --- |
| **T-0** callers unchanged | FR-01 | The FR-01 tests pass with no edits. A `cron.add` over RPC and through the agent-tool path after a settings change lands in the file once | No (guard) |
| **T-1** one-shot during a settings change | FR-02, SC-1 | A one-shot starts; its runner blocks on a deferred promise. A `cron.sessionRetention` hot reload lands. Advance the fake clock so any scheduler armed by the reload ticks, **before** releasing the runner. Assert the runner was called once. Release, flush, and assert one send and no marker left | Yes: the new scheduler's start clears the marker and its first tick calls the runner a second time |
| **T-2** off during a run | FR-04, SC-2 | A job starts; its runner blocks. A `cron.enabled: false` hot reload lands. **Release** the runner, then `cron.add` a recurring job and advance the clock past several of its due times. Assert the added job's runner is never called and the scheduler's `state.timer` is `null` | Yes: the old scheduler re-arms when its run ends and runs the added job |
| **T-3** R-1: a tick waiting for the lock when schedules go off | FR-04, SC-2, SC-4 | A manual `cron.run` of job X blocks inside the lock. Job Y becomes due and the clock moves, so a tick passes its entry check and waits for the lock. A `cron.enabled: false` hot reload lands. Release X. Assert Y's runner is never called, and no job in the file has a running marker | Yes: the old scheduler's waiting tick claims Y with its own `cronEnabled: true` and runs it after the change |
| **T-4** on after a disabled boot, recovery once | FR-05, SC-5 | Service level. Build with schedules off over a fixture file holding one leftover marker and one missed job. Call `updateConfig({ cronEnabled: true })` **before** `start()`: nothing is read and no timer is armed. Call `start()`: the marker is cleared once and the missed job runs once. Switch off and on, then call `start()` again: no marker is cleared and recovery does not run again | — (`updateConfig` does not exist) |
| **T-5** off and on during a run | FR-04, FR-05 | During a run, switch off and back on. The running job's marker is not cleared, and the job is sent once | — |
| **T-6** settings read at use | FR-06, SC-6 | Change `cron.webhook`; the next finished event posts to the new URL (fake fetch). Change retention; the next sweep uses it | — |
| **T-7** `cron.store` at restart | FR-07, SC-7 | The plan for `cron.store` still has `restartCron`. The warning is logged. Status keeps the old path and jobs keep running from the old file. A reload that adds the whole `cron` section with a new store also warns. A fresh boot with the new config uses the new path | Yes: the path switches live |
| **T-8** no second scheduler | FR-02, SC-3 | Count `CronService` constructions after boot. Make three hot reloads: off, on, and a retention change. Assert 0 new constructions | Yes: 3 |
| **T-9** after stop | FR-03, FR-05 | After `stop()`: `updateConfig` arms nothing and writes nothing; a tick that was running when `stop()` was called does not re-arm when it ends; `start()` does nothing | — |

**Acceptance for slice 1:** T-0 to T-9 pass, the three intended test changes in FR-02 pass, the gateway CI shards pass, independent review passes, and a human approves at merge (tags include `data`, because the slice changes when running markers are written to the schedule file). Run the change on the dev gateway before the normal release.

## Not covered: these exist today and stay as they are

Each of these needs its own fix. This spec does not change any of them.

- **Settings changes that restart the gateway.** Both faults can still happen on these paths, because a restart builds a second scheduler:
  - `gateway.reload.mode: "restart"` sends every change, `cron.*` included, to a gateway restart (`config-reload.ts:499-504`);
  - `MINION_SKIP_INLINE_HOT_RELOAD` turns `config.patch` and `config.apply` into a restart (`src/gateway/server-methods/config.ts:311-317`);
  - a change that also touches a restart key, such as `plugins.*` or `gateway.*` (`config-reload.ts:88`, `:90`), restarts the gateway.

  When a full respawn is off or fails, the restart happens inside the same process (`src/cli/gateway-cli/run-loop.ts:184-190`). Shutdown calls `stop()`, which does not wait for a run in progress (`server.impl.ts:1241`, `server-close.ts:94-98`). A config-driven restart waits at most 30 seconds for embedded runs (`src/infra/restart.ts:17`). The new gateway's boot recovery can then clear the marker of a run that is still going, and send that one-shot again (fault 1). The new `stopped` flag (FR-05) does stop the old scheduler re-arming after shutdown, so fault 2 does not follow a restart.
- **A reminder re-sent after a crash mid-send.** Boot recovery clears the marker of a one-shot that never finished, and that job stays due (`ops.ts:40-51`). A crash during the send therefore sends it again after restart. The fix is a delivery receipt per occurrence, which belongs to crash recovery (spec 162 slice 3 follow-up), not here.
- **An unreadable schedule file.** If the file cannot be parsed, `loadCronStore` throws (`store.ts:22-48`). In the claim lock (`timer.ts:213-214`), the tick's `finally` then re-arms from the copy in memory (`timer.ts:363-365`); with a past-due job in that copy, the delay is 0 and the tick repeats at once. In the result step (`timer.ts:299`), the throw leaves the claimed markers in the file until the next restart. This is the one path outside R-1, and it exists on `DEV` today.
- **A manual forced run with no timeout.** `cron.run` runs the job through `executeJob` (`timer.ts:587-625`) with no timeout, while it holds the file's lock (`ops.ts:219-237`). Ticks, mutations and the "on" path of a settings change wait behind it. The "off" path takes no lock, so it does not wait. Scheduled runs time out after 10 minutes by default (`timer.ts:34`, `timer.ts:248-280`).

## Cordis

Schedules stay outside Cordis for now. The in-place design removes both faults with one scheduler and no handover between instances, so a Cordis generation slot would add nothing a person sees today. What a slot would add is groundwork for moving cron into a plugin later, plus a new fail-closed "unavailable" state. It would also add a second code path and handover rules the in-place design never needs. The owner has put the next Cordis work on Agent Builder: message checking, and Agent Builder's own schedules (`schedules.json`). Agent Builder's schedules are separate from this cron service. Revisit Cordis for cron when cron moves into a plugin.

## Alternatives considered

| Alternative | Assessment |
| --- | --- |
| **Cordis generation slot behind a switch** (the 10 December draft of this spec) | Fixes the same faults, but needs handover rules, a switch and a new failure state. Nothing a person sees improves over the in-place design. Set aside by the owner on 11 December |
| **`updateConfig` under the lock for both directions, with a file re-read on "on"** (round 1 of this spec) | "Off" waits behind a manual forced run, and the re-read adds an error contract. The synchronous flag does the same job with less. Replaced after review round 1 |
| **Keep the swap and patch it**: a stopped flag, no marker clearing on a non-boot `start()`, load before stop | Keeps two schedulers alive during a reload and needs rules about who owns which marker. Rejected |
| **Restart the gateway on any `cron.*` change** | Simple, but it drops every socket for a settings edit, and it hits the restart gap above during a run. Rejected |
| **Make `cron.store` switch live on the one scheduler** | Needs a second lock and a handover between two files, which brings back the swap problem. Rejected; the path changes at restart (FR-07) |

## Risks

| Risk | Mitigation |
| --- | --- |
| A batch claimed just before "off" still runs after the change | Accepted and stated in TO-BE. The alternative, skipping claimed jobs, strands markers (review round 1, B1). T-3 pins the case where the change lands before the claim |
| A job running when settings change finishes on the settings it started with, such as an old webhook token for that one event | Accepted. FR-06 reads the webhook when the finished event fires, so only an event already being handled uses the old value |
| Someone expects `cron.store` to switch live | The warning in FR-07, plus this spec. T-7 pins the behaviour |
| Reading the current config at each use costs more than reading a copy | These reads happen once per finished event and once per reaper sweep (throttled to 5 minutes), not per request. The isolated run already does the same (`server-cron.ts:75-79`) |

**Rollback.** Revert the slice PR. The file format and marker meaning do not change, so no data migration is needed in either direction. After a revert, the two faults return.

## Direction after slice 1

Each item below gets its own spec or revision before it is built.

- **Restart during a run.** Decide whether shutdown waits for or fences a run in progress, so boot recovery after an in-process restart cannot clear a live marker.
- **Unreadable schedule file.** Back off instead of re-arming at delay 0, and report the error through `cron.status`.
- **Forced-run timeout.** Apply the scheduled-run timeout to `cron.run`.
- **Delivery receipts per occurrence.** With crash recovery, so a crash mid-send does not resend a one-shot.
- **Cron as a plugin.** If and when that comes, it is where a Cordis slot would fit.

## Out of scope

Heartbeat changes. The `agents.list` heartbeat reload gap: an edit to a listed agent's heartbeat waits for a restart (`config-reload.ts:77`), and that stays a separate small spec. The default agent and session-store path used by the session reaper (FR-06). Everything under [Not covered](#not-covered-these-exist-today-and-stay-as-they-are). A file format change or migration. Cordis. Agent Builder's scheduler. Production data and production rollout.

## Owner questions (settled 11 December)

| ID | Question | Answer |
| --- | --- | --- |
| **Q-1** | Should a `cron.store` change take effect at the next restart, or restart the gateway itself? | **Next restart, with a warning** |
| **Q-2** | While schedules are off, should a manual "run now" (`cron.run`) still run the job? | **Yes, as today, with the warning** |
| **Q-3** | Are the intended test changes acceptable within this slice? | **Yes, they are part of the fix.** Review round 1 found a third (`server.reload-cron-context.test.ts:123`); FR-02 lists all three |

## Assumptions

- `cron.*` settings change rarely in production. This is unmeasured; this spec does not read production.
- Hub and the agent tool do not depend on the schedule file path changing live. Hub was not read for this spec.

## Cited gateway files

`src/gateway/config-reload.ts`, `src/gateway/config-reload.test.ts`, `src/gateway/server.impl.ts`, `src/gateway/server.reload.e2e.test.ts`, `src/gateway/server.reload-cron-context.test.ts`, `src/gateway/server.cron.e2e.test.ts`, `src/gateway/server-core/server-reload-handlers.ts`, `src/gateway/server-core/server-cron.ts`, `src/gateway/server-core/server-close.ts`, `src/gateway/server-methods/config.ts`, `src/gateway/server-methods/cron.ts`, `src/platform/cron/service.ts`, `src/platform/cron/store.ts`, `src/platform/cron/service/ops.ts`, `src/platform/cron/service/timer.ts`, `src/platform/cron/service/store.ts`, `src/platform/cron/service/state.ts`, `src/platform/cron/service.prevents-duplicate-timers.test.ts`, `src/platform/cron/service.test-harness.ts`, `src/agents/tools/automation/cron-tool.ts`, `src/infra/heartbeat-runner.ts`, `src/infra/restart.ts`, `src/cli/gateway-cli/run-loop.ts`.
