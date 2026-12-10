---
id: 2026-12-10-spec-162-crash-recovery-open-ends
title: "Gateway crash recovery: open ends left by spec 162 slice 3"
status: draft
created: 2026-12-10
updated: 2026-12-10
repos: [minion]
effort: S
source: spec-162-slice-3
---

# Gateway crash recovery: open ends left by spec 162 slice 3

Spec 162 slice 3 (minion-ai PR #405) built the crash record and gave the delivery-queue lease
a process identity. These are the open ends it found and left. Each one has a
`TODO(handoff)` comment at the code site that points to this file.

## 1. Session write lock trusts the PID alone

- **AS-IS.** `src/agents/sessions/session-write-lock.ts` (`isPidAlive(pid)` in the lock
  inspection) treats a lock as live while any process has its PID.
  - Inside the Swarm container, the gateway always gets the same PID (52 in the trial).
  - So after a container replacement, a lock left by the crashed gateway looks live until the
    age fallback ends it.
  - Evidence: the same mechanism was proven for the delivery-queue lease in the slice 3 trial
    (`DeliveryQueueLeaseError: Queue lease recovery is held by live pid 52`).
- **TO-BE.** A lock written by a process that no longer exists is reclaimable at once, even
  when its PID now belongs to a different process.
- **DELTA.**
  - Record the owner's `/proc/<pid>/stat` start time in the lock.
  - Treat a start-time mismatch as a dead owner, the same rule as
    `delivery-queue-files.ts isProcessAlive`.
  - Test: a lock with the current PID and a different start time is stale.

## 2. A lease written before start times were recorded needs manual removal

- **AS-IS.** A delivery-queue lease without `startTime` (one written by pre-#405 code) keeps
  the PID-only check.
  - If such a lease was left by a crash, the first deploy of #405 can still find it "held by
    live pid 52".
- **TO-BE.** The operator knows to run the delivery-queue repair once, or the first boot clears
  it safely.
- **DELTA.** Either a one-time runbook line in the #405 deploy notes, or a bounded rule: a
  lease without a start time whose PID equals our own PID belongs to a previous container.
  Pick: the runbook line. A rule that guesses ownership is the risk the start time removes.

## 3. IRC channel restarts in a loop after registering

- **AS-IS.** `extensions/irc/src/channel.ts` `startAccount` resolves as soon as the client is
  started.
  - The channel manager reads that as the account exiting and restarts it again and again.
  - Seen in the slice 3 trial with the fake IRC server: repeated connect, registration and
    close.
- **TO-BE.** `startAccount` resolves only when the connection ends, like the other channels.
- **DELTA.** Await the client's close (or the abort signal) before returning. Test: one
  registration per start with a fake socket.

## 4. The `uncaughtException` handler in `src/index.ts` has no test

- **AS-IS.**
  - The handler writes the crash record and exits.
  - The `src/cli/run-main.ts` copy is proven end to end by the slice 3 trial: a plugin method
    throws, the process exits with code 1, and the record is stored.
  - The `src/index.ts` copy is not driven by any test.
- **TO-BE.** A test runs the handler and sees one record and exit code 1.
- **DELTA.** Make the handler body a named function, call it from a test with a stubbed
  `process.exit`, and check the crash journal.

## 5. Crash restart takes about 34–41 s against a 30 s target (fixed in #405; re-measure)

- **AS-IS.** In the slice 3 trial, every restart took 34.0–40.7 s from exit to working RPC.
  - The 10 s Swarm restart delay accounts for 10 s of that.
  - About 23 s was jiti re-transpiling about 1,900 plugin files: its cache lives in `/tmp`,
    which a replacement container starts without.
- **TO-BE.** Restart to RPC within 30 s.
- **DELTA.** #405 commit "keep the jiti transpile cache on the state volume" moves the cache to
  `<stateDir>/cache/jiti`. Close this item once the trial re-run is recorded in PR #405.
  - If it still misses 30 s, the remaining lever is the Swarm `restart_policy.delay` (10 s),
    an owner decision.

## 6. Nothing prunes the jiti cache on the state volume

- **AS-IS.** `<stateDir>/cache/jiti` (about 25 MB, 1,904 files after one boot in the trial) is keyed by absolute source path.
  - An entry at the same path is overwritten when its content changes.
  - Files under versioned `node_modules/.pnpm/<pkg>@<version>/` paths get new entries after a dependency bump, and the old ones are never removed. The growth is slow and unbounded.
- **TO-BE.** The cache holds at most the current image's entries.
- **DELTA.** Use a per-build subdirectory (`cache/jiti/<version>-<commit>`) and delete its siblings at boot. Cost: the first boot after each deploy is cold (about 31 s); crash restarts stay warm.
  - Pick: do it when the next dependency bump lands, or at about 100 MB.

## Out of scope

- Hang detection and repeated crashes; spec 167 covers both.
