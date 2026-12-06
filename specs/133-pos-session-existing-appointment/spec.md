---
id: 133-pos-session-existing-appointment
title: Charging a service the client already has an appointment for (no second appointment, no stock at the sale)
stage: spec
status: draft
verdict: pending
pass: 1
created: 2026-11-19
updated: 2026-12-06
repos: [minion_hub]
tags: [ui, data]
related: [120-till-corrections]
---

# Feature Specification: Charging a service the client already has an appointment for

**Feature Branch**: `fix/133-pos-session-existing-appointment` (hub, base `master`)

**Created**: 2026-11-19

**Status**: Draft

**Input**: Owner, 2026-11-19: "go on with this item", for the item "Code fix: charging a package session at the till must not create a duplicate appointment, or deduct at the sale, when the client already has one."

## AS-IS (observed 2026-11-18/19, prod read-only, hub `origin/master` `89397baa`)

### The incident: POS-2026-00161 (FACES, 2026-11-18)

1. The client had an "Afinamiento Facial (individual)" appointment at 17:15, booked on 11-02 as an ordinary appointment (no package). It was completed at 18:22, which issued 6 ml of Ácido Desoxicólico (STE-2026-00689).
2. At 18:36 the sale was charged from that appointment, and its product line (Faja M) carries the appointment.
3. The client pays with a package session. "Cobrar sesión" (`billSession`, `src/routes/(app)/pos/sell/PageBody.svelte` ~480 on master `3ffa0557`) does not reuse the cart's line that already carries the appointment. It **adds a new line** at price 0, with the redemption and with the redemption's appointment. A session drawn at the counter has no appointment, so the new line has none. The ticket kept the new line and not the appointment's service line.
4. At submit, an unlinked redeemed line issues its recipe at the sale (spec 120 rule, `resolveIssueLinesTx`, `src/server/services/pos.service.ts` ~1049-1066 on `3ffa0557`). That was a second 6 ml (STE-2026-00690).
5. The post-sale schedule step (`ScheduleStep.svelte`) lists every service line with no appointment as "pending". The cashier booked it, and `bookAndLinkTicketLine` (`src/server/services/scheduling-bookings.service.ts` ~844 on `3ffa0557`) created a **second appointment at the same hour**. It also opened a third 6 ml reservation (`accrueForBooking`), which completing that appointment would have issued.
6. Repaired by hand on 11-19: the line was relinked to the real appointment, the duplicate was cancelled, and the stock was squared by count adjustment STE-2026-00694.
   On 12-04 the sale's stock was reposted for a Faja catalog fix (STE-2026-00807), and STE-2026-00808 compensated the reversed 6 ml (from the 2026-12-04 count session).

### Scale

- Of the FACES service lines booked from the schedule step after their sale (97), **2** created a second appointment while the client already had one for the same service within ±3 days:
  - POS-2026-00161: above.
  - POS-2026-00116 (11-05): new appointment 12:45, completed; the original 12:15 is still "accepted".
- Query recorded in the 2026-11-19 session log. Only FACES uses the till.

### Two more gaps found on the way

- `submitTicket` stores each line's `bookingId` exactly as the client sent it (`pos.service.ts` ~2505 on `3ffa0557`). Nothing checks that the appointment is in the same organization, belongs to the same client, is not cancelled, or is not already charged on another sale.
- The schedule step offers only "book a new appointment". It never shows that the client already has one for that service.

### Re-check on hub master `3ffa0557` (2026-12-06, code only, no prod reads)

The incident path is unchanged on master: `billSession` still prepends a new line, `submitTicket` still stores `bookingId` unvalidated, and `bookAndLinkTicketLine` still books and reserves for any pending line.

**Where a sale line gets an appointment:**

| # | Path | Covered here |
|---|---|---|
| A1 | Sell page, step "Agenda los servicios" (`ScheduleStep.svelte`) → `POST /api/pos/tickets/:id/schedule` → `bookAndLinkTicketLine` | Yes: US3, US4 |
| A2 | `/pos/appointments` tray: a paid line dragged or picked onto the calendar (`PageBody.svelte` `scheduleLine`) → the same endpoint | Server rules only (FR-005, FR-006) |
| A3 | `/pos/appointments/new?ticketId=&lineId=` (from `/pos/accounts`) → `AppointmentCreatePanel` in sale-line mode → the same endpoint | Server rules only |
| A4 | Agenda bookings not tied to a sale line: agenda create panel, series, visit groups, public page, assistant (`createBooking`, `createBookingSeries`, `createBookingGroup`) | No (out of scope) |

**Where a sale line takes stock:**

| # | Path | Covered here |
|---|---|---|
| S1 | Submit → `postTicketStock` → `resolveIssueLinesTx`: product lines, and unlinked service lines that are a package session or a bundle | Yes: US1, US2 link the line before submit |
| S2 | Appointment completion → `realizeAccruals` (complete route with `ConsumptionConfirmDialog`, status patch, assistant) | Yes: FR-005 |
| S3 | Spec 124 sale swap re-derives the sale's stock through `resolveIssueLinesTx` | Unchanged |
| S4 | Void reverses the sale's stock entry | Unchanged |

**Changes since 2026-11-19 that touch this feature:**

- **Completion without a reservation still takes stock.** When an appointment has no open reservation, the completion dialog (`ConsumptionConfirmDialog.svelte`) falls back to the service's default recipe and posts it; `realizeAccrualsInTx` issues it. Skipping the reservation alone (research R6 as first written) does not stop the second deduction.
- Cancelling or rejecting an appointment now unlinks its paid service lines, which return to the tray (`setBookingStatusInTx`). An unlinked line no longer counts as "charging" that appointment.
- Calendar writers share one resource lock (hub #789). Linking an existing appointment moves no slot, so it only needs the appointment row lock (research R3).
- Automatic cash register (spec 148): a sale can open the shift itself. No effect here.
- Record locks (spec 140) cover purchase corrections only; linking a line after the sale is not gated by them.
- The "Préstamos" warehouse (FACES, 12-04) is not the default warehouse. Sale issues and reservations use the default warehouse, so it is unaffected.
- Hub #721 (spec 144, stock engine) shares only `messages/en.json` and `messages/es.json` with this feature.

## TO-BE

- **Package session on an appointment's line**: "Cobrar sesión" on a cart that already holds a line for the same service with an appointment turns **that line** into the package session. The line keeps the appointment, its price becomes 0 (priced by the package), and it carries the session. No second line is added.
- **Charge the appointment that exists**: a service line in the cart with no appointment, whose client has a matching appointment, shows one action on that line: **"Cobrar la cita del 18/11 17:15"**. Choosing it links the line to that appointment before the sale is charged.
  - Matching appointment: same service, same client, not cancelled, not rejected, not a no-show, not already charged on another live sale.
  - If several match, the line offers the closest one in time and lists the others.
  - The cashier may ignore the action and charge without an appointment (a real second visit).
- **After the sale**:
  - A line charged with its appointment issues nothing at the sale. Its supplies leave when that appointment is completed (spec 120), or have already left if it was completed before the charge.
  - Such a line never appears in the schedule step.
- **Schedule step**: for a pending line whose client already has a matching appointment, the step shows **"Usar la cita del 18/11 17:15"** as the first action, above "Agendar nueva". Using it links the line to the existing appointment; no appointment is created. Completed appointments are offered too (coordinator decision C2).
- **Supplies that already left at the sale** (a package session or a bundle charged without an appointment): when such a line gets an appointment after the sale, new or existing, through any path that calls the schedule endpoint (A1–A3):
  - the appointment is **marked** in its metadata (`issuedAtSale`: sale id and number, line id, time);
  - a new appointment opens no reservation, and an existing one has its open reservation released;
  - completing a marked appointment issues nothing, whichever way it is completed (dialog, status change, assistant);
  - the completion dialog shows one line, **"Los insumos ya salieron con la venta POS-…"**, in place of the recipe rows. This line is not in the FigCraft demo (coordinator decision C1, Storybook story for the owner).
  - If the existing appointment was **already completed** with its own stock movement, the second deduction has already happened. The link still goes ahead, and the appointment also records `issuedTwice` (sale, line, time) so the cases can be listed for a stock correction. No stock movement and no new UI for it in this change.
- **The mark follows the sale**:
  - Rescheduling or moving the appointment keeps the mark (metadata is merged, never replaced). Changing its service keeps it; a reservation opened later is released at completion.
  - The spec 124 sale swap re-derives the sale's stock and counts a marked line as issued at the sale, so the derivation still matches the live movement.
  - Voiding the sale reverses its stock and clears the mark. A live appointment gets its reservation back and takes the supplies when completed. A completed appointment that issued nothing (because of the mark) takes them at the void, so they are neither left un-reversed nor reversed twice.
- **Server check**: a sale line's appointment must belong to the same organization and the same client. It must not be cancelled or rejected, and must not be linked to a line of another live sale. Otherwise the sale is refused with a message that names the appointment and says what to do ("Esta cita ya se cobró en POS-…; ábrela desde la agenda").

**Invariants**:

- One treatment, one appointment.
- A treatment's supplies leave stock exactly once: at the sale when no appointment exists at the sale, otherwise at the appointment's completion. An appointment given after the sale to a line whose supplies already left is marked and issues nothing.
- A sale never points at another client's or another organization's appointment.

## DELTA

| Transition | Proof (test to add) |
|---|---|
| "Cobrar sesión" with a booked line for the grant's service: new line → that line converted (keeps appointment, price 0, session) | unit: `sell-cart` "billing a session on a booked line converts it, adds none" |
| Cart service line without appointment, client with a matching appointment: nothing → one "Cobrar la cita del …" action; choosing it sets the line's appointment | unit: matching rules (same service + client, excludes cancelled/rejected/no-show/already charged, closest first); component: action renders and links |
| Sale of a line linked before submit: recipe issued at the sale (redeemed) → nothing issued at the sale | `pos.tickets.test.ts`: redeemed line with `bookingId` → no stock line (existing rule, new case) |
| Schedule step, client already has a matching appointment: only "book new" → "Usar la cita del …" first; using it links, creates none | server: link-existing path stamps `booking_id`, no booking insert, no reservation; component: action order |
| Schedule step books new for a redeemed/bundle line: reservation opened, completion issues again → appointment marked, no reservation, completion issues nothing | `scheduling-bookings-ticket-link.test.ts`: redeemed line → no accrual, `issuedAtSale` set; `stock-accruals` realize on a marked booking → no entry, open rows released, even with dialog lines |
| "Usar la cita" for a redeemed/bundle line: existing reservation kept → released and marked; completed appointment → `issuedTwice` recorded | `scheduling-bookings-ticket-link.test.ts`: link-existing on live and on completed booking |
| Completion dialog for a marked appointment: recipe rows → one line "Los insumos ya salieron con la venta POS-…" | mounted test + Storybook story |
| Sale swap (spec 124) on a sale with a marked line: `stock_drift` → derivation matches | `pos` swap test: marked line counts as issued at the sale |
| Void of a sale with a marked line: appointment takes nothing ever → mark cleared, reservation back (live) or issued once at the void (completed without own movement) | void test: both booking states |
| Submit with a foreign, cancelled, other-client or already-charged appointment: stored as sent → refused with a next-step message | `pos.tickets.test.ts`: four refusal cases, sale and money unchanged |

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Charge a package session on the appointment (Priority: P1)

The client arrives for her appointment and pays with a package session. The cashier opens the sale from the agenda and presses "Cobrar sesión". The appointment's line becomes the session at price 0. The sale has one service line linked to the appointment, nothing is deducted at the sale, and no schedule step appears.

**Why this priority**: this is the exact path of the incident, and it double-counts stock today.

**Independent Test**: charge from an appointment, bill a session, and submit. The ticket has one service line with both the appointment and the session, and no stock movement for that service.

**Acceptance Scenarios**:

1. **Given** a cart opened from an appointment for service S, **When** the cashier bills a session of a package for S, **Then** the cart has one line for S at 0 with the appointment and the session.
2. **Given** that cart, **When** the sale is charged, **Then** no supplies of S are issued at the sale and the schedule step lists nothing for S.
3. **Given** a cart with no line for S, **When** the cashier bills a session, **Then** a new line is added as today.

### User Story 2 — Charge the appointment that already exists (Priority: P1)

The cashier rings the service from the catalog, not from the agenda, for a client who has an appointment for it. The line shows "Cobrar la cita del 18/11 17:15". One click links it.

**Independent Test**: a client with an appointment for S; add S from the catalog; the action appears; choose it; submit. The line is linked and no new appointment exists.

**Acceptance Scenarios**:

1. **Given** a client with an uncharged appointment for S, **When** S is added to the cart, **Then** the line offers "Cobrar la cita del <date time>".
2. **Given** the client's only appointment for S is cancelled, a no-show, or already charged, **When** S is added, **Then** no action appears.
3. **Given** two matching appointments, **When** S is added, **Then** the closest one is offered and the other can be chosen.
4. **Given** the action is ignored, **When** the sale is charged, **Then** it behaves as today (schedule step offered).

### User Story 3 — The schedule step offers the existing appointment (Priority: P2)

After a sale whose service line has no appointment, the schedule step shows "Usar la cita del …" first when one matches. Using it links the line, books nothing, and leaves stock untouched.

**Acceptance Scenarios**:

1. **Given** a pending line and a matching appointment, **When** the step opens, **Then** "Usar la cita del …" is shown above "Agendar nueva".
2. **Given** the cashier uses it, **Then** the line is linked, no appointment is created, and no new reservation is opened.

### User Story 4 — Charge first, book later: supplies leave once (Priority: P1)

A package session charged without an appointment issues its supplies at the sale. If it is booked later (sell page step, tray or "new appointment" from accounts), the appointment is marked: it reserves nothing and its completion issues nothing.

**Acceptance Scenarios**:

1. **Given** a redeemed line charged without an appointment, **When** it is booked from the schedule step, **Then** no reservation is opened, and completing the appointment through the dialog issues nothing and shows "Los insumos ya salieron con la venta POS-…".
2. **Given** the same line, **When** "Usar la cita" links it to an existing live appointment, **Then** that appointment's open reservation is released and its completion issues nothing.
3. **Given** the existing appointment was already completed with its own movement, **When** the line is linked, **Then** the link is made and the appointment records `issuedTwice`.
4. **Given** a sale with a marked line is voided, **Then** the mark is cleared and the treatment's supplies leave stock exactly once overall.

### Edge Cases

- The appointment was already completed before the charge (the incident): linking it issues nothing more, because its supplies already left at completion.
- An appointment that is part of a series: only that occurrence is matched.
- A walk-in with no customer chosen: no matching runs until a customer is set.
- The same appointment offered on two lines of one cart: once one line takes it, the other line no longer offers it.
- An appointment drawn from a package at booking time (`package_grant_id` set): its own session is billed through the existing "drawn at booking" path, unchanged.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Billing a package session on a cart that holds a line for the same service with an appointment MUST convert that line (keep the appointment, price 0, attach the session) and MUST NOT add another line.
- **FR-002**: A cart service line without an appointment MUST offer the client's matching appointment as a single action on the line, and choosing it MUST link the line before the sale is charged.
- **FR-003**: A matching appointment MUST be the same service and the same client, not cancelled, rejected or no-show, and not linked to a line of another live sale.
- **FR-004**: The schedule step MUST offer a matching appointment first. Using it MUST link the line without creating an appointment or a reservation.
- **FR-005**: An appointment given after the sale to a line whose supplies were issued at the sale MUST be marked; it MUST NOT reserve those supplies, and its completion MUST NOT issue them, by any completion path.
- **FR-005a**: The completion dialog MUST show "Los insumos ya salieron con la venta POS-…" for a marked appointment instead of the recipe rows.
- **FR-005b**: Linking such a line to an already completed appointment MUST record `issuedTwice` on that appointment and MUST NOT move stock.
- **FR-005c**: The spec 124 sale swap MUST count a marked line as issued at the sale; voiding the sale MUST clear the mark and leave the treatment's supplies issued exactly once.
- **FR-006**: The server MUST refuse a sale line whose appointment is in another organization, belongs to another client, is cancelled or rejected, or is already linked to another live sale. The refusal message MUST name the appointment and the next step.
- **FR-007**: A sale with no appointment-matching situation MUST behave exactly as today.
- **FR-008**: Every new text MUST be translated (es, en). The new line action and step action MUST follow the design-token contract.

### Key Entities

- **Sale line**: service, price, optional appointment, optional package session.
- **Appointment**: service, client, time, status, and at most one live sale line charging it.
- **Matching appointment**: an appointment of the line's client and service that no live sale line charges and that is not cancelled, rejected or a no-show.

## Success Criteria *(mandatory)*

- **SC-001**: Charging a package session from an appointment produces one appointment and one stock deduction for the treatment, measured on the incident's path end to end.
- **SC-002**: Over the 30 days after release, sales that create a second appointment for a client who already had one for that service (±3 days) drop from 2 in the last 30 days to 0. Measured by the same query as the AS-IS scale.
- **SC-003**: A cashier links an existing appointment in one click, from the line or the schedule step.
- **SC-004**: Sales with no existing appointment keep today's steps and stock behavior; the existing till tests pass unchanged.

## Coordinator decisions (2026-12-06, pending owner review)

Kip (coordinator) decided these on 2026-12-06 after the re-check above. They are not the owner's words; the owner sees them in the PR before merging.

- **C1**: mark the appointment, release its open reservation, and make completion issue nothing for it. The completion dialog shows one line, "Los insumos ya salieron con la venta POS-…", in place of the recipe rows; a Storybook story shows it. The PR body lists it under "Visible change not in the demo".
- **C2 (a)**: "Usar la cita" offers completed appointments too and applies the mark. If the chosen appointment is already completed for a package-session or bundle line, the appointment records `issuedTwice` (sale number, line, time) for a later stock correction. No stock movement and no new UI.
- **G1**: no new UI in the `/pos/appointments` tray or the create panel (A2, A3); the server rules cover them. Recorded as a `TODO(handoff)` and a proposal.
- **G2**: agenda bookings not tied to a sale line (A4) are out of scope. Recorded as a proposal with the failing example: the paid line stays "pendiente" in the tray, and picking the same package in the agenda draws a second session.

## Assumptions

- "Same client" means the same party, or the same CRM contact when the appointment has no party, as the agenda already matches them.
- Matching looks at appointments from 30 days before to 30 days after the sale. Older appointments are almost always stale (see the 57 FACES appointments being closed by hand).
- Out of scope:
  - repairing past sales (done by hand on 11-19);
  - stamping the appointment on a counter-drawn redemption;
  - closing the 57 stale FACES appointments;
  - the duplicate left by POS-2026-00116 (its 12:15 appointment is on the clinic's closing list);
  - offering "Usar la cita" in the `/pos/appointments` tray or create panel (G1);
  - agenda bookings for a client with a paid, unbooked line (G2).

## FigCraft demo

[pos-session-existing-appointment.figcraft](pos-session-existing-appointment.figcraft), page "Spec 133 · demo", 8 frames:

1. "Cobrar sesión" from the appointment (as-is / to-be).
2. A service rung from the catalog (as-is / to-be / to-be after taking the appointment).
3. The "Agenda los servicios" step (as-is / to-be).
4. The server refusal (to-be).

The copied master frames ("Point of Sale / pos/sell", Button, Badge, IconButton) are kept on their pages as context. Mock data is fictitious ("Ana Torres").
