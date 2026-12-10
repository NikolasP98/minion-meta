# Feature specification: Schedules (cron) apply settings changes in place

**Feature branch** `NikolasP98/cordis-timers-cron-heartbeat` · **Created** 2026-12-10 · **Revised** 2026-12-11 (in-place design, owner picks of 11 December) · **Status** Draft for independent review · **Follows** minion-ai #411 (merged)

All gateway citations are pinned to minion-ai `DEV` [`0b263bff9e34`](https://github.com/NikolasP98/minion-ai/tree/0b263bff9e34bdada581b365d16d7752f56a7024), the merge of #411. Paths are relative to that repository's root and use `file:line` or `file:first-last`.

## What a person sees

Two faults go away. Both happen today when someone changes a schedule setting (anything under `cron.*`, such as turning schedules off or changing the webhook) while the gateway is running:

1. **A reminder can be sent twice.** If the change lands while a one-time reminder is being sent, the reminder goes out again a moment later.
2. **"Schedules off" does not stop them.** After `cron.enabled` is set to `false`, scheduled jobs can keep running until the gateway restarts.

After this change, every reminder is sent once across any number of settings changes, and switching schedules off stops scheduled runs straight away. These faults cannot come back after any settings change, because the gateway keeps one scheduler for its whole life and never starts a second one.

One behaviour changes. **A change to `cron.store`, the path of the schedule file, takes effect at the next gateway restart, not straight away.** Until that restart, schedules keep running from the current file and `cron.status` keeps reporting the current path. The gateway logs a warning that says the new path applies at the next restart. No file is copied or moved.

Everything else a person uses stays the same: Hub's schedule screens, the agents' cron tool, every `cron.*` method and the schedule file format.

## Terms

The **gateway** is the Node process that serves RPC and sockets. **Hub** is its management app. A **job** is one entry in the schedule file; a **one-shot** job has `schedule.kind: "at"` and runs once. The **schedule file** (the code calls it the store) is `~/.minion/cron/jobs.json` by default or the path in `cron.store` (`src/platform/cron/store.ts:8-19`, `src/gateway/server-core/server-cron.ts:72`). The **running marker** is `job.state.runningAtMs`, written to the file when a tick claims a job (`src/platform/cron/service/timer.ts:228-233`). The **scheduler** is one `CronService` instance (`src/platform/cron/service.ts:7-52`). **Boot recovery** is what `start()` does once a process starts: it clears markers left by a previous process and runs jobs that were missed (`src/platform/cron/service/ops.ts:32-64`).

## Decisions already made

- **11 December, owner ("yes to all your picks").** The two remaining schedule faults are fixed in place: no Cordis and no switch. Cordis goes next to finishing Agent Builder (message checking and schedules). That work is not part of this spec.
- **11 December.** minion-ai #411 is merged into `DEV` (`0b263bff9e34`). Cron RPCs and the agent tool now reach the current scheduler after a reload (`src/gateway/server.impl.ts:1531-1537`). That removed the third fault from the earlier draft, where a stopped scheduler wrote back a reminder that had already been sent.
- Heartbeat already applies its settings in place (see [AS-IS](#heartbeat-the-pattern-to-copy)). Nothing changes for heartbeat.

## AS-IS

### Cron reload today

- **Boot.** The gateway builds one scheduler from the boot config (`server.impl.ts:1199-1204`) and starts it after admission is ready (`server.impl.ts:1211-1244`, `server.impl.ts:1436-1439`).
- **Reload.** `cron` is a hot prefix with the action `restart-cron` (`src/gateway/config-reload.ts:62`). The file watcher and the inline `config.patch`/`config.apply` paths both reach `applyHotReload`. Its cron branch stops the current scheduler, builds a new one from the next config, and starts it without waiting (`src/gateway/server-core/server-reload-handlers.ts:117-131`). `setState` points the gateway at the new one (`server.impl.ts:1844-1851`). A cron reload is therefore a swap between two schedulers.
- **Settings are copied at build time.** `buildGatewayCronService` copies these from the config it is given:
  - the file path (`server-cron.ts:72`);
  - `cronEnabled` (`server-cron.ts:73`);
  - `cronConfig`, which holds session retention (`server-cron.ts:131`);
  - the default agent and session-store path (`server-cron.ts:120-125`);
  - the webhook URL and token (`server-cron.ts:226-227`).

  The scheduler reads `cronEnabled` at `ops.ts:34`, `ops.ts:74`, `ops.ts:77`, `ops.ts:128`, `timer.ts:153` and `src/platform/cron/service/store.ts:476`. It reads retention at `timer.ts:353`, and the default agent and session store at `timer.ts:333-345`. The isolated agent run already reads the current config at every run (`server-cron.ts:75-79`, `server-cron.ts:163-174`).
- **`stop()` only clears the timer** (`service.ts:17-19`, `ops.ts:66-68`). The scheduler has no stopped flag.

### Fault 1: a reminder sent twice

`start()` treats every running marker it finds as left over from a crash, clears it, and skips that job in its catch-up (`ops.ts:40-51`). During a swap, the marked job is still running in the old scheduler. A one-shot job stays due until it succeeds, so the new scheduler's first tick claims it and sends it again. A recurring job is moved on to its next time instead.

### Fault 2: "off" not stopping the timer

The old scheduler keeps its copy of `cronEnabled: true` and re-arms itself in three places:
- when a run finishes (`timer.ts:363-365`);
- while a run is in progress, through a `setTimeout` that never calls `armTimer` (`timer.ts:201-208`);
- after any mutation it still serves (`ops.ts:119`, `ops.ts:190`, `ops.ts:211`, `ops.ts:235`).

Since #411, requests no longer reach the old scheduler. Its own timer still runs, so after `cron.enabled: false` it can keep claiming and running jobs.

### Heartbeat: the pattern to copy

The gateway starts one heartbeat runner (`src/infra/heartbeat-runner.ts:1358`). A heartbeat settings change calls `updateConfig` on that runner (`config-reload.ts:56-61`, `server-reload-handlers.ts:111-113`). `updateConfig` returns early once the runner is stopped (`heartbeat-runner.ts:1419-1422`) and keeps each agent's last run time. `stop()` sets `stopped` and clears the timer (`heartbeat-runner.ts:1583-1593`). There is never a second runner.

### Tests that pin today's reload

- `src/gateway/server.reload.e2e.test.ts:219` ("applies hot reload actions and emits restart signal") asserts two scheduler instances, one `stop` and one `start` (`server.reload.e2e.test.ts:279-281`).
- `src/gateway/server.reload-cron-context.test.ts:84` ("reach the new cron service and store path") asserts that a `cron.store` change switches the path live. Its helper asserts `restartCron` for `cron.store` (`server.reload-cron-context.test.ts:59-60`).
- `src/gateway/server.reload-cron-context.test.ts:123` asserts that a stale copy never comes back.
- `src/gateway/config-reload.test.ts:265-269` asserts `restartCron` for `cron.jobs`.
- `src/platform/cron/service.prevents-duplicate-timers.test.ts:17` asserts one run when two schedulers share a file.

## Design: one scheduler for the gateway's life

The gateway builds one `CronService` at boot and keeps it until shutdown. A `cron.*` settings change no longer stops it or builds a new one. The reload calls `cron.updateConfig(...)` on the same instance, the way heartbeat does. Settings the scheduler copies today are either passed in through `updateConfig` or read from the current config each time they are used.

The two faults cannot recur, because both need two schedulers alive at once. Fault 1 needs a second `start()` to clear a marker that a live run still owns. Fault 2 needs a stopped scheduler that keeps old settings and re-arms. With one scheduler for the whole process, no reload creates a second one.

## TO-BE

- Exactly one cron scheduler exists in a gateway process, from boot to shutdown, across any number of `cron.*` changes.
- A settings change takes effect on that scheduler in the order the changes arrive. It waits behind any work that holds the schedule file's lock, as every mutation does today.
- Switching schedules off stops scheduled runs. A job that has already started finishes and records its result. Nothing else is started by the scheduler until schedules are switched on again.
- Switching schedules on arms the timer. Boot recovery runs at most once per process, and never clears a marker that this process's own run still holds.
- Webhook, token, retention, default agent and session-store settings take effect at their next use, without a restart.
- A `cron.store` change takes effect at the next restart, with a warning.
- Every caller keeps today's path: the `cron.*` methods, the agent tool, boot, shutdown, and the schedule file format.

## Requirements (slice 1)

**FR-01 · Callers unchanged.** The `cron.*` RPC names, parameters, responses and authorization do not change (`src/gateway/server-methods/cron.ts`). The agent tool keeps calling them over RPC (`src/agents/tools/automation/cron-tool.ts:442`). Boot keeps `startOwnedCron` (`server.impl.ts:1436-1439`), and shutdown keeps its current stop path. The schedule file format does not change. These existing tests stay green with no edits: `service.prevents-duplicate-timers.test.ts:17`, `config-reload.test.ts:265-269`, `server.reload-cron-context.test.ts:123`, and `src/gateway/server.cron.e2e.test.ts:98`, `:405` and `:502`. The e2e tests run locally with `vitest.e2e.config.ts`; CI does not run that config.

**FR-02 · One scheduler.** The reload's cron branch (`server-reload-handlers.ts:117-131`) stops calling `stop`, `buildGatewayCronService` and `start`. It calls `updateConfig` on the current scheduler and does not await it, as today it does not await `start` (`server-reload-handlers.ts:128-130`). A rejection is logged through `logCron`. The gateway builds a `CronService` only at boot. The reload no longer uses the `stopCron`/`startCron` reload parameters (`server.impl.ts:1860-1862`). Two test assertions change on purpose, and the slice names them in its PR:
- `server.reload.e2e.test.ts:279-281`: one instance, and `updateConfig` called once.
- The helper at `server.reload-cron-context.test.ts:59-60`: it uses a `cron.enabled` change.

**FR-03 · `updateConfig` contract.** See [contracts/cron-update-config.md](contracts/cron-update-config.md). In short:
- `updateConfig` takes the next `cronEnabled` and `cronConfig`.
- It runs inside the schedule file's lock, so it is ordered with ticks and every mutation.
- Calls apply in arrival order.
- It never changes the file path.
- It does nothing after `stop()`.

`MINION_SKIP_CRON=1` keeps schedules off whatever the config says (`server-cron.ts:73`).

**FR-04 · Off means off.** When `cronEnabled` becomes `false`:
- `updateConfig` clears the timer.
- `onTimer` returns at entry while schedules are off. This also covers the timer set without `armTimer` at `timer.ts:204`.
- The run loop checks the flag before it starts each claimed job (`timer.ts:243`).
- A job that has started finishes and records its result.
- A claimed job that has not started is not run. Its marker is cleared in the result-recording lock (`timer.ts:297-330`). Its next run time is left as it is, so it is due again when schedules are switched on.
- `armTimer` already returns while schedules are off (`timer.ts:153-156`).
- A manual `cron.run` keeps today's behaviour while schedules are off: it logs the "scheduler disabled" warning and runs the job (`ops.ts:219-236`, `store.ts:475-486`).

**FR-05 · On.** When `cronEnabled` becomes `true`:
- **Boot recovery has already run in this process.** Inside the lock, re-read the file (`forceReload`), recompute next run times as maintenance, and arm the timer. Do not clear any marker. Past-due jobs run on the first tick.
- **The gateway booted with schedules off.** `start()` returned before it loaded anything (`ops.ts:34-37`). Run the same boot recovery once, inside the lock: clear markers, run missed jobs, recompute, write and arm (`ops.ts:38-54`). Then record that boot recovery is done.

  Clearing markers is safe at that point. No tick has run in this process. A manual `cron.run` holds the lock for its whole run and writes the file only after the job ends (`ops.ts:219-236`), so any marker on disk came from an earlier process.

**FR-06 · Settings read at use.**
- The session reaper reads retention from the scheduler's current `cronConfig` (`timer.ts:353`).
- The finished-event handler reads `cron.webhook` and `cron.webhookToken` from the current config when the event fires, not from the boot copy (`server-cron.ts:226-227`).
- The default agent and the session-store path resolve from the current config at each use (`server-cron.ts:120-125`, used at `timer.ts:333-345`).

Today a `cron.*` swap refreshes these copies. One long-lived scheduler would keep its boot values forever unless they are read at use.

**FR-07 · `cron.store` applies at the next restart.**
- Add the reload rule `{ prefix: "cron.store", kind: "none" }` before the `cron` rule (`config-reload.ts:62`).
- When a reload plan includes `cron.store`, the gateway logs one warning. The warning says the schedule file path changes at the next restart and names neither the old nor the new path.
- `cron.status` keeps returning the active path (`ops.ts:75`).
- A change that touches `cron.store` and other `cron.*` keys applies the other keys straight away.
- Assert the warning and the unchanged path in a rewrite of the test at `server.reload-cron-context.test.ts:84`.

## Success criteria

- **SC-1.** Across 100 settings changes, each made while a different one-shot reminder is being sent, every reminder reaches the fake channel exactly once: 0 duplicates and 0 missing.
- **SC-2.** After schedules are switched off, the scheduler starts 0 jobs. This holds when the change lands during a run, for a second job claimed in the same tick, and for a job added afterwards.
- **SC-3.** After 100 settings changes, the process has built exactly 1 `CronService` and holds at most 1 cron tick timer.
- **SC-4.** When schedules are switched on after a boot with them off, each leftover marker is cleared once and each missed job runs once.
- **SC-5.** A webhook or retention change takes effect on the next finished event or reaper sweep, with no restart.
- **SC-6.** After a `cron.store` change, 0 jobs are lost or run twice, and `cron.status` reports the old path until the next restart.

## DELTA and verification

All tests use made-up orgs and agents, a fake channel stub that counts sends, fixture state directories, and fake timers. The fixture directories come from `createCronStoreHarness` (`src/platform/cron/service.test-harness.ts:27`) or the gateway test hooks. No test uses a production host, Protopi or the hub database. Gateway-level tests go in the gateway lane (`src/gateway/*.test.ts`, never `*.e2e.test.ts`), so CI runs them.

Write T-1 and T-2 first, against `DEV` as it is. Each must fail on `0b263bff9e34`, which reproduces the fault, and pass after the change.

| Test | Covers | What it proves | Fails on `DEV` today |
| --- | --- | --- | --- |
| **T-0** callers unchanged | FR-01 | The FR-01 tests pass with no edits. A `cron.add` over RPC and through the agent-tool path after a settings change lands in the file once | No (guard) |
| **T-1** one-shot during a settings change | FR-02, FR-05, SC-1 | A `cron.sessionRetention` change lands while a one-shot runs; the runner blocks on a deferred promise. Exactly one send. The marker survives the change | Yes: two sends |
| **T-2** off during a run | FR-04, SC-2 | `cron.enabled: false` lands during a run. Then `cron.add` is called and the clock moves past several due times. No job starts after the change, and no tick timer is armed | Yes: the old scheduler keeps ticking |
| **T-3** claimed but not started | FR-04, SC-2 | Two jobs are claimed in one tick and schedules are switched off while the first runs. The second never starts, its marker is cleared, and it is still due | — |
| **T-4** on after a disabled boot | FR-05, SC-4 | Boot with `cron.enabled: false` and a fixture file holding one leftover marker and one missed job. Switch on: the marker is cleared once and the missed job runs once. Switch off and on again: no marker is cleared the second time | — |
| **T-5** off and on during a run | FR-04, FR-05 | During a run, switch off and back on. The running job's marker is not cleared and the job is sent once | — |
| **T-6** settings read at use | FR-06, SC-5 | Change `cron.webhook`; the next finished event posts to the new URL (fake fetch). Change retention; the next sweep uses it. Change the default agent; the next reaper sweep uses the new session store | — |
| **T-7** `cron.store` at restart | FR-07, SC-6 | The plan for `cron.store` has no `restartCron`. A warning is logged. Status keeps the old path and jobs keep running from the old file. A fresh boot with the new config uses the new path | Yes: the path switches live |
| **T-8** one scheduler across 100 changes | FR-02, FR-03, SC-1, SC-3 | 100 mixed `cron.*` changes, each with a due job and a concurrent `cron.add`. One `CronService` is built; at most one tick timer remains; each occurrence runs once | Yes: 101 instances |
| **T-9** `updateConfig` after stop | FR-03 | After `stop()`, `updateConfig` arms nothing and writes nothing | — |

**Acceptance for slice 1:** T-0 to T-9 pass, the gateway CI shards pass, independent review passes, and a human approves at merge (tags include `data`). Run the change on the dev gateway before the normal release.

## Not covered: these exist today and stay as they are

Each of these needs its own fix. This spec does not change any of them.

- **A reminder re-sent after a crash mid-send.** Boot recovery clears the marker of a one-shot that never finished, and that job stays due (`ops.ts:40-51`). A crash during the send therefore sends it again after restart. The fix is a delivery receipt per occurrence, which belongs to crash recovery (spec 162 slice 3 follow-up), not here.
- **A restart inside the same process during a run.** On SIGUSR1, or when a full respawn is off or fails, the gateway restarts inside the same process after a clean shutdown (`src/cli/gateway-cli/run-loop.ts:177-180`). Shutdown calls `stop()`, which does not wait for a run in progress (`server.impl.ts:1241`, `server.impl.ts:1245-1252`, `src/gateway/server-core/server-close.ts:94-98`). A config-driven restart waits at most 30 seconds for embedded runs (`src/infra/restart.ts:17`). The new gateway's boot recovery can then clear the marker of a run that is still going, and the old scheduler re-arms when that run ends (`timer.ts:363-365`). This is a gateway-level swap. One scheduler per gateway life does not cover it.
- **A tight retry loop on an unreadable schedule file.** If the file cannot be parsed, `loadCronStore` throws (`store.ts:22-48`) inside the tick's lock (`timer.ts:213-214`). The tick's `finally` re-arms from the copy in memory (`timer.ts:363-365`). With a past-due job in that copy, the delay is 0 and the tick repeats at once.
- **A manual forced run with no timeout.** `cron.run` runs the job through `executeJob` (`timer.ts:587-606`) with no timeout, while it holds the file's lock (`ops.ts:219-236`). Ticks, mutations and now settings changes wait behind it. Scheduled runs time out after 10 minutes by default (`timer.ts:34`, `timer.ts:248-280`).

## Cordis

Schedules stay outside Cordis for now. The in-place design removes both faults with one scheduler and no handover between instances, so a Cordis generation slot would add nothing a person sees today. What a slot would add is groundwork for moving cron into a plugin later, plus a new fail-closed "unavailable" state. It would also add a second code path and handover rules the in-place design never needs. The owner has put the next Cordis work on Agent Builder: message checking, and Agent Builder's own schedules (`schedules.json`). Agent Builder's schedules are separate from this cron service. Revisit Cordis for cron when cron moves into a plugin.

## Alternatives considered

| Alternative | Assessment |
| --- | --- |
| **Cordis generation slot behind a switch** (the 10 December draft of this spec) | Fixes the same faults, but needs handover rules, a switch and a new failure state. Nothing a person sees improves over the in-place design. Set aside by the owner on 11 December |
| **Keep the swap and patch it**: a stopped flag that `armTimer` honours, no marker clearing on a non-boot `start()`, load before stop | Keeps two schedulers alive during a reload and needs rules about who owns which marker. The in-place design removes the second scheduler instead. Rejected |
| **Restart the gateway on any `cron.*` change** | Simple, but it drops every socket for a settings edit. It also hits the in-process restart gap above during a run. Rejected |
| **Make `cron.store` switch live on the one scheduler** | Needs a second lock and a handover between two files, which brings back the swap problem. Rejected; the path changes at restart (FR-07) |

## Risks

| Risk | Mitigation |
| --- | --- |
| A job running when settings change finishes on the settings it started with, such as an old webhook token for that one event | Accepted. FR-06 reads the webhook at the finished event, so only an event already being handled uses the old value |
| A settings change waits behind a long manual forced run | Accepted and stated (see Not covered). The reload does not await `updateConfig`, so the config write is not blocked |
| Someone expects `cron.store` to switch live | The warning in FR-07, plus this spec. T-7 pins the behaviour |
| Reading the current config at each use costs more than reading a copy | These reads happen once per finished event and once per reaper sweep (throttled to 5 minutes), not per request. The isolated run already does the same (`server-cron.ts:75-79`) |

**Rollback.** Revert the slice PR. The file format and marker meaning do not change, so no data migration is needed in either direction. After a revert, the two faults return.

## Direction after slice 1

Each item below gets its own spec or revision before it is built.

- **In-process restart during a run.** Give the cron stop path a stopped flag that blocks re-arming, and decide whether shutdown waits for or fences a run in progress.
- **Unreadable schedule file.** Back off instead of re-arming at delay 0, and report the error through `cron.status`.
- **Forced-run timeout.** Apply the scheduled-run timeout to `cron.run`.
- **Delivery receipts per occurrence.** With crash recovery, so a crash mid-send does not resend a one-shot.
- **Cron as a plugin.** If and when that comes, it is where a Cordis slot would fit.

## Out of scope

Heartbeat changes. The `agents.list` heartbeat reload gap: an edit to a listed agent's heartbeat waits for a restart (`config-reload.ts:77`), and that stays a separate small spec. Everything under [Not covered](#not-covered-these-exist-today-and-stay-as-they-are). A file format change or migration. Cordis. Agent Builder's scheduler. Production data and production rollout.

## Open questions for the owner

Each has a pick; the slice is built on the pick unless the owner says otherwise.

| ID | Question | Pick |
| --- | --- | --- |
| **Q-1** | Should a `cron.store` change only take effect at the next restart, or should it restart the gateway itself? | **Next restart, with a warning.** An automatic restart drops every socket for a rare edit |
| **Q-2** | While schedules are off, should a manual "run now" (`cron.run`) still run the job? | **Yes, as today, with the warning.** It is an explicit action by a person |
| **Q-3** | Two existing tests assert the old swap: two instances in the reload e2e test, and a live `cron.store` switch in the #411 test. Is changing those two assertions acceptable within an "additive" slice? | **Yes.** They pin the swap that this slice removes, and every caller-facing test stays unedited |

## Assumptions

- `cron.*` settings change rarely in production. This is unmeasured; this spec does not read production.
- Hub and the agent tool do not depend on the schedule file path changing live. Hub was not read for this spec.

## Cited gateway files

`src/gateway/config-reload.ts`, `src/gateway/config-reload.test.ts`, `src/gateway/server.impl.ts`, `src/gateway/server.reload.e2e.test.ts`, `src/gateway/server.reload-cron-context.test.ts`, `src/gateway/server.cron.e2e.test.ts`, `src/gateway/server-core/server-reload-handlers.ts`, `src/gateway/server-core/server-cron.ts`, `src/gateway/server-core/server-close.ts`, `src/gateway/server-methods/cron.ts`, `src/platform/cron/service.ts`, `src/platform/cron/store.ts`, `src/platform/cron/service/ops.ts`, `src/platform/cron/service/timer.ts`, `src/platform/cron/service/store.ts`, `src/platform/cron/service/state.ts`, `src/platform/cron/service.prevents-duplicate-timers.test.ts`, `src/platform/cron/service.test-harness.ts`, `src/agents/tools/automation/cron-tool.ts`, `src/infra/heartbeat-runner.ts`, `src/infra/restart.ts`, `src/cli/gateway-cli/run-loop.ts`.
