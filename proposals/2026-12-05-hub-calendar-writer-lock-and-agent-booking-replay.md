---
id: 2026-12-05-hub-calendar-writer-lock-and-agent-booking-replay
title: "Calendar writers share one lock; a retried agent booking returns the first one"
status: draft
created: 2026-12-05
updated: 2026-12-05
repos: [minion_hub]
tags: [data]
effort: M
source: minion-backend-ddia-review-2026-12-05
---

# Calendar writers share one lock; a retried agent booking returns the first one

Findings 1 and 2 of the backend architecture review of 2026-12-05 (Kip memory,
`minion-backend-ddia-review-2026-12-05.md`). The owner approved building both: "Yes, build
both", as pull requests, no merge. Code anchors below are hub master `029877d2b`.

This closes the "Global calendar writer exclusion" boundary recorded in
[2026-11-06-agent-transcript-evals-and-runtime-improvements](2026-11-06-agent-transcript-evals-and-runtime-improvements.md).

## 1. Two bookings can take the same slot

**AS-IS.** Every calendar writer reads the resource's free time and then writes, at READ
COMMITTED, with no lock other writers take: create (`bookOccurrenceInTx` →
`prepareOccurrenceInTx`, busy read at `scheduling-bookings.service.ts:382`), human reschedule
(`rescheduleBookingInTx`, `findBookingConflicts` at `:1520`), merge (`groupBookingWith`
`:2284`), group move (`moveGroup` `:2395`), separate (`ungroupBooking` `:2476`) and add-service
(`addServiceToVisit` `:2711`). Only the assistant reschedule locks, with `select … for update`
on the target resource row (`:1658`), which no other writer takes. Two concurrent writers can
both see the slot free and both commit: the WhatsApp agent books 10:00 with a doctor while
reception drags another patient onto 10:00 with the same doctor.

**TO-BE.** Any two writers that check the same resource's free time run one after the other.
The second one sees the first one's booking and gets the usual answer (`SlotUnavailableError`
for a create, `BookingConflictError` for a move). Invariants that do not change: a write with
`overrideConflicts` (the calendar's "Move anyway", the walk-in override) still lands on top of
an existing booking and takes no lock; read-only previews take no lock; the assistant's
same-target replay stays a receipt.

**DELTA.**
- One helper, `lockResourcesForWrite(tx, orgId, resourceIds)`: a transaction-scoped advisory
  lock per `(org, resource)`, taken in ascending id order, same shape as `lockStockWrite`.
- Called on every write path above before its free-time read when conflicts are not
  overridden, and in the assistant reschedule in place of its row lock.
- One lock order everywhere: booking-row locks first (the human reschedule now locks its own
  row too), then resource locks ascending.
- Proof: a two-connection PostgreSQL test in the hub's disposable-PostgreSQL lane. Two creates
  for one resource and start: one succeeds. A create racing a human reschedule, and a create
  racing an assistant reschedule: one succeeds. An overridden create: both succeed. A preview
  does not wait. Two transactions locking the same resources in opposite input order both
  finish. The race tests fail on master.

**Cost.** Writers to the same resource wait for each other for the length of one booking
transaction; writers to different resources do not wait. The PR states the measured test
timing; no production figure is claimed.

## 2. A retried agent booking books twice or fails

**AS-IS.** The gateway's hub tools give up after 30 s and report `outcome: "unknown"`; the model
may call the tool again. `/api/gateway/actions/booking-create` accepts no request id, so the
retry is a new booking: on another resource when one is free, otherwise (after item 1) a 409
that tells the model the booking failed.

**TO-BE.** A repeated agent booking for the same contact, service and start returns the
booking that already exists, with `replayed: true`, and creates no row. A different payload
under the same key (another start or service) is a new request and is checked normally. A
call with neither contact nor phone behaves as today.

**DELTA.** An input flag only the agent route sets. With it, `bookOccurrenceInTx` looks for a
live booking with the same contact (else the normalized phone), event type and start after
item 1's lock and before the free-time read, and returns it. Proof: sequential and concurrent
repeats give one row and one id; a different start for the same contact books a second one.

## Out of scope

- A database exclusion constraint on `sched_bookings`: it would also refuse the overlaps staff
  make on purpose, because the override is not stored on the row.
- SERIALIZABLE isolation for these transactions: every caller would need to retry on 40001.
- Status changes that re-activate a cancelled booking (`setBookingStatusInTx`) do not check
  free time today and are not changed here.

## Definition of done

Two hub pull requests (item 1, then item 2 on top of it) with green CI, each with the proof
above; nothing merged without the owner.
