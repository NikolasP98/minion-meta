---
id: 2026-12-06-pos-existing-appointment-followups
title: "POS ↔ existing appointment: the gaps spec 133 leaves (agenda tray, agenda package draw, issuedTwice)"
status: draft
created: 2026-12-06
updated: 2026-12-06
repos: [minion_hub]
source: specs/133-pos-session-existing-appointment
tags: [logic, ux, handoff-sweep]
effort: M
---

# POS ↔ existing appointment: what spec 133 leaves open

Spec 133 (hub PR `fix/133-pos-session-existing-appointment`) makes the till and
the sell flow's schedule step charge the appointment a client already has. It
also stops an appointment booked after the sale from taking its supplies out of
stock a second time. These cases stay open. Coordinator decisions G1 and G2
(2026-12-06, pending owner review) put them out of scope on purpose.

## G1: the POS agenda tray and the create panel never offer the existing appointment

**AS-IS** (hub master `3ffa0557` plus the 133 branch). A sold service line
still waiting for an appointment can be booked from two more places:

- the tray on `/pos/appointments` (`scheduleLine` in
  `src/routes/(app)/pos/appointments/PageBody.svelte`);
- the sale-line mode of `AppointmentCreatePanel.svelte`.

Both always create a new appointment. Only `ScheduleStep.svelte` offers "Usar la
cita del …". The server still marks an appointment whose supplies left at the
sale, so stock is right either way. But a client who already had an appointment
for that service ends up with two on the agenda.

**TO-BE**: both places show "Usar la cita del …" first when
`GET /api/pos/tickets/:id?appointments` returns a candidate for the line's
service, and link through `POST /api/pos/tickets/:id/schedule {lineId, bookingId}`.

**DELTA**: UI only. The endpoint and the rules already exist. Each place needs a
FigCraft frame first. Anchors: `TODO(handoff)` at both sites.

## G2: an agenda booking for a session already drawn at the counter draws a second one

**AS-IS**, a concrete failing example:

1. At the counter, the cashier charges "Botox" with "Cobrar sesión" for a client
   with a 3-session package and no appointment. One session is drawn, and the
   line has a `redemptionId` and no `bookingId`.
2. Reception books the visit from the agenda (not from the sale's schedule step)
   and picks the package in the form.
3. `bookOccurrenceInTx` (`scheduling-bookings.service.ts`, the
   `redeemSessionInTx` call) draws a second session for the same visit.
4. The counter line still reads "pendiente" in the schedule step and in
   `/pos/accounts`, and the agenda shows the booked session. The package now
   shows 2 of 3 used for one treatment.

**TO-BE**: an agenda booking for a client who has a drawn but unbooked counter
session for that service offers to use that session (link the line) instead of
drawing a new one.

**DELTA**: needs a spec. The agenda form has no notion of a sale line today.
Anchor: `TODO(handoff)` above the `redeemSessionInTx` call.

## G3: list and correct the `issuedTwice` cases

Coordinator decision C2(a): "Usar la cita" on a package-session or bundle line
can choose an appointment that was already completed with its own stock
movement. The link records `metadata.issuedTwice {ticketId, humanId, lineId, at}`
on the booking and moves no stock. These supplies were taken out twice and need
a stock correction by hand. To list them for one organisation:

```sql
select id, start_time, metadata->'issuedTwice' as sale
from sched_bookings
where org_id = $1 and metadata ? 'issuedTwice'
order by start_time;
```

**TO-BE** (optional): a "Ajustes pendientes" row in Stock that lists them and
offers the reversing entry.

## G4: a session drawn at the counter on a line linked to a booking that drew its own

**AS-IS**: a cart line with a session drawn at the counter (`redemptionId`) is
linked to an appointment that had already drawn its own package session at
booking time. The visit then holds two sessions. `billSessionOnCart` avoids
this for the usual flow by converting the appointment's line instead. The
server does not refuse it.

**TO-BE**: submit refuses a counter-drawn redemption on a line whose booking
already holds a live redemption, or reverses one of them.

## Out of scope

Price changes, credit notes, the reminders pipeline.

## Definition of done

G1: both places show the candidate first, with a mounted test and a FigCraft
frame. G2: no second session for the example above, with a service test.
G3: the SQL above runs from a page or a script the owner can use. G4: refusal
or reversal, with a service test.
