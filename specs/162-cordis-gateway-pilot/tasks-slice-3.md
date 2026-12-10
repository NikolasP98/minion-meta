# Tasks: Gateway crash recovery

**Inputs** [Spec 162](spec.md) FR-07 and SC-4 · [plan](plan-slice-3.md) · [trial](quickstart-slice-3.md)
**Delivery** Slice 3 only, one draft gateway PR from a fresh branch off `origin/DEV` to `DEV`, in the `minion-ai` checkout `minion/`. Use an isolated worktree. One checkbox is one reviewable commit including its test. Paths are relative to the gateway root.

All steps use synthetic orgs, fake sockets and isolated state. No production host, hub database, real WhatsApp number or message send. Local gates are focused `pnpm vitest run <files>` and `pnpm tsgo`. **Never run root `pnpm test` on this machine.** Both full Linux Node shards must pass in CI on the exact PR head before merge. Bring open questions to the final report; stop only for a T001 mismatch, a trial host with less than 40 GB free, or a trial that cannot reproduce the Swarm restart policy.

## Setup · Keep or stop

- [ ] T001 **FR-07.** On fetched `origin/DEV`, confirm the three fatal paths: `uncaughtException` in `src/index.ts` and `src/cli/run-main.ts`, and the exits in `installUnhandledRejectionHandler` in `src/infra/unhandled-rejections.ts`. Confirm `writeCrashJournal` in `src/events/crash-journal.ts` has no caller (`grep -rn writeCrashJournal src extensions`). Confirm the Swarm `restart_policy` in `deploy/swarm/stack.yml`. If any differ from the spec, stop and report the difference. No code in this task.

## Crash record

- [ ] T002 **FR-07 / SC-4.** In `src/events/crash-journal.ts` and a new `crash-journal.test.ts`, add `recordFatalCrash(type, error)`: resolve the state directory, redact message and stack with the default patterns, bound them to 2 KB and 8 KB, add `id` and `pid`, and append one line synchronously. It never throws. Test redaction of a token-shaped string, both bounds, the 1 MB cap, a non-`Error` value and an unwritable directory. Run `pnpm vitest run src/events/crash-journal.test.ts`.
- [ ] T003 **FR-07 / SC-4.** After T002, call `recordFatalCrash` before `captureError`/`flushSentry`/`process.exit` in `src/index.ts`, `src/cli/run-main.ts` and the three exiting branches of `src/infra/unhandled-rejections.ts`. Leave handled, `AbortError`, billing and transient rejections alone. Extend `src/infra/unhandled-rejections.fatal-detection.test.ts` to assert one record per exiting branch and none for tolerated rejections. The `uncaughtException` handlers are proven by T006, whose gateway runs through `src/cli/run-main.ts`. Run the touched test files.

## Read once

- [ ] T004 **FR-07 / SC-4.** After T002, change `replayCrashJournal` and its caller in `src/events/emitter.ts` so boot first claims the journal by renaming it to `crash-journal.jsonl.replaying`, inserts each record with `correlationId = id`, skips ids already in the store, and deletes the claim only after all inserts succeed. Any event name passes through, and a second writer (for example the hang detector's watchdog) appends to a fresh journal meanwhile. Test: crash between insert and delete does not duplicate; a failed insert keeps the claim for the next boot; a record appended during replay is not lost; a legacy line without `id` still replays. Run `pnpm vitest run src/events/crash-journal.test.ts src/events/emitter.test.ts`.
- [ ] T005 [P] **FR-07 / SC-4.** Add a focused test to `src/agents/in-flight-turns/recovery.test.ts` asserting that a row left by an earlier instance is closed (apology attempted, row deleted) and no agent run is started. Change no runtime code unless the test fails. Run `pnpm vitest run src/agents/in-flight-turns/recovery.test.ts`.

## Outbound work after a container replacement

- [ ] T005a **FR-07 / SC-4.** Prove first, in the T006 replica: leave a delivery-queue recovery lease owned by the running gateway's PID, `SIGKILL` the task, and read the replacement's log. Swarm starts the replacement with the same PID, so `isProcessAlive` in `src/infra/outbound/delivery-queue-files.ts` sees the dead owner as live and recovery fails on every boot. If that is what happens, record the owner's `/proc/<pid>/stat` start time in the lease, and treat a live PID with a different start time as dead, so the existing stale-lease path reclaims it (evidence kept, nothing resent). Leases without a start time keep the PID-only check. Operator inspect and repair in `delivery-queue-operator-support.ts` use the same rule. The `.acquire` gate stays fail-closed. Test in `src/infra/outbound/delivery-queue-lease-identity.test.ts`; run it with the existing `delivery-queue-*` and `outbound.test.ts` files.

## Trial

- [ ] T006 **SC-4.** After T003–T005, add the trial harness under `deploy/swarm/crash-trial/` per [quickstart-slice-3.md](quickstart-slice-3.md): a stack derived from the `gateway-default` service with the same `restart_policy`, `update_config`, `stop_grace_period`, healthcheck, host-mode port and state volume; a fake IRC server; an authenticated WS probe; a trial driver. Check free disk first and stop below 40 GB. Run 20 single abrupt exits in a throwaway `docker:dind` container, alternating a fatal-handler crash and `SIGKILL`. Assert per trial: back within 30 s of observed exit; a handler record for handler crashes; a supervisor record (task ID, exit code, timestamp) for `SIGKILL`; no agent-turn replay. Record worst case and each stage. Remove the container and its volumes afterwards and name the `--privileged` use. **Result (10 Dec):**
  - Run 1, unfixed boot: 0/20 (worst 40.7 s).
  - T006a below (jiti cache on the state volume), then run 3: 19/20, median 18.8 s, worst 31.4 s.
  - The miss was a host load spike (1-minute load about 29). Details are in minion-ai #405.
- [x] T006a **SC-4.** Keep jiti's transpile cache in `<stateDir>/cache/jiti` (`src/plugins/loader.ts`); test `src/plugins/loader.jiti-cache.forks.test.ts`.
- [ ] T007 **FR-07 / SC-4.** Rebase onto current `DEV`. Run `pnpm tsgo`, both full Linux Node shards in CI on the exact head (`gh workflow run ci.yml --ref <branch>`), then `pnpm build` and `pnpm release:check` and quote its last line. Attach the trial table and links to the draft PR. Do not merge.

## Dependencies

`T001 → T002 → (T003 ∥ T004 ∥ T005) → T005a → T006 → T007`. T005a's proof runs on the T006 replica before its fix; the 20 trials run on the fixed image. SC-4 alone accepts this slice.
