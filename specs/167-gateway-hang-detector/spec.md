# Feature specification: Detect and replace a frozen gateway

**Feature branch** `spec/gateway-hang-detector` · **Created** 2026-12-09 · **Revised** 2026-12-10 (review round 1) · **Status** Draft for independent design review · **Parent** [spec 162](../162-cordis-gateway-pilot/spec.md), row "Later · Gateway hang detector"

## Problem

When the gateway's main event loop is blocked, the process stays alive but answers nothing. No RPC, socket message, timer or signal handler runs. The runtime sees a live process and leaves it in place. Spec 162 FR-07 sets a 30 s recovery target for a crashed gateway only and sets none for a frozen one.

This spec has two parts. **Part A** is a deploy-file change: the runtime's HTTP health check detects the freeze and the runtime replaces the container. Both designs need Part A. **Part B** is an optional watchdog thread inside the gateway that kills a frozen process sooner and leaves a record. Whether Part B is built depends on the owner's recovery target (owner questions 1 and 2). The spec is written so that either answer needs no rewrite.

**Terms.** *Frozen* means the main event loop has not completed one turn for the freeze threshold. *Slow* means the loop still turns but requests take long. The *watchdog thread* is a worker thread inside the gateway process, with its own event loop and V8 isolate. The *state volume* is the gateway's `.minion` directory, shared by successive containers.

## As-is

Gateway links are pinned to `minion-ai` commit [`709e0ea84ca1`](https://github.com/NikolasP98/minion-ai/commit/709e0ea84ca1443c94ad3ea934efe51864268c98) (`DEV` on 9 Dec 2026). A *local experiment* is a throwaway script run on a workstation, against no gateway and no shared service.

| Fact | Evidence | Effect on a frozen gateway |
| --- | --- | --- |
| The production Swarm check is a TCP connect to port 18789, overriding the image's check. It was added on 13 July. `/health` returned a 503 until 16 July. | [`deploy/swarm/stack.yml` L61–L70](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/stack.yml#L61-L70), same at [L157–L166](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/stack.yml#L157-L166); commits `4b3f698df97` (13 Jul) and `4a78fb9b66d` "real /health endpoint" (16 Jul) | **Passes.** The kernel completes the handshake from the listen backlog. Local experiment (Node 26): with the loop blocked for 8 s, a TCP probe connected and an HTTP `GET /health` timed out. |
| The image check is HTTP `GET /health`: 30 s interval, 5 s timeout, 3 retries, 30 s start period. | [`Dockerfile` L144–L145](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/Dockerfile#L144-L145); `/health` is answered on the main loop ([`server-http.ts` L694](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-core/server-http.ts#L694)) | Fails about **75–105 s** after the freeze. Production serves plain HTTP on the port: `slot-switch.sh` already polls `http://127.0.0.1:<port>/health` ([`deploy/swarm/README.md` L123–L125](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/README.md#L123-L125)). |
| Swarm: `restart_policy: any`, 10 s delay, 3 attempts per 2 min window. Stop grace 2 min. `replicas: 1` on one pinned node with a host-mode port. | [`stack.yml` L56–L83](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/stack.yml#L56-L83) | Swarm would replace an unhealthy task, but the TCP check never reports one. |
| Compose restarts a container that exits (`restart: unless-stopped`) and takes no action on an unhealthy one. | [`docker-compose.yml` L56–L57](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/docker-compose.yml#L56-L57) | A frozen Compose gateway is never replaced. |
| The Protopi dev gateway's host-owned compose file sets `init: true`, `restart: unless-stopped` and `network_mode: host`. It has no health-check or stop-grace override. | Read-only read of `/home/minion/dev/docker-compose.yml` on 10 Dec (lines 13–37, lifecycle keys only). CI does not copy it ([`deploy-production.yml` L328–L331](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/.github/workflows/deploy-production.yml#L328-L331)). | The image's HTTP check applies, so a frozen dev gateway turns **unhealthy and stays running**. Docker's default 10 s stop grace applies. |
| SIGTERM runs a JavaScript handler, and the 12 s forced exit is a JavaScript timer. | [`run-loop.ts` L75–L86, L193–L198](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/cli/gateway-cli/run-loop.ts#L75-L86); [`server-owned-resources.ts` L5](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-core/server-owned-resources.ts#L5) | Neither runs on a frozen loop. A runtime stop waits the full grace before SIGKILL. A healthy gateway exits within about 12 s today. Spec 166 raises that to a 35 s ceiling with a 40 s Compose grace (gateway draft [#399](https://github.com/NikolasP98/minion-ai/pull/399)). |
| In Swarm, node is PID 1: the entrypoint chain `exec`s through `gosu` with no init. | [`gateway-entrypoint.sh` L60](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/gateway-entrypoint.sh#L60), [`docker/entrypoint.sh` L105–L109](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/docker/entrypoint.sh#L105-L109) | The kernel ignores a SIGKILL that a namespace's PID 1 sends itself. Local experiment in `node:22-bookworm`: a watchdog thread made 14 kill attempts at PID 1 and the process survived. With `--init`, node was PID 7 and exited 137. |
| An event-loop delay monitor exists. It reports only. | [`gateway-request-metrics.ts` L27, L150–L156, L189](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/gateway-request-metrics.ts#L189), started at [`server.impl.ts` L931](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server.impl.ts#L931). Each 5-minute `gateway.perf_snapshot` event holds `eventLoopDelayMs.max`. `reliability.perf` serves it ([`reliability.ts` L275–L308](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-methods/reliability.ts#L275-L308)). Event retention defaults to 30 days ([`store.ts` L519](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/events/store.ts#L519)). | The longest real block per window is already recorded. Idle windows with max below 100 ms are skipped. |
| The only ready signal fires when the port starts listening. Deferred initializers run after it. | [`server-runtime-state.ts` L337](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-core/server-runtime-state.ts#L337); event system, journal replay and synchronous retention cleanup ([`server.impl.ts` L1137–L1146](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server.impl.ts#L1137-L1146), [`emitter.ts` L262](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/events/emitter.ts#L262)); delivery recovery ([`server.impl.ts` L1472–L1488](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server.impl.ts#L1472-L1488)); turn recovery ([`server-startup.ts` L360](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-core/server-startup.ts#L360)). Initializer slots carry a `settled` flag ([`server-owned-resources.ts` L459–L545](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-core/server-owned-resources.ts#L459-L545)). | Start-up blocks happen after "ready". |
| Local Whisper transcription blocks the loop for up to 120 s. | `spawnSync` with `timeout: 120_000` ([`voice-transcription.ts` L180–L184](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/media/voice-transcription.ts#L180-L184)), reached for provider `whisper-local` ([L94–L95](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/media/voice-transcription.ts#L94-L95)). | A legitimate block longer than any useful threshold. Whether any gateway is configured with `whisper-local` was not checked. |
| An external poller may exist. | The Paperclip plugin `minion.gateway-monitor` polls `/health`. Its source is not committed. Whether it still runs was not checked. | It may report a freeze. It replaces nothing. Nothing in this spec depends on it. |

**Correction to the earlier review.** Production detects nothing, and Compose replaces nothing. The image's HTTP check would detect a freeze wherever the image check applies, such as Protopi. **Nothing replaces a frozen gateway today.**

## Prerequisites for any automatic kill

Parts A and B both end in SIGKILL. Neither ships its kill until these hold.

**P1 · Delivery leases survive a container change.** Lease staleness is tested with `process.kill(pid, 0)` ([`delivery-queue-files.ts` L140–L147, L211–L215](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/infra/outbound/delivery-queue-files.ts#L140-L147)). The entrypoint chain is all `exec`, so node starts with the same PID in every container. Local experiment: PID 1 on every run without init, 7 on every run with `--init`. A dead owner's lease therefore looks live to its replacement. Recovery counts that entry as failed and skips it, so it never becomes `uncertain` ([`delivery-queue-recovery.ts` L113–L119](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/infra/outbound/delivery-queue-recovery.ts#L113-L119)). A kill during acquisition leaves the `.acquire` gate. By design, it is never reclaimed automatically ([`delivery-queue-files.ts` L157–L186](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/infra/outbound/delivery-queue-files.ts#L157-L186)). The recovery lease is held for up to 60 s after start-up ([`delivery-queue-recovery.ts` L70–L76](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/infra/outbound/delivery-queue-recovery.ts#L70-L76)), so a kill in that window stalls recovery on every later boot. This fails closed: nothing is sent twice, but deliveries stall. A crash has the same effect today. The crash-recovery slice (spec 162 slice 3) owns this code and already has the finding. This spec does not design the fix.

**P2 · No known legitimate block exceeds the kill threshold.** Build the blocker list from a grep for `spawnSync`, `execSync`, `execFileSync` and other `*Sync` I/O reachable from gateway runtime paths. Record each one's bound. Known so far: local Whisper, up to 120 s (make it asynchronous, or confirm no gateway uses `whisper-local`). `restart.ts` is bounded at 2 s ([`restart.ts` L14](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/infra/restart.ts#L14)). The calls in `os-summary.ts` and `system-presence.ts` run only on macOS.

**P3 · Threshold from data.** Read `eventLoopDelayMs.max` from the retained `gateway.perf_snapshot` events of each production gateway with `reliability.perf`, read-only (owner question 5). Part B's threshold is the larger of 30 s and twice the longest observed block, excluding blockers removed under P2. The same data shows whether Part A's 35–45 s window can kill a working gateway. No record-only phase is needed unless the data is missing.

## Part A · The runtime replaces a frozen gateway

**FR-A1 · HTTP health check in Swarm.** In `deploy/swarm/stack.yml`, for both gateway services, replace the TCP test with an HTTP `GET http://127.0.0.1:18789/health` that fails on a non-200 response or after 4 s. Use interval 10 s, timeout 5 s, retries 3, and keep the 120 s start period. Keep an explicit override rather than deleting it: the image's 30 s start period is too short for a production boot, and its 30 s interval doubles detection time. Do not change `Dockerfile`, the repository `docker-compose.yml` or Protopi's compose file.

**FR-A2 · Stop grace of 40 s in Swarm.** Cut `stop_grace_period` from 2 min to 40 s. That matches the Compose value in gateway #399 and covers spec 166's 35 s WhatsApp shutdown ceiling. A healthy gateway does not need longer. A frozen one waits the whole grace.

**FR-A3 · Apply it with `deploy.sh`.** The update controller does not apply `stack.yml` changes; `deploy.sh` reconciles it ([`README.md` L83–L84](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/README.md#L83-L84)). `slot-switch.sh prepare` clones the live slot's health check and grace ([`slot-switch.sh` L242–L252](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/slot-switch.sh#L242-L252)), so the parked slot picks the change up at its next `prepare`. The update controller waits for `healthy` ([`update-controller.sh` L165](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/update-controller.sh#L165)). From then on, `healthy` means `/health` answered, not just that the port is open.

**Consequences the owner accepts with Part A** (owner question 3):

- **Slow is treated as frozen.** Swarm kills any gateway that misses three consecutive probes, about 35–45 s without an answer, even if its loop still turns. This holds whatever Part B's mode is.
- **Local Whisper.** A 120 s `whisper-local` transcription would be killed (P2).
- **Start-up blocks.** A start-up block that outlasts the start period and three probes is killed too. P3's data shows whether boots come close.
- **Record.** Only the runtime records the event: Swarm task history and `docker inspect`. The task-history wording for an unhealthy kill was not verified. No in-gateway record.
- **Compose.** Unchanged. Protopi turns unhealthy and keeps running.

## Part B · Watchdog thread (add-on)

Build Part B only if the owner's answers to questions 1 or 2 need it. It requires P1–P3 and Part A, which stays as the backstop for a whole-process stop.

**FR-B1 · Count ticks, not time.** The main thread increments a shared counter from a 1 s timer. The watchdog thread ticks every 1 s and counts its own consecutive ticks with no advance. It never compares wall-clock times. If its own tick arrives more than 3 s late, the process was paused (`docker pause`, SIGSTOP, a VM stall): reset the count. The gateway is frozen when the count reaches the threshold in ticks.

**FR-B2 · Arm, disarm, re-arm.** Arm when every initializer registered at boot has settled. Disarm when shutdown starts. Re-arm on each in-process restart iteration ([`run-loop.ts` L242–L255](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/cli/gateway-cli/run-loop.ts#L242-L255)). Start-up and shutdown blocks never count. Before arming, the gateway must confirm the thread runs: it reports a first tick within 5 s, or the gateway logs and runs unarmed. The worker file must be a build entry, as `session-worker-entry.js` is ([`session-worker-host.ts` L48–L51](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/sessions/session-worker-host.ts#L48-L51)). The thread logs with `fs.writeSync(2, …)`. Worker `console` output passes through the main thread.

**FR-B3 · Modes and supervision.** `MINION_HANG_WATCHDOG` is `off`, `record` or `kill`. The default is `off`, so a host, CLI or debugging run with nothing to restart it is never killed. Only `stack.yml`, and Protopi's compose file if the owner wants it, set `kill`. Never kill while an inspector session is attached. **Repeat kills:** if the hang journal shows a kill in the last 10 min, boot in `record` and say so. Swarm's cap of 3 restarts per 2 min then cannot turn a repeated false kill into a stopped service.

**FR-B4 · Kill as a crash.** At the threshold, append the record (FR-B5) with a 1 s limit, then send SIGKILL to the process. The process exits 137, the runtime restarts it, and recovery follows the crash path. Node must not be PID 1: add `init: true` to both Swarm services, as Compose already has. A Swarm replica trial confirms that `docker stack deploy` honours it on the engine in use.

**FR-B5 · Hang journal.** Write one JSON line per record with a single append to `<stateDir>/hang-journal.jsonl`. This is a separate file, so the crash-recovery slice's `crash-journal.jsonl` and its writer stay untouched. Fields: `event` (`gateway.hang.killed` or `gateway.hang.observed`), `severity` (`error` for a kill, `warning` for record mode), frozen ticks, threshold, mode, PID, container hostname and timestamp. No message content, token or path. Cap the file at 64 KB. On boot, once the event system is ready, rename the file before reading it and emit each line as a normal event. Lines appended during replay go to a fresh file and are not lost. The current crash replay reads, then truncates ([`crash-journal.ts` L85, L97](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/events/crash-journal.ts#L85)), forces `crash`/`critical` ([`emitter.ts` L229–L231](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/events/emitter.ts#L229-L231)), and inserts without a broadcast (only `emitEvent` broadcasts, [`emitter.ts` L131–L137](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/events/emitter.ts#L131-L137)). FR-B5 avoids all three. A record-mode entry shows after the next boot, not live.

**False-positive example.** A gateway configured with `whisper-local` transcribes a long voice note. `spawnSync` blocks the loop for up to 120 s. At a 30 s threshold, Part B kills a working gateway mid-transcription. Part A kills it at 35–45 s too. P2 prevents it: transcription moves off the loop, or `whisper-local` is confirmed unused, before either part kills.

## How the designs compare

Estimates from configuration, not measurements. Swarm adds the 10 s restart delay.

| Design | Gateway code | Freeze to SIGKILL (Swarm) | New container starts (Swarm) | Dev gateway (Compose) | In-gateway record | Whole-process stop |
| --- | --- | --- | --- | --- | --- | --- |
| Today (TCP check, 2 min grace) | — | never | never | marked unhealthy | no | not detected |
| **A** · HTTP check 10/5/3, 40 s grace | none | about 75–85 s | about 85–95 s | marked unhealthy, not replaced | no | replaced |
| **A + B** · watchdog at 30 s | thread, mode, journal | about 30–31 s | about 42 s | replaced (with `kill` set there) | yes | replaced by A |
| C · probe script kills node after N failures | image script only | about 35–45 s | about 45–55 s | replaced | no | replaced |

Option C is a variant, not a proposal. A health-check script counts its own failures and kills node, which needs `init: true`. It heals Compose without gateway code. It treats slow as frozen, like Part A, and needs failure state between probes. Consider it only if the owner wants the dev gateway to heal itself but rejects gateway code.

## Safe replacement

The same after any SIGKILL, whether by Part A's runtime, Part B or a crash.

| In progress | What today's code guarantees | What is missing |
| --- | --- | --- |
| A queued outbound message | An in-flight entry is retained for operator resolution and never resent ([`delivery-queue-recovery.ts` L60](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/infra/outbound/delivery-queue-recovery.ts#L60)). | P1: in a container the entry is skipped instead of becoming `uncertain`. Direct adapter sends, such as the apology below ([`in-flight-turns/recovery.ts` L62–L68](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/agents/in-flight-turns/recovery.ts#L62-L68)), have no queue record. The plan lists that class. |
| An agent turn that opted in | A row is recorded before the first model call ([`run.ts` L528–L530](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/agents/pi-embedded-runner/run.ts#L528-L530); probe and heartbeat runs excluded). The next boot sends the chat an apology and never replays the turn. The apology is sent at most twice in total ([`recovery.ts` L103–L112](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/agents/in-flight-turns/recovery.ts#L103-L112)). | A partly delivered reply stays partial. |
| An inbound message | — | Inbound dedupe is in memory only ([`web/inbound/dedupe.ts` L3–L9](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/web/inbound/dedupe.ts#L3-L9)). Whether a channel redelivers after a restart, and whether it is then handled twice, was not traced. Same as a crash. |
| WhatsApp credential writes | SQLite with `synchronous = FULL` ([`sqlite-auth-state.ts` L56](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/web/sqlite-auth-state.ts#L56)). A kill leaves the last committed transaction. | The writer lease is in memory ([`auth-slot.ts` L13](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/channels/whatsapp/auth-slot.ts#L13)) and the gateway lock is in the container's `/tmp` ([`paths.ts` L266–L271](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/config/paths.ts#L266-L271)). Single writer rests on the runtime. Swarm runs one replica on one pinned node. Compose restarts the same named container. SC-A asserts that the new container starts only after the old one has exited. |

A thread in uninterruptible disk wait delays the process's exit until that I/O returns. Neither part can change that.

## Proof without a real host

Synthetic orgs, fake channel sockets, fixture state directories and local images only. No netcup, Protopi, hub database, WhatsApp number or message send. No freeze RPC in the shipped gateway.

- **SC-A · Part A on a local single-node Swarm.** Use a fixture service: a small HTTP server with a file-triggered busy loop and the FR-A1/FR-A2 health check and grace. Run 3 freezes and 1 SIGSTOP. Pass: replaced every time; the new container's `StartedAt` is after the old one's `FinishedAt`; per-stage times are recorded. Then run the real gateway image once under the new check: it reaches `healthy`, and a SIGSTOP leads to a replacement.
- **SC-B · Part B, unit level.** Run a child-process fixture with an injectable tick length and threshold at millisecond scale. Pass, 3 trials each:
  - a freeze past the threshold kills and writes one record;
  - a block below it does nothing;
  - SIGSTOP for longer than the threshold, then SIGCONT, does not kill;
  - a block before arming or after shutdown starts does nothing;
  - with a kill in the hang journal under 10 min old, the fixture boots in `record`;
  - a line appended during replay survives.
- **SC-B2 · Part B in the image.** Run one container trial in the gateway image with `init: true`: exit 137, then restart. One trial without init documents that the kill fails.

These times do not change spec 162's crash-only 30 s gate.

## Order of work

Part A depends on P1 and P2, not on Part B. Part B kill mode depends on P1–P3 and Part A. P1 lands with spec 162 slice 3, which is not built yet. Part A can be merged with its kill unexercised in production only if the owner accepts the fail-closed stall P1 describes for any kill, including a crash.

## What it does not do

- It does not recover a gateway that never finishes starting. It does not keep restarting after Swarm's 3-attempt cap, and it raises no alert when Swarm gives up.
- It does not detect a slow gateway as such, a stuck channel socket, or a stuck turn while the loop still turns.
- It does not capture the frozen thread's JavaScript stack.
- It does not add a state-volume lock or a Docker-socket actor.
- It does not change spec 162's 30 s crash gate or resolve `uncertain` deliveries automatically.

## Owner questions

1. **Recovery target for a frozen production gateway.** Pick: **under about 1.5 min, which is Part A alone.** It needs no gateway code and also covers a stopped process. Part B is worth its code only if the target is under a minute.
2. **Must the dev gateway on Compose replace itself?** Pick: **no.** It is a live home server running the pilot. An unhealthy status is visible, and replacement needs Part B or option C.
3. **Accept Part A's consequences:** production stops using the TCP check, and a gateway that answers nothing for about 35–45 s is killed even if it is only slow. Pick: **accept, once P2 holds.** A gateway silent that long is already failing every client.
4. **Accept that every kill behaves like a crash:** each chat with a turn in flight gets an apology, at most twice, and interrupted sends wait for manual resolution. Pick: **accept.** It matches spec 162's crash path and sends nothing twice.
5. **Allow one read-only production read** of `reliability.perf` over the retained window, per production gateway, for P3. Pick: **yes.** It sets the threshold from real blocks instead of a guess.

## Not verified

- That Swarm waits for an unhealthy task to stop before starting its replacement (SC-A).
- The exact Swarm task-history wording for an unhealthy kill.
- That `docker stack deploy` honours `init: true` (SC-B2).
- Production event retention: the 30-day default applies unless configured.
- Whether any gateway uses `whisper-local`.
- Inbound redelivery after restart.
- The Paperclip poller's state.
- Protopi's compose file was read for lifecycle keys only.
