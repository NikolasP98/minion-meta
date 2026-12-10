# Feature specification: Detect and replace a frozen gateway

**Feature branch** `spec/gateway-hang-detector` · **Created** 2026-12-09 · **Revised** 2026-12-10 (review rounds 1 and 2) · **Status** Draft for independent design review · **Parent** [spec 162](../162-cordis-gateway-pilot/spec.md), row "Later · Gateway hang detector"

## Problem

When the gateway's main event loop is blocked, the process stays alive but answers nothing. No RPC, socket message, timer or signal handler runs. The runtime sees a live process and leaves it in place. Spec 162 FR-07 sets a 30 s recovery target for a crashed gateway. It sets none for a frozen one.

This spec has two parts:

- **Part A** changes the deploy files. The runtime's HTTP health check detects the freeze, and the runtime replaces the container. Both designs need Part A.
- **Part B** is optional: a watchdog thread inside the gateway. It kills a frozen process sooner and leaves a record.

Part B is built only if the owner's recovery target needs it (owner questions 1 and 2). Either answer leaves the spec valid as written.

**Terms.**

- *Frozen*: the main event loop has not completed one turn for the freeze threshold.
- *Slow*: the loop still turns, but requests take a long time.
- *Answering again*: the new gateway answers an authenticated RPC. Spec 162 measures recovery to this point.
- *Watchdog thread*: a worker thread inside the gateway process, with its own event loop and V8 isolate.
- *State volume*: the gateway's `.minion` directory, shared by successive containers.

## As-is

Gateway links are pinned to `minion-ai` commit [`709e0ea84ca1`](https://github.com/NikolasP98/minion-ai/commit/709e0ea84ca1443c94ad3ea934efe51864268c98) (`DEV` on 9 Dec 2026). A *local experiment* is a throwaway script run on a workstation, against no gateway and no shared service.

| Fact | Evidence | Effect on a frozen gateway |
| --- | --- | --- |
| The production Swarm check is a `node -e` TCP connect to port 18789: interval 30 s, timeout 5 s, 3 retries, start period 120 s. It overrides the image's check. | [`deploy/swarm/stack.yml` L61–L70](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/stack.yml#L61-L70); the same stanza is at [L157–L166](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/stack.yml#L157-L166) | **Passes.** The kernel completes the handshake from the listen backlog. In a local experiment (Node 26), the loop was blocked for 8 s. A TCP probe connected, and an HTTP `GET /health` timed out. |
| The image check is `curl -sf http://127.0.0.1:18789/health`: interval 30 s, timeout 5 s, 3 retries, start period 30 s. | [`Dockerfile` L144–L145](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/Dockerfile#L144-L145) | Fails about **75–105 s** after the freeze. |
| `/health` is answered on the main loop. It returns 200 as soon as the port listens, with no readiness condition. The server switches to HTTPS when it has `tlsOptions`. | [`server-http.ts` L694–L709](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-core/server-http.ts#L694-L709), [L671–L677](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-core/server-http.ts#L671-L677) | A frozen loop fails the probe. That production serves plain HTTP is inferred, not verified: `slot-switch.sh` polls `http://127.0.0.1:<port>/health` ([`README.md` L123–L125](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/README.md#L123-L125)). FR-A3 adds a check before rollout. |
| Swarm settings: `restart_policy: any`, 10 s delay, 3 attempts per 2 min. Stop grace is 2 min. `replicas: 1` on one pinned node, with a host-mode port. The `default` tenant publishes port 18789, and `faces` publishes 18790. | [`stack.yml` L56–L83](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/stack.yml#L56-L83), [L153–L154](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/stack.yml#L153-L154) | Swarm would replace an unhealthy task, but the TCP check never reports one. |
| `deploy.sh` runs one `docker stack deploy` of the whole stack. Both tenants are in it. It also reapplies `current-image` and the runtime env files. | [`deploy.sh` L20–L30](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/deploy.sh#L20-L30) | A `stack.yml` change restarts both tenants together on the next `deploy.sh` run. That holds whoever runs it, and for whatever reason. |
| Slots: `prepare` clones the live slot's spec into the idle slot, including its health check and stop grace. `switch` and `rollback` only scale the two services and never re-clone. While any tenant is on slot b, `deploy.sh` must not run. | [`slot-switch.sh` L242–L252, L267–L293](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/slot-switch.sh#L242-L293); [`README.md` L138–L152](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/README.md#L138-L152) | A slot parked before Part A keeps the TCP check and the 2 min grace. A rollback to that slot silently reverts both. |
| Compose restarts a container that exits (`restart: unless-stopped`). It does nothing about an unhealthy one. | [`docker-compose.yml` L56–L57](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/docker-compose.yml#L56-L57) | A frozen Compose gateway is never replaced. |
| The Protopi dev gateway's compose file is owned by the host. It sets `init: true`, `restart: unless-stopped` and `network_mode: host`, and it does not override the health check or stop grace. | Read-only read of `/home/minion/dev/docker-compose.yml` on 10 Dec (lines 13–37, lifecycle keys only). CI does not copy it ([`deploy-production.yml` L328–L331](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/.github/workflows/deploy-production.yml#L328-L331)). | The image's HTTP check applies. A frozen dev gateway turns **unhealthy and keeps running**. |
| SIGTERM runs a JavaScript handler. The 12 s forced exit is a JavaScript timer. | [`run-loop.ts` L75–L86, L193–L198](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/cli/gateway-cli/run-loop.ts#L75-L86); [`server-owned-resources.ts` L5](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-core/server-owned-resources.ts#L5) | Neither runs on a frozen loop, so a runtime stop waits the full grace before SIGKILL. Spec 166 raises the shutdown ceiling to 35 s, with a 40 s Compose grace (gateway draft [#399](https://github.com/NikolasP98/minion-ai/pull/399)). |
| In Swarm, node is PID 1: the entrypoint chain `exec`s through `gosu`, with no init process. | [`gateway-entrypoint.sh` L60](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/gateway-entrypoint.sh#L60), [`docker/entrypoint.sh` L105–L109](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/docker/entrypoint.sh#L105-L109) | The kernel ignores a SIGKILL that a namespace's PID 1 sends to itself. In a local experiment in `node:22-bookworm`, a watchdog thread tried 14 times to kill PID 1, and the process survived. With `--init`, node was PID 7 and exited with code 137. |
| An event-loop delay monitor exists, and it only reports. Every 5 min it emits a `gateway.perf_snapshot` event (category `gateway`) that holds `eventLoopDelayMs.max`. Windows with no requests and a max under 100 ms are skipped. A stop never emits the partial window. | [`gateway-request-metrics.ts` L41, L164–L170, L213–L222](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/gateway-request-metrics.ts#L164-L170); started at [`server.impl.ts` L931](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server.impl.ts#L931) | A block that ended in a restart or a kill is missing from the data. |
| By default, `gateway` events are kept for 60 days. `reliability.perf` defaults to the last 24 h and returns at most 5000 rows, newest first. | [`hub-metrics-config.ts` L47–L53](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/hub-metrics-config.ts#L47-L53); [`reliability.ts` L275–L297](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-methods/reliability.ts#L275-L297); [`store.ts` L261–L264](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/events/store.ts#L261-L264) | 5000 rows cover about 17 days, so one read cannot cover the retained window. |
| The only ready signal fires when the port starts listening. Deferred initializers run after that signal: <ul><li>the event system, journal replay and synchronous retention cleanup ([`server.impl.ts` L1137–L1146](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server.impl.ts#L1137-L1146), [`emitter.ts` L262](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/events/emitter.ts#L262))</li><li>delivery recovery ([`server.impl.ts` L1472–L1488](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server.impl.ts#L1472-L1488))</li><li>channel start and turn recovery ([`server-startup.ts` L344–L362](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-core/server-startup.ts#L344-L362))</li><li>a network update check ([`server-post-listen-lifecycle.ts` L59–L73](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-core/server-post-listen-lifecycle.ts#L59-L73))</li></ul> | [`server-runtime-state.ts` L337](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-core/server-runtime-state.ts#L337). Initializers carry a `settled` flag. Only the shutdown drain reads it ([`server-owned-resources.ts` L618–L638](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-core/server-owned-resources.ts#L618-L638)). | Start-up blocks happen after `/health` already answers 200. |
| Local Whisper transcription blocks the loop for up to 120 s. | `spawnSync` with `timeout: 120_000` inside an `async` function ([`voice-transcription.ts` L160–L184](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/media/voice-transcription.ts#L160-L184)), used for provider `whisper-local` ([L94–L95](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/media/voice-transcription.ts#L94-L95)) | This legitimate block is longer than any useful threshold. |

**Nothing replaces a frozen gateway today.** In production, the TCP check detects nothing. Where the image's HTTP check applies, as on Protopi, it marks the gateway unhealthy. Compose does not act on that status.

## Prerequisites

Parts A and B both end in SIGKILL. Under the current code, every kill behaves like a crash, as spec 162 decided. Each chat with a turn in flight gets an apology, at most twice in total. Nothing is replayed or resent.

**P1 · Delivery leases survive a container change.** Owner: the crash-recovery work (spec 162 slice 3). Spec 162 FR-07 does not name this item. It is tracked on the crash-recovery work. That worker has the finding, with the instruction to show it with one container kill and to fix lease ownership inside that slice. This spec does not design the fix.

The finding:

- **A dead owner's lease looks live.** Lease staleness is tested with `process.kill(pid, 0)` ([`delivery-queue-files.ts` L140–L147, L211–L215](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/infra/outbound/delivery-queue-files.ts#L140-L147)). The entrypoint chain is all `exec`, so node starts with the same PID in every container. A local experiment gave PID 1 on every run without init and PID 7 on every run with `--init`.
- **Recovery skips that entry.** It counts the entry as failed, so the entry never becomes `uncertain` ([`delivery-queue-recovery.ts` L113–L119](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/infra/outbound/delivery-queue-recovery.ts#L113-L119)).
- **A kill during acquisition leaves the `.acquire` gate.** By design, the gate is never reclaimed automatically ([`delivery-queue-files.ts` L157–L186](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/infra/outbound/delivery-queue-files.ts#L157-L186)).
- **The start-up window stalls later boots.** The recovery lease is held for up to 60 s after start-up ([`delivery-queue-recovery.ts` L70–L76](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/infra/outbound/delivery-queue-recovery.ts#L70-L76)). A kill in that window stalls recovery on every later boot.

The failure is closed: nothing is sent twice, but deliveries stall. A crash has the same effect today.

**P2 · No known legitimate block reaches the kill window.** Owner: this slice. It has two parts.

- **P2a · Local Whisper moves off the main loop.** This is a separate, small gateway pull request, merged before the Part A pull request. In `transcribeViaLocal`, replace `spawnSync` with the asynchronous `execFile` from `node:child_process`. Keep these unchanged: the argument array, the 120 s timeout with a kill on timeout, `stdout` only, and the result and error handling. The function is already `async`, so its callers do not change. Proof is a focused vitest. A fake `whisper` binary sleeps for 2 s, and a 100 ms main-loop timer fires at least 10 times while it runs. A second fake binary outlives the timeout and yields `undefined`, with the existing warning.
- **P2b · Blocker list.** Grep for `spawnSync`, `execSync`, `execFileSync` and other `*Sync` process or I/O calls reachable from gateway runtime paths. Record each call's bound. Any call that can block for 20 s or more is moved off the loop before the Part A pull request merges. The list is committed with the P2a pull request. Known so far:
  - `restart.ts` is bounded at 2 s ([`restart.ts` L14](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/infra/restart.ts#L14)).
  - The calls in `os-summary.ts` and `system-presence.ts` run only on macOS.
  - `cli-credentials.ts`, `chrome.executables.ts` and `shell-env.ts` are still to be classified.

**P3 · Blocks from production data.** The coordinator has asked the owner for a read-only production read. The read covers each production gateway's `gateway.perf_snapshot` events, through `reliability.perf`.

- **Paged reads.** Use consecutive `since`/`until` windows of 7 days over the full retained range, 60 days unless configured otherwise. If a window returns 5000 rows, halve it and read again.
- **Boot-window read (a Part A gate).** For each boot, read the snapshots in the first 10 min after it. Take the boot times from Swarm task history (`docker service ps`, read-only). Part A does not merge while any boot window shows an `eventLoopDelayMs.max` of 20 s or more, unless P2 has removed its cause. The start period does not protect these blocks (FR-A1).
- **Steady state.** Any block of 20 s or more, at any time, joins the P2b list.
- **Part B threshold.** It is the larger of 30 s and twice the longest block observed. Blocks that P2 removed are excluded.
- **The gap.** A block that ended in a restart or a kill is missing, because the partial window is never emitted. The read is therefore a lower bound. It also cannot show the block that ended the last boot.

### Ship rule

**The Part A pull request that changes `stack.yml` is not merged until P1 and P2 are closed and the P3 boot-window read passes.** A merged `stack.yml` goes live on the next `deploy.sh` run, so "merged but not yet applied" is not a safe state. There is no waiver. Planning, the fixture and the proof (SC-A) may proceed before then.

## Part A · The runtime replaces a frozen gateway

**FR-A1 · HTTP health check in Swarm.** In `deploy/swarm/stack.yml`, replace the TCP test in both gateway services with:

```yaml
healthcheck:
  test: ["CMD", "curl", "-fsS", "-m", "4", "-o", "/dev/null", "http://127.0.0.1:18789/health"]
  interval: 10s
  timeout: 5s
  start_period: 120s
  retries: 3
```

`curl` is in the image already, because the image's own check uses it. A `node -e` probe would pay a node cold start every 10 s, out of a 4 s budget. Docker runs the next probe 10 s after the previous one ends. Three failing probes therefore take about **32–42 s** from the freeze to `unhealthy`.

The **start period protects only until the first 200.** `/health` answers 200 as soon as the port listens. Once any probe succeeds, Docker counts every later failure, inside the start period or not (documented Docker behaviour, not run here). A block of 32 s or more after the first 200 is killed at boot as well. That is why the P3 boot-window read is a gate.

Keep an explicit override rather than deleting the stanza. Docker inherits health-check fields one by one, so a deleted field would fall back to the image's 30 s interval and 30 s start period. Do not change `Dockerfile`, the repository `docker-compose.yml` or Protopi's compose file.

**FR-A2 · Stop grace of 40 s in Swarm.** Cut `stop_grace_period` from 2 min to 40 s in both services. That matches the Compose value in gateway #399 and covers spec 166's 35 s WhatsApp shutdown ceiling. A frozen gateway waits the whole grace.

**FR-A3 · Production rollout runbook.** The owner runs this, or someone the owner names. It runs only on the owner's explicit approval, given at that time. No agent runs it on its own. Run it on the Swarm host from `deploy/swarm/`.

1. **Preconditions.**
   - The ship rule holds, and the Part A pull request is merged and checked out on the host.
   - `sudo ./slot-switch.sh status` shows every tenant active on slot a. If any tenant is on slot b, stop: fold back first, as [`README.md` L146–L152](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/README.md#L146-L152) describes.
   - `current-image` equals the image both slot-a services run, and the runtime env files match the secrets in use. Then `deploy.sh` changes only the health check and the grace.
   - The time suits both tenants. `deploy.sh` restarts both together, `default` and `faces`.
2. **Plain-HTTP pre-flight.** Run `curl -fsS -m 4 http://127.0.0.1:18789/health` and `curl -fsS -m 4 http://127.0.0.1:18790/health` on the host. Both must print a 200 JSON body. If either fails, or the server speaks TLS, stop: FR-A1's probe would mark a healthy gateway unhealthy.
3. **Record the before state.** For each of the four services (`minion_gateway-default`, `minion_gateway-faces`, and each one's `-b` slot if it exists), run `docker service inspect --format '{{json .Spec.TaskTemplate.ContainerSpec.Healthcheck}} {{.Spec.TaskTemplate.ContainerSpec.StopGracePeriod}}'`. Note each `-b` slot's image from `status`.
4. **Apply.** Run `sudo ./deploy.sh`. Wait until both slot-a services report a healthy running task (`docker service ps`), and both pre-flight URLs answer 200.
5. **Re-prepare parked slots.** For each tenant with a `-b` service, run `sudo ./slot-switch.sh prepare <tenant> <that slot's current image>`. The parked slot then clones the new check and grace. The rollback target keeps its image.
6. **Check all slots.** Repeat step 3. All four services must show the FR-A1 test, interval, timeout, start period and retries, and a 40 s grace (`40000000000` ns).
7. **Undo.**
   - Restore the previous `stack.yml`, for example with `git revert` of the Part A commit on the host checkout.
   - Run steps 1 to 6 again with the old values expected.
   - A `slot-switch.sh rollback` is not an undo of this change. It only swaps images, and after step 5 both slots carry the new check.

**Consequences the owner accepts with Part A** (owner question 3):

- **Slow is treated as frozen.** Swarm replaces any gateway that misses three consecutive probes, about 32–42 s without an answer, even if its loop still turns.
- **Start-up blocks.** Any start-up block of 32 s or more after the first 200 is killed. The P3 boot-window read and P2 keep known causes out.
- **Record.** Only the runtime records the event: Swarm task history and `docker inspect`. The task-history wording for an unhealthy kill was not verified. There is no in-gateway record.
- **Compose.** Unchanged. Protopi turns unhealthy and keeps running.

## Part B · Watchdog thread (add-on)

Part B is built only if the owner's answer to question 1 or 2 needs it. It requires P1–P3 and Part A. Part A stays in place as the backstop for a whole-process stop.

**FR-B1 · Count ticks, not time.**

- The main thread increments a shared counter from a timer with tick length *T* (1 s in production).
- The watchdog thread wakes every *T* and counts its own consecutive wake-ups with no advance.
- It measures its own lateness with the monotonic clock, `performance.now()` in the worker. It never compares wall-clock times.
- If a wake-up arrives more than 3 *T* late, the process was paused (`docker pause`, SIGSTOP, a VM stall), so the watchdog resets the count.
- The gateway is frozen when the count reaches the threshold, in ticks.
- *T* and the threshold are injectable, so the fixture runs at millisecond scale.

**FR-B2 · Arm, disarm, re-arm.**

- **Arm** when every initializer registered at boot has settled. Before arming, the thread must report a first tick within 5 *T*. If it does not, the gateway logs this and runs unarmed.
- **Arming deadline.** If the watchdog is not armed 5 min after ready, the gateway logs at error level. It emits `gateway.hang.unarmed` with the names of the initializers not yet settled, and stays unarmed. Part A still covers it.
- **Disarm** when shutdown starts.
- **Re-arm** on each in-process restart iteration ([`run-loop.ts` L242–L255](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/cli/gateway-cli/run-loop.ts#L242-L255)).
- **Build entry.** The worker file must be a build entry, as `session-worker-entry.js` is ([`session-worker-host.ts` L48–L51](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/sessions/session-worker-host.ts#L48-L51)).
- **Logging.** The thread logs with `fs.writeSync(2, …)`, because worker `console` output passes through the main thread.

**FR-B3 · Modes and supervision.**

- `MINION_HANG_WATCHDOG` is `off`, `record` or `kill`. The default is `off`. A host, CLI or debugging run with nothing to restart it is never killed.
- Only `stack.yml` sets `kill`. Protopi's compose file also sets it if the owner wants that.
- **Inspector.** If the inspector is enabled at arm time, the watchdog does not arm. That covers `inspector.url()` returning a URL, or `--inspect*` in `process.execArgv` or `NODE_OPTIONS`. The gateway logs that it is unarmed.
- **Repeat kills.** The effective mode is `record` while less than 10 min have passed since the last kill. The time comes from the hang state file (FR-B5), by wall clock. A last-kill time in the future counts as now. When the 10 min pass in a running, armed process, the watchdog switches itself to `kill` and logs the change. Swarm's cap of 3 restarts per 2 min therefore cannot turn a repeated false kill into a stopped service.

**FR-B4 · Kill as a crash.** At the threshold, the watchdog writes its record (FR-B5) within a 1 s limit, then sends SIGKILL to the process. The process exits with code 137, the runtime restarts it, and recovery follows the crash path. Node must not be PID 1, so add `init: true` to both Swarm services, as Compose already has it. A Swarm replica trial confirms that `docker stack deploy` honours `init: true` on the engine in use.

**FR-B5 · Hang journal and hang state.**

- **Two files.** Both are separate from the crash-recovery slice's `crash-journal.jsonl` and its writer, which stay untouched.
- **`<stateDir>/hang-state.json`** holds `lastKillAt` only. It is written atomically (temporary file, then rename) before the kill. Replay never reads or consumes it.
- **`<stateDir>/hang-journal.jsonl`** gets one JSON line per record, written with a single append.
- **Fields:**
  - `event`: `gateway.hang.killed` or `gateway.hang.observed`
  - `severity`: `error` for a kill, `warning` in record mode
  - frozen ticks, threshold and mode
  - PID, container hostname and timestamp
  - no message content, token or path
- **Size cap.** The file is capped at 64 KB. At the cap, `observed` lines are dropped. A `killed` line is always written, because there is at most one per process.
- **Replay.** On boot, once the event system is ready, the file is renamed before it is read, and each line is emitted as a normal event. Lines appended during replay go to a fresh file and are not lost.
- **Why not the crash replay.** The current crash replay reads the file, then truncates it ([`crash-journal.ts` L85, L97](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/events/crash-journal.ts#L85)). It forces `crash`/`critical` ([`emitter.ts` L229–L231](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/events/emitter.ts#L229-L231)). It inserts without a broadcast: only `emitEvent` broadcasts ([`emitter.ts` L131–L137](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/events/emitter.ts#L131-L137)). FR-B5 avoids all three.
- A record-mode entry shows after the next boot, not live.

**False-positive example.** A gateway configured with `whisper-local` transcribes a long voice note. Today `spawnSync` blocks the loop for up to 120 s. Part A kills that working gateway at 32–42 s, and Part B at a 30 s threshold would kill it sooner. P2a removes the block before either part can kill.

## How the designs compare

These are estimates from configuration, not measurements. Swarm adds a 10 s restart delay. *Boot* is the new container's time from start to answering again. It is not measured yet, and SC-A measures it.

| Design | Gateway code | Freeze to SIGKILL (Swarm) | New container starts (Swarm) | Answering again (Swarm) | Dev gateway (Compose) | In-gateway record | Whole-process stop |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Today (TCP check, 2 min grace) | — | never | never | never | marked unhealthy | no | not detected |
| **A** · HTTP check 10/5/3, 40 s grace | none in the Part A pull request. Prerequisite: the separate P2a pull request | about 72–82 s | about 82–92 s | about 82–92 s + boot | marked unhealthy, not replaced | no | replaced |
| **A + B** · watchdog at 30 s | thread, mode, journal, state file | about 30–31 s | about 41–42 s | about 41–42 s + boot | replaced (with `kill` set there) | yes | replaced by A |
| C · probe script kills node after N failures | image script only | about 32–42 s | about 42–52 s | about 42–52 s + boot | replaced | no | replaced |

Option C is a variant, not a proposal:

- **How it works.** A health-check script counts its own failures and kills node. That needs `init: true`, and it needs failure state kept between probes.
- **What it gives.** It heals Compose without gateway code. Like Part A, it treats slow as frozen.
- **When to consider it.** Only if the owner wants the dev gateway to heal itself but rejects gateway code.

## Safe replacement

These guarantees are the same after any SIGKILL, whether it comes from Part A's runtime, from Part B or from a crash.

| In progress | What today's code guarantees | What is missing |
| --- | --- | --- |
| A queued outbound message | An in-flight entry is kept for an operator to resolve, and it is never resent ([`delivery-queue-recovery.ts` L60](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/infra/outbound/delivery-queue-recovery.ts#L60)). | **P1:** in a container, the entry is skipped instead of becoming `uncertain`. Direct adapter sends have no queue record, such as the apology below ([`in-flight-turns/recovery.ts` L62–L68](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/agents/in-flight-turns/recovery.ts#L62-L68)). |
| An agent turn that opted in | A row is recorded before the first model call ([`run.ts` L528–L530](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/agents/pi-embedded-runner/run.ts#L528-L530)); probe and heartbeat runs are excluded. On the next boot, the chat gets an apology, and the turn is never replayed. The apology is sent at most twice in total ([`recovery.ts` L103–L112](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/agents/in-flight-turns/recovery.ts#L103-L112)). | A partly delivered reply stays partial. |
| An inbound message | — | Inbound dedupe is in memory only ([`web/inbound/dedupe.ts` L3–L9](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/web/inbound/dedupe.ts#L3-L9)). Two things were not traced: whether a channel redelivers after a restart, and whether the message is then handled twice. A crash has the same gap. |
| WhatsApp credential writes | SQLite with `synchronous = FULL` ([`sqlite-auth-state.ts` L56](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/web/sqlite-auth-state.ts#L56)). A kill leaves the last committed transaction. | The writer lease is in memory ([`auth-slot.ts` L13](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/channels/whatsapp/auth-slot.ts#L13)). The gateway lock is in the container's `/tmp` ([`paths.ts` L266–L271](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/config/paths.ts#L266-L271)). A single writer therefore rests on the runtime: Swarm runs one replica on one pinned node, and Compose restarts the same named container. SC-A asserts that the new container starts only after the old one has exited. |

If a thread is in uninterruptible disk wait, the process cannot exit until that I/O returns. Neither part can change that.

## Proof without a real host

All proof uses synthetic orgs, fake channel sockets, fixture state directories and local images only. It uses no netcup, Protopi, hub database, WhatsApp number or message send. The shipped gateway gets no freeze RPC.

**SC-A · Part A on a local single-node Swarm.** It uses a reduced stack, because the real `stack.yml` cannot run off the host. Its entrypoint needs a digest-pinned `MINION_IMAGE_REF` and the runtime secret ([`gateway-entrypoint.sh` L10–L20](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/gateway-entrypoint.sh#L10-L20)). The stack also needs host binds, a node label, an external network and volumes ([`stack.yml` L44–L50](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/stack.yml#L44-L50), [L194–L224](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/stack.yml#L194-L224)).

- **Static check.** A focused test in the Part A pull request parses `stack.yml`. It asserts that both gateway services have the fixture's health check (test, interval, timeout, start period, retries) and its `stop_grace_period`, field for field. The shipped text is then what the fixture ran.
- **Fixture service.** A small HTTP server with a busy loop triggered by a file, under the FR-A1/FR-A2 health check and grace.
- **Fixture runs.** Run 3 freezes and 1 SIGSTOP. Every run must pass:
  - the container is replaced;
  - the new container's `StartedAt` is after the old one's `FinishedAt`;
  - the times from freeze to `unhealthy`, to SIGKILL and to new `StartedAt` are recorded;
  - the time from freeze until the new fixture answers `/health` is **at most 100 s**.
- **Real image.** Run the gateway image once with a synthetic token:
  - measure boot as container start to the first answered authenticated RPC;
  - check that the gateway reaches `healthy`;
  - send SIGSTOP, then check that it is replaced and answers again within 100 s + the measured boot.

**SC-B · Part B, unit level.** Run a child-process fixture with *T* and the threshold at millisecond scale. Each case passes 3 trials:

- a freeze past the threshold kills, writes one `killed` line and updates `hang-state.json`;
- a block below the threshold does nothing;
- SIGSTOP for longer than the threshold, then SIGCONT, does not kill;
- a block before arming, or after shutdown starts, does nothing;
- an initializer that never settles produces `gateway.hang.unarmed` at the deadline, and no kill;
- with the inspector enabled, the watchdog does not arm;
- **two boots later:** after a kill at time *K*, boot 1 and then boot 2 within 10 min both run in `record`. A running process switches to `kill` at *K* + 10 min. A boot after *K* + 10 min starts in `kill`;
- a full journal drops `observed` lines and keeps a `killed` line;
- a line appended during replay survives.

**SC-B2 · Part B in the image.** Run one container trial in the gateway image with `init: true`: it exits with code 137, then restarts. One trial without init shows that the kill fails.

These times do not change spec 162's 30 s gate, which covers crashes only.

## Order of work

1. **Prerequisites.**
   - P2a (Whisper pull request) and P2b (blocker list): this slice.
   - P1: the crash-recovery work.
   - P3 read: the owner, already asked.
2. **Part A pull request.** Planning, the fixture, the static check and SC-A may start now. Merge follows the [ship rule](#ship-rule).
3. **FR-A3 rollout.** It runs on the owner's explicit approval at that time.
4. **Part B.** It is built only if owner question 1 or 2 needs it, after Part A is live, and with its threshold taken from P3.

## What it does not do

- It does not recover a gateway that never finishes starting. It does not keep restarting after Swarm's 3-attempt cap, and it raises no alert when Swarm gives up.
- It does not detect a slow gateway as such, a stuck channel socket, or a stuck turn while the loop still turns.
- It does not capture the frozen thread's JavaScript stack.
- It does not add a state-volume lock or a Docker-socket actor.
- It does not change spec 162's 30 s crash gate or resolve `uncertain` deliveries automatically.

## Owner questions

1. **Recovery target for a frozen production gateway, measured to answering again.** Pick: **Part A's figure: about 82–92 s plus boot, which SC-A measures.** It needs no gateway code, and it also covers a stopped process. Part B is worth its code only if the target is under about 45 s plus boot.
2. **Must the dev gateway on Compose replace itself?** Pick: **no.** It is a live home server running the pilot. Its unhealthy status is visible, and replacement would need Part B or option C.
3. **Is a gateway that answers no probe for about 32–42 s replaced, even if it is only slow?** Pick: **yes, once P2 holds and the P3 boot-window read passes.** A gateway that is silent that long already fails every client.

## Not verified

- That Swarm waits for an unhealthy task to stop before it starts the replacement (SC-A checks this).
- That Docker counts failures inside the start period after the first success. This is documented behaviour, not run here (SC-A).
- The exact Swarm task-history wording for an unhealthy kill.
- That `docker stack deploy` honours `init: true` (SC-B2).
- Production event retention. The 60-day default applies unless configured otherwise.
- That production serves plain HTTP on 18789 and 18790 (FR-A3 step 2).
- Boot time to answering again (SC-A).
- Inbound redelivery after a restart.
- Protopi's compose file, which was read for lifecycle keys only.
