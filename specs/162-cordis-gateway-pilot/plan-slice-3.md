# Implementation plan: Gateway crash recovery

**Spec** [162](spec.md) · **Scope** Slice 3, FR-07 and SC-4 only
**Plan branch** `docs/spec-162-slice-3-plan` → meta `dev`
**Build** `minion-ai` (`minion/`), isolated branch from fetched `origin/DEV`, one draft implementation PR to `DEV`

Slice 1 keeps [plan.md](plan.md) and [tasks.md](tasks.md). This slice adds `plan-slice-3.md`, [tasks-slice-3.md](tasks-slice-3.md) and [quickstart-slice-3.md](quickstart-slice-3.md) beside them. Its research decisions and record shape are short, so they live in this plan instead of separate `research` and `data-model` files.

## Summary

When the gateway hits an unhandled fatal error, write one bounded, redacted crash record before Sentry flush and exit. After the replacement task starts, read the record into the event store once and only then truncate the journal. Prove on a throwaway replica of the Swarm definition that 20 single abrupt exits each return authenticated RPC and both fixture connections within 30 s, and record the time per stage.

## Technical context

- TypeScript, Node `>=22.12.0`, pnpm, gateway `origin/DEV 709e0ea84ca` at planning time. Local gates are focused `pnpm vitest run <files>` and `pnpm tsgo`. Never run root `pnpm test` on this machine. Both full Linux Node shards run in CI on the exact PR head.
- Journal: the existing `src/events/crash-journal.ts` (`<stateDir>/crash-journal.jsonl`, 1 MB cap). Reader: `initEventSystem` in `src/events/emitter.ts`, started at boot from `src/gateway/server.impl.ts`. No schema change; the event store already indexes `correlation_id`.
- Supervisor: Swarm task history. `deploy/swarm/stack.yml` runs one replica per gateway with `restart_policy` `condition: any`, `delay: 10s`, `max_attempts: 3`, `window: 2m`, host-mode port 18789 and a 120 s healthcheck `start_period`.
- Interrupted turns: `recoverInterruptedTurns` in `src/agents/in-flight-turns/recovery.ts` already apologizes and deletes rows from earlier instances without running the turn again. This slice keeps that behavior and adds proof.
- Trial host: a throwaway `docker:dind` container on the developer laptop. The laptop's own Docker stays out of Swarm mode. No netcup, hub database, real WhatsApp number or message send, and no Protopi dev gateway.

## Constitution check

| Gate | Application |
| --- | --- |
| Spec before code, evidence and acceptance | Reviewed spec 162 on meta `dev`. T001 is a stop gate against the code. Every task cites FR-07/SC-4 and carries its own test or trial evidence. |
| Slice-scoped delivery | One draft PR to `DEV`. No watchdog, hang recovery, repeated-crash handling, cold pull or provider guarantee. The sibling hang-detector slice owns liveness and the healthcheck lines in deploy files. |
| Security and data | The crash record is redacted with the default redaction patterns and bounded before it reaches disk. Synthetic orgs and fixture state only. Owner merge gate stays. |

## Decisions

| Question | Decision | Why |
| --- | --- | --- |
| Where to write | One helper in `crash-journal.ts` that resolves the state directory itself, called from each fatal exit path. | Three files call it; none of them knows the state directory today. |
| When to write | Synchronously, after the console line and before `captureError`/`flushSentry`/`process.exit`. | A slow or hung Sentry flush cannot lose the record. |
| Which paths | `uncaughtException` in `src/index.ts` and `src/cli/run-main.ts`; the fatal-code, config-error and unclassified exits in `src/infra/unhandled-rejections.ts`. | Handled, `AbortError`, provider-billing and transient-network rejections keep running and write nothing. |
| Redaction | `redactSensitiveText(text, { mode: "tools" })` with the default patterns. | Avoids loading config inside a crash handler. Default patterns already cover tokens, keys and bearer headers. |
| Bounds | Message ≤ 2 KB and stack ≤ 8 KB, each cut after redaction. The existing 1 MB journal cap stays. | One record stays small; a crash loop cannot fill the disk. |
| Read once | Each record gets an `id`. Boot inserts it with `correlationId = id`, skips ids already stored, then deletes its claim on the journal. | A crash between insert and delete does not duplicate history. Today the file is truncated even if inserts fail. |
| Gateway cannot write | No new code. Swarm keeps the task ID, exit code and state-change timestamp; the trial reads them with `docker inspect`. | The spec allows the supervisor record when the gateway cannot write (for example `SIGKILL`). |
| Second writer | The journal is claimed by rename before replay, so a second writer is never truncated away. Any event name passes through. | The hang detector (meta #1261) will append `gateway.hang.killed` entries in the same shape from a watchdog thread. |
| Outbound leases after replacement | A delivery-queue lease records the owner's `/proc` start time beside its PID. A live PID with a different start time is a different process, so the lease is stale and reclaimed through the existing path. Leases without a start time keep the PID-only check; the `.acquire` gate stays fail-closed. | Swarm gives the replacement gateway the same PID as the crashed one. The trial showed recovery refusing the dead owner's lease on every boot ("held by live pid 52"), which breaks "reload outbound work from durable intent". Two gateways never share a state volume (stop-first updates, `slot-switch.sh`), so a foreign owner is always dead. |
| Readiness, config, timers | Keep last-good config, quarantine, readiness prerequisites and cron behavior as they are. Change boot order only if the trial misses 30 s. **Outcome (10 Dec):** the first trial missed (34–41 s). A CPU profile showed jiti re-transpiling about 1,900 plugin files on every replacement boot, because its cache lived in the container's `/tmp`. The fix was to move the cache to `<stateDir>/cache/jiti`; boot order is unchanged. | The spec asks for measured timings, not a rewrite. |

## Crash record

One JSON line in `<stateDir>/crash-journal.jsonl`:

| Field | Value |
| --- | --- |
| `id` | Random UUID, used as `correlationId` on replay |
| `category`, `severity` | `gateway`, `critical` |
| `event` | `gateway.crash.uncaught_exception` or `gateway.crash.unhandled_rejection` |
| `message` | Redacted, ≤ 2 KB |
| `metadata` | JSON string with redacted `stack` (≤ 8 KB) and `pid` |
| `timestamp` | Epoch ms at write |

Older lines without `id` still replay, without deduplication.

## Delivery

1. T001 stop gate against the code. If the three paths or the uncalled journal differ from the spec, stop and report.
2. Bounded redacted writer and the three call sites, with focused tests.
3. Replay acknowledges by id before deleting its claim, plus a no-turn-replay test.
3a. Prove the delivery-lease PID reuse on the replica, then fix lease identity.
4. Swarm replica trial per [quickstart-slice-3.md](quickstart-slice-3.md). Record the worst case and each stage.
5. Rebase onto current `DEV`, run both Linux Node shards on the exact head, run `pnpm build` then `pnpm release:check`, and report. Do not merge.

Implementation lives in `src/events/crash-journal.ts`, `src/events/emitter.ts`, `src/index.ts`, `src/cli/run-main.ts`, `src/infra/unhandled-rejections.ts` and the delivery-queue lease files in `src/infra/outbound/`, with tests beside them. The trial harness lives under `deploy/swarm/crash-trial/` and is never used by production deploys.
