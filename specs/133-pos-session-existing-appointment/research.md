# Research: spec 133

All facts below were read on hub `origin/master` `89397baa` (2026-11-19) or queried read-only on prod.
Code anchors re-checked on hub master `3ffa0557` on 2026-12-06 (no prod reads); see the re-check section in [spec.md](spec.md).

## R1 — Why the duplicate happened

- **Decision**: fix it at the cart, before submit, and add the schedule-step and server guards as safety nets.
- **Evidence**: `billSession` (`src/routes/(app)/pos/sell/PageBody.svelte:480-521`) always prepends a new line:
  `{ unitPrice: 0, bookingId: next.bookingId, redemptionId: next.id }`. A session drawn at the counter has
  `bookingId: null`. The appointment's own line stays in the cart.
  - Tickets 00161: the paid booked line was removed by hand, and the new line reached submit unlinked.
- **Rationale**: once a line has its `bookingId` at submit, existing rules already do the right thing:
  - `resolveIssueLinesTx` returns `false` for any line with `bookingId` (pos.service.ts:1064);
  - `isPendingScheduling` hides it from the schedule step.

  So the smallest complete fix is getting the link onto the line early.
- **Alternatives rejected**:
  - (a) Never issue a redeemed line at the sale. This would break a walk-in session performed on the spot, which spec 120 deliberately issues at the sale.
  - (b) Repost the sale after linking. That tool (`repostTicketStock`) was removed by spec 124.

## R2 — "Matching appointment" and "already charged"

- **Decision**: an appointment matches a cart or ticket line when all of these hold:
  - same org;
  - `sched_bookings.product_id = line.fin_product_id`;
  - same client: `party_id` = the sale's party, or the booking has no party and `crm_contact_id` = the sale's CRM contact;
  - status not in `cancelled`, `rejected`, `no_show` (the same set as `RELEASING`, scheduling-bookings.service.ts:1149);
  - `start_time` within ±30 days of now;
  - no **service** line of a `submitted` ticket points at it.
- **Evidence**:
  - Product lines legitimately share a booking: in POS-2026-00161 the gift "Faja M" sits on the appointment. So "already charged" must look at `kind = 'service'` lines only.
  - Void tickets have `status = 'void'`.
  - Completed appointments must stay matchable: the incident's appointment was completed at 18:22, before the 18:36 charge.
  - All 610 FACES appointments carry `product_id` (prod, 2026-11-19), so matching by service never misses for lack of it.
- **Alternatives rejected**:
  - Matching by event type: an event type can sell several products.
  - No time window: 57 stale FACES appointments (3 Oct to 7 Nov) would be offered.

## R3 — Concurrency: two cashiers, one appointment

- **Decision**: in `submitTicket` and in the link-existing path, take `select … from sched_bookings where id = $1 for update` before checking "already charged", then write the line. No new index or constraint.
- **Evidence**: `pos_ticket_lines` has no index on `booking_id` (prod `pg_indexes`, 2026-11-19).
  - A unique partial index would also need to exempt product lines and void tickets. Void lives on the ticket, not the line, so an index can't express it.
- **Rationale**: the row lock serializes the two claims. The second claim sees the first line and is refused with "Esta cita ya se cobró en POS-…".
- **Alternatives rejected**: a unique index `(booking_id) where kind = 'service'`. It would wrongly block re-charging after a void, and it needs a migration.

## R4 — Where the cart gets the appointments

- **Decision**: add `appointments: { bookingId, productId, startTime, status }[]` to the client account detail.
  - The sell page already fetches it whenever a customer is set (`sell-session.svelte.ts:379`, `GET /api/pos/accounts/party:<id>` → `getClientAccountDetail`).
  - Capped at 20 rows, soonest first.
- **Rationale**: no new route, so no RBAC or route-contract change, and no extra round trip. `/pos/accounts` ignores the new field.
- **Alternative rejected**: a new `GET /api/pos/appointments?partyId=`. It needs a new route manifest and gate for the same data.

## R5 — Where the schedule step gets candidates, and how it links

- **Decision**:
  - `getTicket` adds `candidates` (the matching appointments) to each pending service line.
  - `POST /api/pos/tickets/:id/schedule` accepts an optional `bookingId`. When present, `bookAndLinkTicketLine` validates it (R2), locks it (R3), claims `booking_id is null` on the line, and returns `{ booking, created: false, linked: true }`. It creates no booking and opens no accrual.
- **Rationale**: the step already reads the ticket and already posts to `/schedule`, so this is the same call with one more field.

## R6 — Supplies that already left at the sale: mark the appointment (revised 2026-12-06)

- **First decision (2026-11-19)**: skip `accrueForBooking` for a redeemed or bundle line. **Not enough on master `3ffa0557`**: with no open reservation, `ConsumptionConfirmDialog` falls back to the service's default recipe and posts it, and `realizeAccrualsInTx` issues it (spec.md, re-check section).
- **Decision (coordinator C1/C2, 2026-12-06)**:
  - "Left at the sale" is decided at link time by `lineIssuedAtSaleInTx` (pos.service.ts): the line is a service line, redeemed or a bundle, and the sale's live stock movement holds every stock item of the line's recipe. Re-deriving from the movement, not from the line's shape alone, keeps a line that was linked at submit (nothing issued at the sale), whose appointment was later cancelled, from being marked.
  - `bookAndLinkTicketLine` writes `metadata.issuedAtSale = { ticketId, humanId, lineId, at }` on the appointment in the same transaction as the line claim. A new appointment skips `accrueForBooking`; an existing one has its open reservation released after commit (fail-soft, like the accrual).
  - Already completed appointment with its own movement: also writes `metadata.issuedTwice = { ticketId, humanId, lineId, at }`. No stock movement.
  - `realizeAccrualsInTx`, for `source = 'booking'`: when the appointment carries a live mark (its sale is not void and the line still points at it) and no movement exists yet, it releases the open rows and issues nothing, even when the caller sent lines. It returns `issuedAtSale: humanId`. This covers the dialog, the status patch and the assistant.
- **Rationale**: one server authority at completion, so no completion path can bypass it; the reservation release is bookkeeping only.
- **Listing the `issuedTwice` cases**: `select id, start_time, metadata->'issuedTwice' from sched_bookings where org_id = $1 and metadata ? 'issuedTwice'`.

## R8 — The mark through reschedule, service change, sale swap and void

- **Reschedule / move**: every metadata write on `sched_bookings` merges (`||`) or strips only the group keys (scheduling-bookings.service.ts ~2228, ~2240, ~3190), so the mark survives.
- **Service change** (`updateBooking` with a new event type): keeps metadata. A reservation opened later through the accrual route is released by the completion guard.
- **Sale swap (spec 124, S3)**: `planSaleVariant` re-derives the sale's stock through `resolveIssueLinesTx` and refuses on drift. A line linked after the sale would no longer count as issued and the swap would refuse with `stock_drift` (already true on master for any redeemed line booked after its sale). Decision: `resolveIssueLinesTx` counts a line whose appointment's mark names that line as issued at the sale.
- **Void (S4)**: the void cancels the sale's whole movement. Decision: after the void, for each appointment whose mark names this sale, clear the mark (and `issuedTwice`), then:
  - live appointment: reopen its released reservation rows, or accrue if it had none, so completion takes the supplies once;
  - completed appointment with no movement of its own: realize its recipe now, so the treatment that was performed keeps its consumption;
  - completed appointment with its own movement (the `issuedTwice` case): nothing; the void removed the second deduction.
- **Rationale**: the supplies leave exactly once in every order of events.

## R7 — Server validation at submit

- **Decision**: for each line with `bookingId`:
  1. lock the booking (R3);
  2. refuse when it is missing or in another org, belongs to another client (`booking_other_client`), is cancelled or rejected (`booking_dead`), or a **service** line already charges it (`booking_already_charged`, message names the ticket).
- **Evidence**: today the client's `bookingId` is inserted unvalidated (pos.service.ts:2505).
  - The agenda handoff sends the booking's own id, so legitimate sales pass.
  - Product lines on a booking skip the "already charged" check; they only need org and client.
