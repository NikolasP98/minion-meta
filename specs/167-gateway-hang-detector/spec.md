# Feature specification: Detect and replace a frozen gateway

**Feature branch** `spec/gateway-hang-detector` · **Created** 2026-12-09 · **Status** Draft for independent design review · **Parent** [spec 162](../162-cordis-gateway-pilot/spec.md), row "Later · Gateway hang detector"

## Problem

When the gateway's event loop is blocked, the process stays alive but answers nothing. No RPC, socket message, timer or signal handler runs. The runtime sees a live process and leaves it in place. Spec 162 FR-07 sets a 30 s recovery target for a crashed gateway only. It excludes a wedged process. This spec decides how a frozen gateway is detected from outside its blocked loop, how it is replaced without sending anything twice or opening a second writer, and what record it leaves.

**Terms.** *Frozen* means the gateway's main event loop has not completed one turn for the freeze threshold. *Slow* means the loop still turns, but requests take long. A *watchdog thread* is a worker thread inside the gateway process with its own event loop. The *backstop* is the container health check that the runtime runs as a separate process. The *state volume* is the gateway's `.minion` directory, shared by successive containers.

## As-is: what exists today

All gateway links are pinned to `minion-ai` commit [`709e0ea84ca1`](https://github.com/NikolasP98/minion-ai/commit/709e0ea84ca1443c94ad3ea934efe51864268c98) (`DEV` on 9 Dec 2026). "Local experiment" means a throwaway Node script on a workstation, on 127.0.0.1, against no gateway (Node 26; production runs Node 22).

| Fact | Evidence | Effect on a frozen gateway |
| --- | --- | --- |
| Production Swarm health check is a TCP connect to port 18789. It overrides the image check. | [`deploy/swarm/stack.yml` L61–L70](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/stack.yml#L61-L70), the same block for `gateway-faces` at [L157–L166](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/stack.yml#L157-L166) | **Passes.** The kernel completes the handshake from the listen backlog without the event loop. Local experiment: with the loop blocked for 8 s, the TCP probe reported "connected" and an HTTP `GET /health` on the same port timed out after 3 s. The check fails only after the backlog fills, which has no bounded time. |
| The image's own check is HTTP `GET /health`, 30 s interval, 5 s timeout, 3 retries. | [`Dockerfile` L144–L145](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/Dockerfile#L144-L145) | **Fails after about 90–125 s.** `/health` is served on the main loop ([`server-http.ts` L694](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-core/server-http.ts#L694)). It applies to Compose deployments that do not override it. |
| Swarm replaces a task whose container turns unhealthy, under `restart_policy: any`, 10 s delay, 3 attempts per 2 min window. Stop grace is 2 min. | [`stack.yml` L71–L83](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/stack.yml#L71-L83) | With today's TCP check, Swarm never sees a frozen gateway as unhealthy. |
| Compose restarts a container that **exits** (`restart: unless-stopped`). It does nothing with an unhealthy container. | [`docker-compose.yml` L56–L57](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/docker-compose.yml#L56-L57) | A frozen Compose gateway is marked unhealthy at most. Nobody replaces it. The Protopi dev gateway uses a host-owned compose file that CI does not copy ([`deploy-production.yml` L328–L331](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/.github/workflows/deploy-production.yml#L328-L331)). Its health check and restart lines are not in any repository and were not read. |
| SIGTERM runs a JavaScript handler. The 12 s forced exit is a JavaScript timer. | [`run-loop.ts` L75–L86, L212–L234](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/cli/gateway-cli/run-loop.ts#L75-L86), [`server-owned-resources.ts` L5](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/gateway/server-core/server-owned-resources.ts#L5) | **Neither runs.** Local experiment: the SIGTERM handler ran only after the 8 s block ended. Any `docker stop` of a frozen gateway waits the full stop grace before SIGKILL: 2 min in Swarm, Docker's default 10 s in the repository compose file. |
| In Swarm, node is PID 1: the entrypoint chain `exec`s through `gosu` with no init process. | [`gateway-entrypoint.sh` L60](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/deploy/swarm/gateway-entrypoint.sh#L60), [`docker/entrypoint.sh` L105–L109](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/docker/entrypoint.sh#L105-L109) | The kernel drops a SIGKILL that a namespace's PID 1 sends itself. Local experiment: a watchdog thread killed its frozen process in 1.5 s, but the same script as PID 1 in a new PID namespace survived 18 kill attempts. Compose has `init: true`, so node is not PID 1 there. |
| No event-loop delay monitor or process watchdog exists in gateway code. | No `monitorEventLoopDelay`, `eventLoopUtilization` or loop watchdog under `src/`. The existing watchdogs are per CLI run and diagnostic session locks. | No in-process detection. |
| An external poller may exist. | Paperclip plugin `minion.gateway-monitor` polls `/health` every minute and opens an issue on failure. Its source is not committed to any repository. Whether it is still running on netcup was not checked. | It would **report** a frozen gateway. It does not replace one. |

**Correction to the earlier review.** "Nothing detects a hung gateway" is right for the deployed gateway itself and for the runtimes. Swarm's TCP check passes and Compose takes no action. The image's HTTP check would detect it on deployments that keep it, and an uncommitted Paperclip poller may report it. **Nothing replaces a hung gateway.**

## Decisions

### Detection

**FR-01 · Measure loop turns from a watchdog thread.** The main thread advances a shared counter from a 1 s timer. A watchdog thread reads it every second. The gateway is frozen when the counter has not advanced for the freeze threshold (default 30 s, owner question 1). The thread has its own event loop and V8 heap. A block or garbage collection pause in the main thread does not stop it.

**FR-02 · Do not mistake slow for frozen.**

- A timer fires on every loop turn, however busy the loop is. A gateway that serves slowly but still turns is never frozen. Only a single uninterrupted block counts.
- Arm the watchdog only after the gateway first reports ready. Synchronous start-up work (module load, config parse, SQLite migrations) never counts. Start-up stalls are out of scope.
- A main-thread garbage collection pause counts only if it exceeds the threshold. That happens only near the heap limit, which ends in an out-of-memory exit anyway.
- `MINION_HANG_WATCHDOG` selects `off`, `record` or `kill`. In `record`, the thread writes a record for every freeze of 5 s or more and kills nothing. Release starts in `record` (owner question 2), so the longest legitimate block in real traffic is known before any kill.

**False-positive example.** An operator runs `flows.db.query` with a full-table scan on a large SQLite file. Spec 162 states these handlers complete synchronously in one loop turn. The query blocks the loop for 12 s. A 10 s threshold would kill a working gateway mid-query. The 30 s default does not fire, and record mode logs the 12 s freeze, so the threshold can be raised from evidence before kill mode. Other known synchronous blockers are child-process calls in `src/infra/restart.ts`, `os-summary.ts` and `system-presence.ts`. The plan must list their worst-case timeouts.

### Replacement

**FR-03 · Turn a hang into a crash.** In `kill` mode, at the threshold the watchdog thread writes the hang record with a 1 s limit (FR-05). Then it sends SIGKILL to its own process, whether or not the write finished. The process exits with status 137. Both runtimes already restart an exited container. From that point the hang follows spec 162's crash path (FR-07, the sibling slice), with no new recovery code. It never waits for a stop grace. A JavaScript handler cannot run on a frozen loop.

**FR-04 · Node is never PID 1.** The gateway's node process must not be PID 1 in either runtime, so self-SIGKILL takes effect. Compose already meets this. For Swarm, the plan chooses `init: true` in `stack.yml` or an init process in the image entrypoint. A Swarm replica trial must prove it with `/proc/1/comm` inside the container. Whether `docker stack deploy` honours `init` on netcup's engine version is not verified.

**FR-05 · Keep an outside backstop.** The watchdog thread freezes with its process when the whole process stops: `SIGSTOP`, uninterruptible disk wait or memory thrash. Change the Swarm health check from a TCP connect to HTTP `GET /health` with a 5 s timeout. Keep the interval, retries and 120 s start period. Swarm then replaces a gateway that the watchdog cannot kill. Detection takes about 90–125 s, then up to the 2 min stop grace before SIGKILL. Compose has no equivalent action, so there the backstop only marks the container unhealthy (owner question 4).

### Safe replacement

| What was in progress | What today's code guarantees after SIGKILL | What is missing |
| --- | --- | --- |
| A message being sent through the delivery queue | On the next boot, an entry left in flight becomes `uncertain`. It is retained for operator resolution and never resent ([`delivery-queue-recovery.ts` L60](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/infra/outbound/delivery-queue-recovery.ts#L60)). No duplicate send from the queue. | `DeliverFn` accepts `skipQueue`. Sends on that path have no record, so the plan must list them. The queue lease decides staleness by `kill(pid, 0)` in the new container's PID namespace ([`delivery-queue-files.ts` L140–L215](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/infra/outbound/delivery-queue-files.ts#L140-L215)). If the dead owner's PID matches a live one there, such as PID 1, recovery refuses the lease. That fails closed: no double send, but delivery stalls. Not verified. The trial must check it. |
| An agent turn | A row is written before the first model call. On the next boot, recovery sends the chat an apology, deletes the row and never replays the turn ([`in-flight-turns/recovery.ts` L1–L17](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/agents/in-flight-turns/recovery.ts#L1-L17)). | If the gateway dies again between apology and delete, the apology repeats, at most `MAX_RECOVERY_ATTEMPTS = 2` times. A reply already partly delivered stays partly delivered. |
| WhatsApp credential writes | Credentials live in SQLite with `synchronous = FULL` ([`sqlite-auth-state.ts` L56](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/web/sqlite-auth-state.ts#L56)). A killed process leaves the last committed transaction. | The writer lease is an in-memory set ([`auth-slot.ts` L13](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/channels/whatsapp/auth-slot.ts#L13)). The gateway lock is in the container's own `/tmp` ([`paths.ts` L266](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/config/paths.ts#L266)) and checks PIDs in its own namespace. **Neither stops a second container from opening the state volume.** |

**FR-06 · One writer.** A new gateway must not open the state volume while the previous gateway process is alive. On the FR-03 path, this holds today: the runtime restarts only after the killed process exits. On the FR-05 Swarm path, it relies on Swarm stopping the old task before starting its replacement. That is believed but not verified. Add a fence that does not depend on runtime ordering. The gateway holds an exclusive kernel lock on a file in the state volume for its lifetime and refuses to start while another process holds it. The kernel releases the lock only when the holder dies. The plan chooses how. Node has no built-in `flock`. Owner question 3 decides whether the fence ships in this slice.

### The record

**FR-07 · A hang leaves a record the owner can read.** The watchdog thread appends one entry to the crash journal, `<stateDir>/crash-journal.jsonl`. It uses the existing entry shape ([`crash-journal.ts` L20–L27](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/events/crash-journal.ts#L20-L27)) with event `gateway.hang.killed` or `gateway.hang.observed` (record mode). Its metadata holds frozen duration, threshold, mode, PID, the time of the last loop turn and the container hostname. It holds no message content, token or path under the state directory. The next boot replays it into the event store as category `crash` and broadcasts it to connected clients ([`emitter.ts` L223–L245](https://github.com/NikolasP98/minion-ai/blob/709e0ea84ca1443c94ad3ea934efe51864268c98/src/events/emitter.ts#L223-L245)), the same path as a crash entry. The write is asynchronous with a 1 s limit, so a hung disk delays the kill by at most 1 s. The runtime keeps the supervisor's record: exit status 137 in Swarm task history or `docker inspect`, and the health log for the FR-05 backstop.

The crash-recovery slice owns `crash-journal.ts`, its acknowledgement before truncation and the supervisor record. This slice adds an event kind and does not edit those files. It needs the crash-recovery slice to accept a hang entry through its writer, or to agree that the watchdog thread appends the same JSONL shape directly. The 1 MB journal cap applies to both.

### Where it runs

**FR-08 · One mechanism, two backstops.** The watchdog thread (FR-01–FR-03) is the same code in Swarm and Compose. Both runtimes already restart an exited process. It needs no Docker socket, host timer or per-runtime script, and it avoids the stop grace. Only the backstop differs. Swarm acts on the HTTP health check. Compose only reports it. One outside mechanism for both runtimes would need a process with Docker socket access on each host. On Protopi that is a root-equivalent new component on a live home server. In Swarm, it would still wait the 2 min stop grace. This slice owns the watchdog and the health-check lines in `Dockerfile`, `docker-compose.yml` and `deploy/swarm/stack.yml`.

## User scenarios and acceptance

1. **Production gateway freezes.** Given kill mode and a 30 s threshold, a loop blocked for 60 s is killed within 32 s of its last turn and restarted by Swarm. The owner later sees a `gateway.hang.killed` event with the frozen duration. No queued message is sent twice, and no turn is replayed.
2. **Slow but working gateway.** A loop that turns every 100 ms while each request takes 20 s produces no record and no kill.
3. **Long synchronous job.** A single 12 s block produces one `gateway.hang.observed` record in record mode and nothing in kill mode with the 30 s threshold.
4. **Whole process stopped.** Given a `SIGSTOP`ped gateway on a Swarm replica, the HTTP backstop marks it unhealthy. Swarm replaces it, and the replacement starts only after the old container has exited.
5. **Dev gateway on Compose.** The same freeze as scenario 1 ends with the same exit 137 and a Compose restart. A `SIGSTOP`ped gateway is only marked unhealthy.

## Proof without a real host

Use synthetic orgs, fake channel sockets, fixture state directories and local images. Use no netcup, Protopi, hub database, real WhatsApp number or message send.

- **SC-1 · Freeze fixture (unit, focused vitest).** A test-only RPC or child entry blocks the main loop with a busy loop for a given duration. Run 20 trials at 60 s blocks with a 30 s threshold. Each must kill within threshold + 2 s and write one record. Run 20 trials of 25 s blocks and a 10 min run of a loop turning every 100 ms under synthetic load. Neither may produce a kill. Pass mark: 20/20 kills in time, 0 false kills, a record in every kill trial.
- **SC-2 · Replica trials (local single-node Swarm and local Compose).** Run the gateway image from the repository's stack and compose definitions on a workstation or CI runner. Trigger 10 freezes in each runtime. Pass: exit 137 every time and a restarted container that serves authenticated RPC. Swarm must show node not as PID 1. In the delivery-queue fixture, an in-flight entry is `uncertain`, not resent. Then run 5 `SIGSTOP` trials on Swarm. Pass: the backstop replaces the container, and the new container's `StartedAt` is after the old container's `FinishedAt` every time. Record per-stage times. These times do not change spec 162's crash-only 30 s gate.
- **SC-3 · Fence (if owner question 3 is yes).** Start a second gateway against a fixture state volume while the first is frozen. The second must refuse to start until the first is killed.

## What it does not do

- It does not recover a gateway that never becomes ready at start-up, or one that hangs again repeatedly. Swarm stops restarting after 3 attempts in 2 min.
- It does not detect a slow gateway, a stuck channel socket, or a single stuck RPC or turn while the loop still turns.
- It does not capture the frozen thread's JavaScript stack. Getting it requires the frozen isolate to respond.
- It does not change spec 162's 30 s crash gate, add a Docker-socket actor, change Protopi's host-owned compose file, or resolve `uncertain` deliveries automatically.

## Owner questions

1. **Freeze threshold before kill.** Pick: **30 s**. It leaves more than twice the margin over the 12 s block in the false-positive example, and the record-mode week shows whether that margin holds.
2. **Rollout order.** Pick: **record mode on both gateways for 7 days, then kill mode on the dev gateway for 7 days, then production.** Record mode changes no behavior and measures real blocks on both runtimes before anything is killed.
3. **Ship the state-volume fence (FR-06) in this slice?** Pick: **yes.** It is the only no-second-writer guarantee that does not depend on Swarm internals, and the crash-recovery slice benefits as well.
4. **Accept that Compose only reports a whole-process stop.** Pick: **accept.** Acting on it needs a root-equivalent Docker-socket actor on the live home server. That case is rarer than a JavaScript block.
5. **May I read Protopi's host-owned compose file (read-only) during the plan?** Pick: **yes, read-only.** Its health check and restart lines decide whether scenario 5 holds as written.

## Assumptions and what was not verified

- The Protopi compose file has a restart-on-exit policy and does not run node as PID 1. Not read.
- Swarm waits for the old task to stop before it starts a replacement for an unhealthy task. SC-2 must show this.
- `docker stack deploy` honours `init: true` on netcup's Docker engine.
- The Paperclip `/health` poller is still running.
- Local experiments ran on Node 26, outside a container. SC-2 repeats them on the Node 22 image.
