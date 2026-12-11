# Research: spec 167 Part A (health check replaces a frozen gateway)

**Date** 2026-12-10 · **Plan** [plan.md](plan.md) · **Spec** [spec.md](spec.md)

All measurements below come from a workstation. They used a single-node Swarm inside
docker-in-docker (`docker:29-dind`, container `spec167-hang-dind`), a fixture image and the
production gateway image `ghcr.io/nikolasp98/minion-ai:prd` (revision `929722ec91e9`) with
a synthetic token. Host: 22 CPUs; load averages are given with each run. Nothing touched
netcup, Protopi, the hub database or a WhatsApp number. Production numbers come only
from the read in [R6](#r6-production-pause-numbers-p3).

## R1 · How Docker 29 runs the health check around the start period

**Decision.** Keep FR-A1's values as merged. Amendment A1 (below) only corrects the
spec's text; it changes no setting.

**Measured** (fixture, `boot-freeze` trial, load 12.4):

- During the start period Docker probes every **5 s** (`start_interval` default) until the
  first success. The first probe ran 5 s after start and succeeded.
- After the first success the normal 10 s interval applies, counted from the end of the
  previous probe: probes started 15.1, 29.1 and 43.2 s after start.
- **Failures after the first success count inside the start period.** The fixture froze
  at 5.3 s and turned `unhealthy` at 47.3 s, well inside the 120 s start period.

This confirms the spec's statement "documented Docker behaviour, not run here" and moves
it to measured. It also gives a number the spec did not have. With today's settings
(30 s interval, 5 s timeout), the earliest `unhealthy` after a first success is about
**110 s** after start: a first success at about 5 s, then three failures 35 s apart.

**Alternatives considered.** An explicit `start_interval` was considered. It changes
nothing that matters, because `/health` answers once the port listens, and the 5 s default
only shortens the wait for the first 200.

## R2 · SC-A fixture trials

**Decision.** FR-A1 + FR-A2 meet SC-A. Every trial passed every check.

| Trial | Freeze → unhealthy | Unhealthy → SIGTERM | Unhealthy → SIGKILL | Freeze → new start | Freeze → answering | Exit | Load (1 min) |
|---|---|---|---|---|---|---|---|
| freeze 1 | 35.8 s | 2 s | 42 s | 89.4 s | 89.6 s | 137 | 6.3 |
| freeze 2 | 41.8 s | 2 s | 42 s | 96.0 s | 96.2 s | 137 | 7.8 |
| freeze 3 | 41.8 s | 2 s | 42 s | 95.8 s | 96.0 s | 137 | 10.4 |
| SIGSTOP | 38.3 s | 2 s | 42 s | 92.0 s | 92.3 s | 137 | 7.4 |

In every trial the new container started after the old one exited (Swarm stop-first on a
health failure, now measured). The spec estimated 82–92 s from freeze to new start. The
measured 89–96 s is about 4 s higher: Swarm sends SIGTERM about 2 s after `unhealthy`, and
the new task starts about 12 s after SIGKILL (10 s restart delay plus about 2 s).

## R3 · Real gateway image

| Measure | Value | Load (1 min) |
|---|---|---|
| Container start → first authenticated `health` RPC | 45.4 s | 13.9 |
| Container start → `healthy` | 48.7 s | 13.9 |
| SIGSTOP of `minion-gateway` → `unhealthy` | 36.8 s | 20 |
| `unhealthy` → SIGTERM / SIGKILL | 2.2 s / 42.3 s (exit 137) | 20 |
| SIGSTOP → new container start | 91.6 s | 20 |
| SIGSTOP → first authenticated RPC on the new container | 144.5 s (bound 100 s + 45.4 s boot = 145.4 s: **passed by 0.9 s**) | 20 |

The second boot took about 53 s (91.6 s → 144.5 s), against 45.4 s for the first; the
1-minute load had risen from 14 to 20 on 22 CPUs. The pass margin rests on that load.
Expected production figure: about 92 s plus that host's boot.

**The gateway is not PID 1 in the production image.** PID 1 is the `minion` CLI. On start,
`src/entry.ts` re-spawns itself as a child to add `--disable-warning=ExperimentalWarning`,
unless `MINION_NO_RESPAWN` is set or the flag is already present. The child, titled
`minion-gateway`, serves HTTP. SIGSTOP on PID 1 froze nothing: `/health` kept answering for
2.5 min. The trial therefore stops the child. Part A is unaffected, because Swarm's
SIGKILL ends the whole container. The spec's statements that node runs as PID 1 with
the same PID in every container (P1 finding, Part B's `init: true` reasoning) need
re-checking against this. The child's PID was 69, so PID reuse across containers likely
still holds, but it was not tested.

The real-image trial ran the Swarm entrypoint with a digest-pinned image reference, a
synthetic runtime secret, a Valkey stand-in and a fresh state volume. The real stack
needs host binds, node labels and an external network, so this is a reduced stack
(`deploy/swarm/hang-fixture/stack-real-image.yml`). A boot on a fresh state directory is
a lower bound for production, which has a populated event store and channel sessions.

## R4 · P2, synchronous child-process calls

**Decision.** P2 stays open on one production setting, not on code. The full list is in
[p2-blocker-list.md](p2-blocker-list.md). The same file ships in the gateway pull request at
`deploy/swarm/hang-fixture/P2-sync-child-process-calls.md`.

With default settings every reachable call is bounded below 20 s; the longest is 15 s.
Two reachable calls take their limit from `MINION_SHELL_ENV_TIMEOUT_MS`, and one of them
also from `env.shellEnv.timeoutMs`; neither setting has an upper bound, and `0` removes the
limit. One of them runs by default: the first agent `exec` tool call on the gateway host
reads `PATH` from a login shell. P2 closes once production's values for those two settings
are known.

**Production read 2 (10 Dec, server bot, owner-approved).** `MINION_SHELL_ENV_TIMEOUT_MS`
is unset in both running containers, and `env.shellEnv` is absent from both configs. Both
calls therefore use the 15 s default (`src/infra/shell-env.ts:4`, `resolveShellEnvFallbackTimeoutMs`
L127–L134; unchanged at DEV). A 15 s block fails at most 2 of the 3 probes Part A needs
(R5.10). **P2 is closed.** The read did not report `MINION_LOAD_SHELL_ENV`. That variable
only decides whether the config fallback runs at all; when it runs, the limit is still 15 s.

## R5 · The boot-window gate (P3) and the 6 Dec faces boot

**Decision.** The gate does not pass as the merged spec words it. The 6 Dec pause is now
located (R5.12, read 3 on 11 Dec): the synchronous contact-and-chat import of one WhatsApp
history chunk, right after Faces was relinked. Its fix, minion-ai #413, is merged into
`DEV` and is proposed as ship prerequisite P5 (amendment A5). A separate risk, found while
tracing, also needed its own gateway pull request before Part A ships: the boot cleanup
(R5.3, amendment A2, merged as #412).

### R5.1 · Code order at `b350cec39a3d` (unchanged at `1e0420dddc6`)

- The request metrics, which hold the event-loop delay monitor, start before `listen()`
  (`server.impl.ts` L892 → L1866).
- The event system initialises in a deferred initializer that first awaits
  `waitForRequiredAdmissionReady`, that is, after the port listens. `initEventSystem()`
  creates the emitter, replays the crash journal, and then runs `runCleanup()`
  **synchronously** (`emitter.ts` L212–L262).
- `emitEvent()` drops every event emitted before the emitter exists (`emitter.ts` L120–L124).

So a stored `gateway.started` proves the emitter, and with it the boot-time cleanup, had
already run. Cleanup is synchronous and runs in the same turn as the emitter's creation.

### R5.2 · What the 6 Dec numbers allow

- The first window started at 19:36:22Z (the monitor's start, about 44 s after the
  container start at 19:35:38Z). `gateway.started` was stored at 19:36:50Z.
- The monitor cannot record a block that began before it was enabled. The 37.4 s block
  therefore began at 19:36:22Z or later, so it ended at 19:36:59Z or later: **after**
  `gateway.started`.
- The boot-time cleanup finished before `gateway.started`, so **it is not this pause**.
  The pause is a post-listen block from another source, or more than one source running
  back to back.

Post-listen work that runs after `gateway.started` at that revision includes delivery
recovery, channel start and turn recovery (WhatsApp session restore for faces), the update
check, restart-sentinel wake and the first Turso sync. None of these is known to block
synchronously for tens of seconds; the code read did not settle it.

**Production read that would settle it** (owner's decision; Kip asks):
1. the gateway-faces container log for 6 Dec 19:35:38Z–19:42:00Z, timestamps and logger
   names only, to find a gap of 30 s or more and the last line before it;
2. the `events.db` file size and the row count per category, numbers only (this sizes
   R5.3 for production).

### R5.3 · Boot-time retention cleanup can block for minutes (separate risk)

**Measured**, using a synthetic `events.db` with the `b350cec39a3d` schema and indexes,
`node:sqlite` and the same SQL as `EventStore.cleanup()`, run on a copy:

| Store | Rows | Expired rows | `SELECT DISTINCT category` | Cleanup `DELETE`s | Load (1 min) |
|---|---|---|---|---|---|
| s1 (1 day of backlog) | 2,000,000 (950 MB) | 160,432 | 5.7 s | **208 s** | about 11 |
| s2 (30 days of backlog) | 2,000,000 (950 MB) | 1,342,393 | 8.6 s | **620 s** | 13–20 |

The workstation was busy while these ran (the real-image trial was loading a 7.5 GB image).
The numbers are an upper bound for this machine and show the order of magnitude, not a
production figure. Production row counts are unknown.

**Correction (10 Dec, from T015 below).** The block happens **before** the first `/health`
200, not after it: the cleanup starts right after the port opens and holds the loop until it
finishes, so `/health` cannot answer. The start period does not count failures before the first
success, so FR-A1 replaces the task only when the port-open time plus the cleanup runs past the
120 s start period plus 3 failed probes (about 150 s). The 208 s and 620 s above were measured
under heavy load; R5.6 has the quieter numbers (24 s and 317 s). Once the gateway is past that
point, Swarm kills it. Each category's
`DELETE` is its own autocommit statement, so the statement cut short by the kill rolls
back. The next boot meets the same backlog and is killed again. **That is a restart loop
that Part A would create**, and the spec's "repeating kill loops without end" consequence
applies to it.

**Decision.** Move the boot cleanup off the main loop before Part A ships (amendment A2):
bounded batches (`DELETE … WHERE rowid IN (SELECT rowid … LIMIT n)`) that yield between
batches, started after boot rather than before `gateway.started`. That is a gateway pull
request of its own. `src/events/emitter.ts` also holds the crash-journal replay that the
crash-recovery work owns, so the change is coordinated with that owner, not made here.

**Alternatives considered.** Raising `retries` or the interval would hide real freezes for
longer, and the merged owner decision fixed about 35–40 s. Deferring cleanup with
`setTimeout` alone would still block the loop for the same time, only later.

### R5.6 · T015 and T017: full gateway start, before and after the batched cleanup

Measured on 10 Dec under Node 22.23.1, using the same s1/s2 stores as R5.3, regenerated with
~163,000 and ~1,344,000 expired rows. "Before" is DEV's code (in #408 at `358baccb097`, whose
events code equals DEV). "After" is minion-ai #412 at `21d730cf09f`. Each start used a fresh
state dir with loopback bind and a synthetic token, polled `/health` every 100 ms with a 4 s
timeout, and was stopped after the run. The disk is 92 % full and shared with other work.

| Run | Port open | First 200 | `gateway.started` | Longest `/health` gap after the port opens | Load (1 min) |
|---|---|---|---|---|---|
| before, s1 | 27.6 s | 83.0 s | 82.9 s | 55.3 s (port open → first 200) | 1.5 |
| after, s1 | 23.3 s | 23.4 s | 23.4 s | 5.6 s (at 350 s, during the delayed cleanup) | 0.3 |
| before, s2 | 23.6 s | 332.2 s | 332.1 s | **308.5 s** (port open → first 200) | 0.3 |
| after, s2 | 26.0 s | 26.1 s | 26.1 s | 6.2 s (at 644 s, during the delayed cleanup) | 3.9 |

Cleanup alone (5 ms ticker): s1 took 24.1 s before, all of it one loop stall, and 47.7 s after,
with a longest stall of 0.95 s. s2 took 316.5 s before, again one stall, and 939.7 s after, with
a longest stall of 4.97 s; I/O pressure avg10 was 33.7 at the start of that run.

So under FR-A1, the s2 "before" start would be replaced on every boot (a restart loop). The s1
"before" start passes inside the start period. After the fix, neither comes close: one gap of
about 6 s fails at most one of the 3 probes needed. The remaining 1–6 s stalls are most likely
WAL auto-checkpoint fsyncs on this disk, not the batches (median batch 1–3 ms with auto-checkpoint
off). That is not proven per stall.

### R5.4 · Default gateway, every boot pauses 4–15 s

All 26 default boots show a 4.2–15.3 s pause in their first window, with 0 or 1 requests.
The monitor starts before `listen()`, so part or all of this can be pre-listen module
work, which the start period covers. If all of it came after the first 200, the margin to
the 32 s detection time is about 17 s. That is enough on today's numbers, and it shrinks
as the event store grows (R5.3). Pick: accept, with T010 also timing the default boot on a
synthetic store.

### R5.5 · The 6 Dec task stopped 62 s after start (8qlfkxb7)

Today's settings cannot make a task `unhealthy` 62 s after start. Before its first success
a probe failure does not count; after it, three failures 35 s apart take at least about
75 s, so the earliest `unhealthy` is about 110 s after start (R1). An exit code of 0 also
points to a clean SIGTERM shutdown, not a health kill. One reading that fits the timestamps:
a second `docker service update` (for example a controller re-run, which adds `--force`
when the image already matches but the service is not ready, `update-controller.sh`
L349–L350 at `b350cec39a3d`) replaced the task. This is a hypothesis, not a finding.

**Production read that would settle it:** for task 8qlfkxb7, the `docker service ps
--no-trunc` row (current state, error), the update controller's log or status file for
6 Dec 19:30–19:40Z, and the dockerd journal lines for that container from 19:34Z to 19:36Z.

### R5.7 · Production event stores (T016) and what the boot cleanup costs there

Production read 2 (server bot, 10 Dec, read from copies): gateway-default `events.db` is
65.9 MB with 26,626 rows; gateway-faces is 15.0 MB with 17,350 rows. The bot reads the
file size as mostly free pages that were never vacuumed (about 2.5 kB per row).

**Measured on a fixture.** I built a synthetic store with gateway-default's per-category
counts (38.8 MB, 26,626 rows), with the old rows spread over 30–90 days so that some
`gateway` rows pass their 60-day retention. Node 22.23.1, load 4.5:
- DEV code: deleted 4,530 rows in 0.2 s; the longest loop stall was 0.23 s.
- minion-ai #412: same rows in 0.3 s; the longest stall was 0.07 s.

So in production today the boot cleanup is a sub-second item. It does not explain the
4.2–15.3 s boot pauses on gateway-default (R5.4) or the 37.4 s on faces (R5.9), and #412
changes nothing measurable there. #412 protects against a store that grows to the R5.6
sizes (1–2 million rows).

### R5.8 · Retention: the `gateway` rows older than 30 days are expected

`DEFAULT_RETENTION` in `src/gateway/hub-metrics-config.ts` L47–L53 (b350 and DEV) is
`_default` 30, `crash` 90, **`gateway` 60**, `tool` 7, `message` 14. Configuration can
override it (`gateway.hubMetrics.eventStore.retention`); the read did not report that key.

Both gateways hold about 8,770 of their roughly 16,000–17,400 `gateway` rows past 30 days.
That is about half, which is what 60 days of steady writes looks like. Each other
category's rows past 30 days are fewer than one day of its writes (for example, `agent`
on default has 95 against about 224 per day). That fits a cleanup that runs at boot and
then every 24 h. **The cleanup is deleting; nothing here is stuck.** The only count that
would prove it directly is `gateway` rows older than 60 days, which should be below
about one day's worth (~290 on default).

### R5.9 · The 6 Dec faces pause (37.4 s): what the code allows

**How the number is measured (proven, code).** `gateway-request-metrics.ts` (b350, L183–L205)
enables `monitorEventLoopDelay({ resolution: 20 })` and reports its `max` per 5-minute
window. Each sample is how late one 20 ms timer fired, so `max` is the **longest single
stall**, not a sum: the loop ran no timers and no I/O callbacks for 37.4 s in one piece.
The window started when the monitor started (19:36:22–23Z, R5.2) and ended at 19:41:23Z.

**Can the log keep growing while the loop is blocked? Yes (proven, code).** The file
logger takes the timestamp when the log call is made (tslog `date`). It writes each line
with `appendFileSync` (`src/logging/logger.ts` L118–L124, `src/logging/bounded-file.ts`
L92–L121). Code that logs from inside a synchronous stretch therefore leaves lines with
advancing timestamps. Timer- and I/O-driven lines, such as the 5 s `gateway/ws` rhythm and
`web-heartbeat`, stop.

**Is there such a stretch in the WhatsApp history path? Yes (proven, code; b350 and DEV).**
- `handleHistorySet` (`src/web/inbound/monitor.ts` L771–L805 at b350; `recordHistoryMessages` L666) is synchronous.
- For each `messaging-history.set` chunk it calls `recordHistoryMessages`: one loop over
  every message with no yield. Each message gets `historyMessageToLedgerRow` and up to two
  `jidToE164` calls, plus one autocommit ledger `INSERT`.
- When contact import is on, it also calls `importWhatsAppPeopleToLedger`, another
  synchronous loop.
- `jidToE164` is passed **without** `authDir`. For an `@lid` sender with no mapping,
  `readLidReverseMapping` tries every mapping directory synchronously, then calls
  `logVerbose("LID mapping not found …")`.
- `logVerbose` writes a DEBUG line to the root logger, `minion`, whenever the file log
  level is debug. The 6 Dec log has 3,064 DEBUG lines, so it was.
- So during a history chunk, the root logger can write many lines while timers wait. DEV
  has the same loop and the same no-`authDir` call; only the LID lookup itself changed.
- Baileys 7.0.0-rc11 decodes each chunk synchronously as well (`proto.HistorySync.decode`
  plus `processHistoryMessage`). Chunks are separated by awaited downloads, so the longest
  stall is one chunk's work.

**Measured on a fixture.** Setup: b350's own `historyMessageToLedgerRow`, `jidToE164`,
ledger `record()` and file logger at debug; Node 22.23.1; load 4.0–4.4. A 5 ms ticker
measures the stall. While the code is synchronous, `/health` cannot answer, so the stall
is the `/health` gap.

| History chunk | Longest stall | Root DEBUG lines written during it |
|---|---|---|
| 5,000 messages, phone-number JIDs | 0.81 s (161 µs per message) | 0 |
| 5,000 messages, all unmapped `@lid` | 2.49 s (498 µs per message) | 8,333 |
| 20,000 messages, all unmapped `@lid` | 8.89 s (445 µs per message) | 33,333 |
| Baileys decode only, 50,100 messages (12.6 MB) | 0.1 s | n/a |

**Do the 6 Dec numbers fit? Not at this machine's speed.** (Superseded by R5.12: read 3
locates the stall in the contact import of a history chunk, at about 13 ms per failed LID
lookup on production. The objection below is answered there.)
- At these costs, a single 37.4 s stall needs a chunk of about 75,000 unmapped-LID messages
  (or about 230,000 plain ones). The LID case would write about 125,000 root lines.
- The 6 Dec burst wrote about 3,800 root lines over 85 s (19:37:00–19:38:25Z), at 40–60
  lines/s. The fixture writes about 3,300 lines/s.
- For this loop to be the 37.4 s stall, each logged line in production would have to cost
  about 10–15 ms, roughly 30–50 times this machine. That is not impossible on a slow
  container volume, but nothing shows it.
- The quiet stretch (19:38:25–19:41:23Z) cannot hold the stall. No gap in it reaches
  37.4 s, and its lines are timer- and I/O-driven, so they cannot be written during a stall.
  This agrees with the coordinator's reading.

**What else fits the timestamps.**
- There is a 9.5 s silence (19:36:50.997–19:37:00.508Z) just before the burst, and only
  3, 5 and 6 `gateway/ws` lines in the three burst windows, against 7 per 30 s when quiet.
  That is about 7 missing lines, which is about 35 s of a 5 s rhythm.
- So a stall of about 37 s that starts near 19:36:51Z and ends inside the burst fits,
  **if** the root lines inside it come from the stalled code.
- The `gateway/ws` timestamps between 19:36:50Z and 19:38:30Z would locate it: a 37 s gap
  in them would be the stall. The message templates of the burst's root lines would name
  the code, for example whether they are `LID mapping not found` lines.
- Both are a further production read; owner question Q1 below.

**What it means for Part A.**
- Faces answered `/health` from about 45–50 s after container start.
- After the first success, failures count even inside the start period (R1). So a 37.4 s
  stall at 19:37Z, about 80 s after start, would fail 3 probes in a row (R5.10) and
  replace the gateway.
- The code comments say WhatsApp does not resend `messaging-history.set` after a reconnect,
  so the replacement would end that history sync for good. It would not loop.
- Whether that is acceptable is owner question Q3.

### R5.10 · P3 restated with production numbers

Part A probes every 10 s with a 4 s request limit and replaces after 3 failures in a row.
A stall of L seconds after the first success fails 3 probes in a row when L ≥ about 24 s
(probes fall well) and always when L ≥ about 34 s. A stall of L < 20 s can fail at most
2 probes.

| Pause | Size | Explained? | Can it reach 3 failures? |
|---|---|---|---|
| gateway-default, first window of every boot | 4.2–15.3 s | No. The boot cleanup costs 0.23 s here (R5.7); partly pre-listen module work (R5.4) | No: below 20 s |
| gateway-faces, 6 Dec 19:36:23–19:41:23Z | 37.4 s, single stall | Yes (R5.12): the synchronous contact import of one history chunk after a relink, about 2,900 failed LID lookups at about 13 ms each. Fixed by #413 and #414 (P5) | Yes before #413, on any relink of a large account with `importContacts` on; no after (worst slice about 1.3–2.6 s) |
| Boot cleanup, large store | 24–317 s local (R5.6) | Yes | Yes before #412; no after (≤ 6.2 s) |
| Shell-env child processes (P2) | ≤ 15 s | Yes (R4) | No |

### R5.11 · A5 built: history and contact-import stalls before and after (minion-ai #413)

**Shape.**
- `src/web/inbound/history-chunk.ts`: `recordHistoryChunk` and `importWhatsAppPeopleInSlices`
  work in slices of 100 messages or ledger rows, with `setImmediate` between slices.
- **Close drains; only a stop signal stops.** `close()` is not only shutdown: in the default
  (non-retained) mode `monitorWebChannel` closes the listener on every reconnect with the
  ledger still open (retry path, the no-message watchdog, logged out, max attempts), and
  WhatsApp never resends a history chunk. So after `close()` the chunks already received
  finish recording; `close()` does not wait for them. After each yield the queue stops in
  two cases only: the gateway or account is stopping (`abortSignal` aborted, or the ledger
  closed), or the number claim was refused (`retained.reconnectRevoked` aborted, or
  `shouldReconnect()` false, "number held by another account"). Draining a refused claim
  would write another organisation's chats into this ledger. A drain that overlaps the next
  listener's chunks is safe: rows key on `channel:accountId:messageId`. (Coordinator
  correction, 10 Dec; #413 head `14c218aaa8c`.)
- The inferred full-sync `complete` status is queued behind the last chunk's recording, so
  it no longer shows about a second before that chunk's rows are in the ledger. Baileys' own
  RECENT `complete` is unchanged: Baileys emits it before that chunk's history event.
- The log line `Backfilled N WhatsApp history messages` becomes
  `WhatsApp history chunk: N recorded of M, K unmapped LID senders`.
- `jidToE164` is memoised per chunk with `logMissing: false`, and is deliberately called
  without `authDir`.
- `monitor.ts` runs every chunk and import through one queue, in arrival order, and catches
  rejections. The backfill cursor still moves per message.
- `close()` now binds `ev.off`. Unbound, a plain EventEmitter's `off` threw there, so the
  history listeners were never removed. Baileys' own `off` is an arrow function, so
  production was not affected.
- The rows written are unchanged: a test compares the sliced paths with the old synchronous
  loops row for row.

**Measured on a fixture.** Real code (`historyMessageToLedgerRow` and
`importWhatsAppPeopleToLedger`, `jidToE164`, ledger `record()` with production pragmas,
file logger at debug), Node 22.23.1, load 4.3–5.1, DEV `dc8fbcf2a32` against #413:

| Workload | DEV: longest stall | #413: longest stall |
|---|---|---|
| History chunk, 5,000 messages from 200 unmapped LID senders | 3.42 s, 8,333 log lines | 0.13 s, no lines |
| History chunk, 20,000 messages | 11.79 s, 33,333 lines | 0.13 s |
| Contact import, 3,000 contacts + 1,500 chats, half LID-only | 1.16 s | 0.10 s |
| Contact import, 10× that | 8.73 s | 0.09 s |

The contact-import size is an assumption: a clinic account's full app-state resync after
connect. On DEV the import already passes 1 s at that size, so A5 covers `runImport` as
well. That matters for Faces. The lead from the WhatsApp chat, a contact import, is
confirmed by read 3, with one correction: Faces was relinked at 19:36:51 on 6 Dec, and the
stall is the import of a **history chunk's** contacts and chats (log label `history`), not
the import after `resyncAppState` (R5.12).

The slice size comes from measurement: the longest stall was 0.30 s at 500, 0.18–0.23 s at
250 and 0.13 s at 100, with the same total time. DEV's lookup is slower than b350's
(3.42 s against 2.49 s for 5,000 messages, R5.9) because it goes through
`readWhatsAppLidMapping`.

### R5.12 · The 6 Dec faces pause located: the contact import of one history chunk (read 3)

**The read.** Owner-approved, by the netcup server's own bot, on 11 Dec: the gateway-faces
container log for 6 Dec 19:36:50–19:38:30Z, message templates only, digits masked,
relayed by the coordinator. Faces has `gateway.messageLedger.importContacts = true`.
`events.db` holds 21 `gateway` rows older than 60 days (oldest 2026-10-12), so retention
works (R5.8).

| Time (Z) | Line |
|---|---|
| 19:36:51 | QR received |
| 19:37:00 | restart after pairing |
| 19:37:04 | linked |
| 19:37:13.7 | first `LID mapping not found for N; skipping inbound message` (root logger, DEBUG) |
| 19:37:14.769 | `Backfilled N WhatsApp history messages` |
| 19:37:14.960, 19:37:15.126 | `gateway/ws` |
| 19:37:15.126 → 19:37:53.661 | **no `gateway/ws` line for 38.5 s**; LID lines continue at about 78 a second |
| 19:37:53.213 | `Imported N WhatsApp history as CRM contact rows` |
| 19:37:53.313–.330 | `forced logout {record}` ×2 and `forced logout N: …` ×2 |
| 19:37:53.661 | `gateway/ws` again (.668, .674, .692, then 19:37:55.141, 19:38:05.633) |
| 19:37:53.401 | a line with "connection closed", no "408" (read 4) |
| 19:37:53.715, .715, .719 | lines with "408" and "connection" (read 4) |
| 19:37:58.207, .208 | `web/session`: connected again (read 4: no other `web/session` or Baileys line 19:37:50–19:37:59) |
| 19:37:59.782–19:38:05.446 | 789 × `Imported N WhatsApp contacts as CRM contact rows`, about one every 7 ms |
| 19:38:06.944 | second `Backfilled N WhatsApp history messages` |
| 19:38:06.9 | last LID line (3,013 in all since 19:37:13.7) |
| 19:38:16, 19:38:23 | `history backfill complete` |

LID lines per 10 s: 407 (19:37:10), 780, 770, 781, 239 (19:37:50), 36 (19:38:00).

**1. Where the stall is (proven, log and code at `b350cec39a3d`).**
- The 38.5 s gap in the timer- and I/O-driven `gateway/ws` lines holds the 37.4 s
  `eventLoopDelayMs.max` (R5.9 explains why that number is a single stall).
- `handleHistorySet` (`src/web/inbound/monitor.ts` L771–L805) is one synchronous call per
  chunk: `runImport("history")` first, then `recordHistoryMessages`. `runImport` logs
  `Imported N WhatsApp history as CRM contact rows` at its end (L633–L636), and only when
  N > 0.
- The gap ends 0.45 s after that line. So the stall is the contact-and-chat import
  (`importWhatsAppPeopleToLedger`) of one history chunk, plus at most 0.45 s of the same
  chunk's message loop. That message loop recorded nothing: `Backfilled` is logged only
  when at least one row was recorded, and none appears before 19:37:53.661.
- **The message loop is not the stall.** The first chunk's message loop ended at
  19:37:14.769, before the gap: that chunk stalled for about 1 s (19:37:13.7–14.8). The
  second `Backfilled` (19:38:06.944) comes after timer-driven lines, so it belongs to a
  later chunk.

**2. What writes the LID lines, and the cost per lookup on production.**
- `jidToE164` is called without `authDir`. For an unmapped `@lid` it tries the mapping
  directories with `readFileSync`, then writes one DEBUG line (`src/utils.ts` L171–L208).
- `importWhatsAppPeopleToLedger` (`src/web/inbound/history-import.ts` L76–L135) has no
  cache. It looks one JID up two or three times: the roster-names loop, the merge loop
  over contacts, and the chats loop. An LID-only contact therefore writes two lines.
- About 2,900 LID lines fall inside the gap. This is estimated from the per-10 s counts,
  less about 110 lines for the first chunk before 19:37:15. 38.1 s (19:37:15.1–19:37:53.2) over about
  2,900 lines is **about 13 ms per failed lookup, including its DEBUG line**, on the
  production volume.
- Ledger inserts are not in that figure. The import records its rows only after every
  lookup (L136). At about 78 lines a second, the 239 lines of the 19:37:50 bucket end
  about 0.15 s before the `Imported` line (an estimate).
- The even line rate fits one long stretch at a constant cost per item, because the
  logger stamps each line when it is called (R5.9).
- Locally a failed lookup with its line and a ledger insert cost about 0.5 ms (R5.9), so
  production is about 25 times slower. Why 13 ms is not measured: the candidates are the
  `readFileSync` misses and the `appendFileSync` of each line on the container volume.
- This answers R5.9's objection. The stall needs about 2,900 lookups at production cost,
  not about 75,000 messages at local cost. The unit is LID lookups in the contact import,
  not history messages.

**3. The trigger is a fresh link with `importContacts` on.** QR at 19:36:51, linked at
19:37:04: WhatsApp pushes `messaging-history.set` only after a link. With `importContacts`
on, each chunk's contacts and chats went through the synchronous import before its
messages. It is not a boot effect: on `DEV` before #413 it recurs on every relink of a
large account, whenever the gateway is running.

**4. The forced logout did not come from the stall (proven, code).**
- `reportForcedLogout` does not log a 401 or 440 when it happens. It schedules the alert
  60 s later (`SIBLING_WINDOW_MS`, `src/web/forced-logout-alert.ts` L49, L248).
- `deliver` then writes `forced logout {record}` (L189), followed by the
  `forced logout <account>: …` lines.
- So the lines at 19:37:53.313–.330 are delayed alerts. Their timers came due during the
  stall and ran at the first free turn, 0.1 s after the import ended.
- The closes themselves happened 60 s or more before the timers came due, so between about
  19:36:15 and 19:36:53, around the QR at 19:36:51. That fits the logout that made the
  relink necessary.
- Each record's `at` field gives the exact time. The two records are two closes, a
  different account or a different code: the rate limit is per account and code.
- **Confirmed by read 4 (11 Dec):** the two records carry `at` 19:36:31.510Z and
  19:36:34.992Z, so their alerts were due at 19:37:31.5 and 19:37:35.0, inside the stall.

**5. The stall dropped the WhatsApp socket: shown by the log (read 4), with its cause
inferred from code.**
- Read 4 (server bot, 11 Dec, timestamps and counts only): three lines contain both "408"
  and "connection", at 19:37:53.715, .715 and .719Z. Lines with "connection closed" are at
  19:37:53.401, .715 and .719Z. `web/session` logged only 19:37:58.207 and .208
  (connected again) between 19:37:50 and 19:37:59Z, and there are no Baileys lines.
- **Shown:** the socket closed with status 408 about 0.4 s after the stall released
  (the loop was free by 19:37:53.313, when the delayed alerts ran). It reconnected at
  19:37:58.
- **What fits, from code at b350:** one close makes the auto-reply monitor write three
  lines (`src/web/auto-reply/monitor.ts` L423–L431, L486–L499):
  - `web reconnect: connection closed`, with `status` and `connectionId`;
  - `web reconnect: scheduling retry`, with `status` and `connectionId`;
  - `WhatsApp Web connection closed (status N)`.

  That fits the .715 pair and the .719 line.
- **Cause, inferred:** Baileys 7.0.0-rc11 checks every `keepAliveIntervalMs` (30 s). It
  ends the socket with `connectionLost`, status 408, when nothing has been received for
  more than 35 s (`lib/Socket/socket.js` L528–L537). The stall read no frame for 38.5 s.
- **Not proven:** the wording of those lines was not read, and Baileys wrote no line. So
  "408 from the keepalive" rests on the code, not on a log line naming it.
- **The 19:37:53.401 close (a guess):** probably not a WhatsApp socket. A WhatsApp close
  writes the three lines above, and this one stands alone with no 408. It is more likely
  an HTTP or gateway WebSocket client that gave up during the stall, logged when the loop
  freed. A Docker health probe and a hub connection are both candidates. Its logger name
  would settle it.
- Open risk A6: any stall over 35 s drops a linked WhatsApp socket. Under Part A a stall
  that long is replaced anyway (R5.10), and with P5 the known one is gone.

**6. The 789 contact imports after the reconnect: one stretch or not, undetermined.**
- They are `runImport("contacts")` calls, one per `contacts.upsert`, from 19:37:59.782 to
  19:38:05.446.
- No timer-driven `gateway/ws` line was due inside that window: the 5 s rhythm starts at
  19:38:10, and the lines at 19:37:55.141 and 19:38:05.633 fall before and after it. So the
  log shows neither a yield nor a block.
- Baileys' `resyncAppState` is a buffered function (`chats.js` L403): updates inside one
  buffer reach the gateway as one consolidated `contacts.upsert`. 789 separate events
  suggest frame-by-frame delivery, which would turn the loop between frames. That is
  likely, not proven.
- If they did run back to back, that is one 5.7 s stall: over the 4 s probe limit, so at
  most one failed probe, far below the 24 s needed for three.

**7. P5 (#413, #414) at production cost.**
- *Lookup slices.* 100 lookups each, memoised per chunk, with no DEBUG line. Upper bound:
  100 × 13 ms = 1.3 s, and the 13 ms includes the line that #413 removes.
- *History message slices.* 100 messages with up to two new JIDs each (sender and chat,
  `history-messages.ts` L47–L49). Worst case: 200 × 13 ms = 2.6 s, plus 100 inserts. The
  inserts showed no measurable cost in this read.
- *The in-memory merge between the slices.* CPU work over the warmed cache: 0.09 s on the
  30,000-person fixture (R5.11).
- **No slice reaches the 4 s probe limit at the observed cost.** One would if a failed
  lookup cost more than about 20 ms (the worst history slice) or about 40 ms (an import
  slice). A slice of 50 would halve both bounds. No change is needed on this evidence.
- **The queue gap in #413, closed by minion-ai #414 (draft).** In #413, slices yield only
  inside a job, every 100 items. A job with fewer items never calls `setImmediate`, and
  the queue chained jobs with `.then` (`src/web/inbound/monitor.ts` L739 at
  `6efb754321c`). So jobs queued in one turn all ran as microtasks, with no timer or I/O
  between them.
- Local check: 789 jobs of 7 ms, queued in one turn, gave one 5.53 s stall. On production
  that needs Baileys to emit the events in one synchronous burst, which item 6 makes
  unlikely.
- #414 moves the queue into `history-chunk.ts` (`createHistoryWorkQueue`) and yields once
  before every job. Order, drain after close and the stop conditions are unchanged. Its
  test fails on `DEV`: 300 one-contact events in one turn record all 300 rows before a
  `setTimeout(0)` runs.

## R6 · Production pause numbers (P3)

Read by the netcup server's own bot on 2026-12-10, numbers only; condensed by the
coordinator. Nobody on the MINION side has re-read the stores.

- Coverage 2026-10-11 to 2026-12-10, about one snapshot per 5 min. Both gateways run
  `929722ec91e9`.
- gateway-default: 17302 snapshots, 26 boots, 3 maxima of 30 s or more, the largest 318.9 s.
- gateway-faces: 15898 snapshots, 30 boots, 2 maxima of 30 s or more, the largest 195.2 s.
- Every pause of 20 s or more outside a boot window falls inside the 4 Nov and 6 Nov host
  memory exhaustion.

## R7 · Host-wide stalls (4 and 6 Nov)

**Facts.** Both stalls were host out-of-memory events. Today's check already replaced both
gateways: on 4 Nov dockerd logged "Health check … timed out" at 07:40:58Z, about 2 min
after the first OOM at 07:38:52Z; on 6 Nov new tasks started at 09:05:18–20Z. The host was
capped on 9 Dec (user processes 3 GB soft, 3.5 GB hard; sandbox VM stopped).

**What the tighter check changes.**
- **Sooner.** It marks a silent gateway `unhealthy` after about 32–42 s instead of about
  75–110 s (today: three 30 s-interval probes with a 5 s timeout).
- **More often.** On today's numbers, one more replacement in these two episodes: default
  at 08:54 on 6 Nov (34.9 s). The other pauses of 20 s or more either already ended in a
  replacement or stayed below 32 s (faces 21 s).
- **Both tenants at once.** That already happens today in a host stall: both are
  replaced together because both freeze together.

**Pick: accept, no guard.** A guard that skips a kill during a host stall needs a host
signal: memory pressure or load seen from outside the container. Swarm health checks run
inside the container and cannot see it, so the guard would be a host-side process, which
spec 167 rules out as an actor. The cause was fixed on 9 Dec. In an OOM, killing a
3.6–4.7 GB gateway also frees memory. If it recurs, the right fix is host memory, not the
health check.

## Amendments proposed (for the owner; the merged spec is unchanged)

- **A1 · Measured start-period behaviour.** Replace "documented Docker behaviour, not run
  here" in FR-A1 and "Not verified" with the R1 measurement. No setting changes.
- **A2 · New prerequisite P4: boot cleanup off the loop.** Part A is not merged until the
  event store's boot-time retention cleanup runs in bounded batches that yield (R5.3). It
  goes into the ship rule beside P1–P3.
- **A3 · Host-stall consequence.** Add to "Consequences the owner accepts": in a host-wide
  stall the tighter check replaces both gateways sooner, and replaces them for silences
  of 32 s or more that today's check rides out (R7).
- **A5 · New prerequisite P5: the WhatsApp history intake yields (minion-ai #413, merged
  into `DEV` as `6efb754321c`, plus minion-ai #414, the queue yield, draft; R5.11,
  R5.12).** Part A is not merged until both have reached production. Read 3 located the 6 Dec faces pause:
  - It is the synchronous contact-and-chat import of one history chunk after a relink,
    with `importContacts` on.
  - It made about 2,900 failed LID lookups at about 13 ms each on production (R5.12).
  - Under Part A that stall replaces the gateway, and on `DEV` before #413 it recurs on
    every relink of a large account, not only at boot.
  - On #413 the worst slice at that cost is about 1.3 s for an import slice and about
    2.6 s for a history slice, both under the 4 s probe limit.
  - #414 closes the one remaining path to a longer stall: a burst of small queued
    jobs (R5.12 item 7).

  Like #412, A5's changes are gateway pull requests of their own. History chunks and contact imports run in slices of 100
  that yield, one at a time in arrival order. A closed listener drains what it already
  received (a reconnect closes it); only abort, a closed ledger or a refused number claim
  stops it at the next slice. `jidToE164` is
  memoised per chunk and **not** given `authDir` (that changes data; it ships with
  minion-meta #1275). One summary line per chunk replaces one line per unmapped sender.
  **For the owner, P3:** the merged boot-window gate fails on any post-listen pause of
  20 s or more, and it has no clause for a cause that is located and fixed. This
  amendment asks that the 6 Dec pause count as explained once P5 holds. "There is no
  waiver" stays true for unexplained pauses.
- **A6 · Open risk: a stall over 35 s drops a linked WhatsApp socket (R5.12 item 5).**
  Shown by the 6 Dec log (read 4): the socket closed with status 408 at 19:37:53.715,
  about 0.4 s after the stall released, and it reconnected at 19:37:58. That the 408 came
  from Baileys' 35 s keepalive is inferred from its code: the line wording was not read.
  The forced-logout lines at 19:37:53 are not this; they are alerts delayed by 60 s
  for closes at 19:36:31.5 and 19:36:35.0 (item 4).
- **A4 · Recovery figure.** Owner question 1's figure becomes the measured 89–96 s plus
  boot (R2), not the estimated 82–92 s.
