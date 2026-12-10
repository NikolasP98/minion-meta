---
id: 2026-12-10-gateway-ledger-fast-upload
title: Gateway message ledger uploads faster, with live messages first
status: approved
created: 2026-12-10
updated: 2026-12-10
repos: [minion]
effort: S
source: wa-sync-rate-2026-12-10
---

# Gateway message ledger uploads faster, with live messages first

## Request

Owner, 10 Dec 2026: "after measuring the current sync, lets make the parameters configurable and
optimize for faster loading." Follow-up answers: "Yes, merge when green"; "yes, resend on dev,
make sure no dupes are saved, though."; hub card totals "Yes, as a follow-up".

Built in gateway PR [NikolasP98/minion-ai#409](https://github.com/NikolasP98/minion-ai/pull/409)
(base `DEV`). The build followed the coordinator's brief and the measurement report instead of a
Spec Kit spec. This page records the decision, the numbers, and the rollback.

## AS-IS (measured on the Protopi dev gateway, read-only)

- The uploader in `src/infra/message-ledger-flusher.ts` posts one batch of 100 outbox rows every
  10 s (`setInterval`), so the rate is fixed at 600 rows/min. Each request takes about 1–2 s;
  gateway CPU was 0.09%.
- The 10 Dec history import queued 83,507 rows. 49.5k of them (59%) re-sent messages the hub
  already had. For account …663 the outbox held 285,134 rows but only 120,025 distinct client IDs.
- The claim is one FIFO queue (`ORDER BY id`), so a live message waits behind the whole backlog.
- Each re-send is a no-op `ON CONFLICT` update on the production database. It also writes the
  payload's `agent_id` and `session_key`, so a history copy without them clears the routing of a
  message the hub had already routed.

## TO-BE

- A message the hub already acknowledged is not queued again, unless the new copy adds a
  `senderName`. That copy keeps the acknowledged agent and session.
- While rows are pending, batches run back to back with one request in flight. Failures keep
  today's per-row backoff.
- Live rows are claimed before history and import rows.
- Five settings control the upload. A one-minute log line shows the rate, and the hub card's
  snapshot carries `acknowledgedLastMinute`.
- Invariant: the hub never stores a duplicate (`messages_org_client_id_uniq` on
  `org_id, client_id`), and no hub change is needed.

## Settings

| Variable | Default | Clamp | Today |
|---|---|---|---|
| `MINION_MESSAGE_LEDGER_FLUSH_INTERVAL_MS` | 10000 | 1000–300000 | 10000 |
| `MINION_MESSAGE_LEDGER_FLUSH_BATCH_SIZE` | 250 | 1–1000 | 100 |
| `MINION_MESSAGE_LEDGER_FLUSH_DRAIN` | on | boolean | off |
| `MINION_MESSAGE_LEDGER_FLUSH_MIN_GAP_MS` | 250 | 0–60000 | n/a |
| `MINION_MESSAGE_LEDGER_SKIP_RESENT` | on | boolean | n/a |

The hub ingest route has no row or body limit of its own. The limits are Vercel's 4.5 MB request
body and Postgres's 65,535 bind parameters per statement (20 columns per row, so about 3,276 rows).
A batch of up to 1,000 rows, capped at 3 MB of payload, stays under both.

## Measured before and after

Harness `src/infra/message-ledger-upload.harness.test.ts`: fake clock, stub ingest answering in
1–2 s, and 40,000 history rows, 85% of them re-sends; a live message every 30 s.

| Run | Rows queued | Sent rows/min | Time to empty | Live wait avg / max |
|---|---|---|---|---|
| Today's values, one FIFO queue | 40,000 | 522 | 77 min | 2,316 s / 4,607 s |
| New defaults | 6,000 | 6,608 | 0.9 min | 7.3 s / 11.6 s |
| New defaults, skip off | 40,000 | 8,271 | 4.8 min | 3.3 s / 11.6 s |

The "today" row waits the interval after each request, so it shows 522 rows/min, against
production's 600 with the old `setInterval`.

## Measured on the dev gateway, 10 Dec

The Protopi dev gateway ran image `1eb353fd` (PR #409) with the default settings.

- **Before:** the timer capped the upload at 600 rows/min (one batch of 100 every 10 s).
- **Run:** the owner approved re-queueing 20,000 already-acknowledged rows of the account ending 663
  into the history lane, oldest first. The rows were marked pending at 09:39:21.6Z. The first
  acknowledgement came at 09:39:31.2Z and the last at 09:41:09.4Z, so 20,000 rows took 98.2 s in
  80 batches of 250. The one full minute in the run, 09:40, sent 12,000 rows.
- **Request time,** from the gateway's one-minute summary lines: about 1 s on average (826–1,038 ms
  per line) and 6.1 s at most. No batch failed, no row was retried, and the undo was not needed.
  The outbox ended with 0 pending.
- **Hub counts for that account** were 120,025 rows, 120,025 distinct `client_id` and 120,025
  distinct `message_id` both before (09:38:10Z) and after (09:42:33Z). No row was created in
  between, so the re-send saved no duplicate.

The rate is now bounded by the hub's request time, about 1 s per 250 rows, not by the timer.

Not measured:

- Live-message wait on the real gateway: no live message arrived during the run.
- Hub time per request, broken down by step.
- Production.

## Live lane and schema

Profile `outbox-v2` adds `priority INTEGER NOT NULL DEFAULT 0`; history and import rows get 1.
It also adds `idx_outbox_claim(synced, priority, id, next_attempt_at)`. The claim uses
`INDEXED BY idx_outbox_claim … ORDER BY priority, id`. A v1 ledger is upgraded in place, in one
transaction, and reaches the same catalog as a fresh one, so the Flows writer-provenance check
passes on both.

## Rollback

- Set `MINION_MESSAGE_LEDGER_FLUSH_DRAIN=off`, `MINION_MESSAGE_LEDGER_FLUSH_BATCH_SIZE=100` and
  `MINION_MESSAGE_LEDGER_SKIP_RESENT=off` to return to today's pace without a new image.
- Rolling back to the previous image works without data loss. It records and uploads normally, and
  new rows land in lane 0. Its v1 profile check fails on the v2 catalog, though, so Flows writes to
  the shared ledger are refused until you stop the gateway and run
  `DROP INDEX IF EXISTS idx_outbox_claim; ALTER TABLE outbox DROP COLUMN priority;`
  (`MESSAGE_LEDGER_ROLLBACK_SQL`). That restores the exact v1 catalog (tested).

## Out of scope

The hub card totals (a follow-up), pruning acknowledged rows (skip-resent depends on them),
parallel requests, and any hub change.

## Definition of done

- Gateway PR #409 merged to `DEV` with green checks and a full `workflow_dispatch` run.
- After the deploy, the one-minute summary on Protopi shows the re-queued rows draining at several
  thousand rows/min with `pendingLive` at 0–1. The hub's total rows and distinct client IDs for the
  account are unchanged.
