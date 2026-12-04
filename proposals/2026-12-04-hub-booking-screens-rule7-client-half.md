---
id: 2026-12-04-hub-booking-screens-rule7-client-half
title: "Rule 7 client half for the booking and POS calendar screens"
status: in-spec
created: 2026-12-04
updated: 2026-12-04
repos: [minion_hub]
spawned_spec: 158-booking-screens-error-messages
value: 6
effort: S
source: uiux-calibre-research-2026-12-04
---

# Rule 7 client half for the booking and POS calendar screens

Rule 7 of the hub house rules (spec 138, not yet on `dev`) says a refused
write tells the user why, and a 403 reads "your role can't do this". This proposal does the client half
on three screens.

**Owner decision (2026-12-04, verbatim):** "yes, write and review Slice B".

## Problem

When the server refuses a change in the booking drawer or on the POS and scheduling calendars,
staff see one of four things:
- a status number ("403");
- an `HTTP 403` line under the title of an error toast;
- English text written by the server;
- a fixed message that names the wrong cause. A missing permission on "remove service" reads
  "Ya está pagado, facturado o consumido".

I checked every candidate site line by line at hub `master` `d5616b95` and kept 12. The list, with
what each one shows today and the sites I dropped, is in
[spec 158](../specs/158-booking-screens-error-messages/spec.md).

## Fix

A refused write shows one localised sentence:
- 403 → "No tienes permiso para esto.";
- the refusal codes `conflict`, `referenced` and `last_service` → their own messages;
- anything else, including 404, 500 and a network failure → "No se pudo guardar el cambio.
  Inténtalo de nuevo."

The change is client only: no load function, API route or reply shape changes, and no layout
changes, so there is no FigCraft step.

Before: a receptionist whose role has `pos:create` but not `pos:edit` removes a service and reads
"Ya está pagado…". After: "No tienes permiso para esto."

## Proof plan

- Unit tests for the mapping, in both reply shapes: the scheduling shape (`error`) and the POS shape
  (`code`).
- Mounted drawer tests with mocked 403, 409 (`referenced`, `last_service`) and 500 replies, and a
  network failure.
- Mover tests, including a 403 move.
- The existing localised branches stay green.
- A click-through on a local stack bound to 127.0.0.1: remove a service and drag an appointment with
  a `pos:create`-only role; both should read "No tienes permiso para esto." If no local stack can be
  signed in to, the PR says so; production is never used.

## Overlap

- **Spec 138** (hub #693 → #698 → #700) builds the server half of rule 7. This spec reads `code`
  first, so it keeps working after #700 and does not wait for it.
- **Spec 134** (meta #1056) owns status-change errors. Those are left alone here.
- **Slice A** (appointment links) edits the same two files on other lines and lands first.

## Not covered

Two things get less specific than today:
- A switched-off scheduling module answers 403, so it will read "No tienes permiso para esto." The
  real cause is a module setting. Telling them apart needs a server code (spec 138).
- The add-service overlap dialog will no longer name the conflicting appointment. The server sends
  that name only inside English text with ISO timestamps.

Left for later:
- Sites 10 and 11 (POS calendar drop and split) and site 9 (add over a conflict) have no automated
  screen test; the helper's unit test covers their mapping, and click-through steps cover 10 and 11
  only if a local stack runs.
- `BookingsView` builds a mover that ignores errors, so failures there stay silent.
- Server 400 texts stay English on the server; spec 138 turns them into codes.
- Reads and writes outside these screens:
  - `BookingEditForm` delete;
  - `ClientAccountDrawer`;
  - `CashCountDue`;
  - the charge pre-read.
- **Open end, no owner yet:** the drawer load's non-404 failures. Slice A covers only the load's
  404. A follow-up can route them through the same helper.

## Book advice (advice, not proof)

Lauret, *The Design of Web APIs*, `OEBPS/Text/c05.xhtml`, citation
`247c91f7-6799-4288-a34f-aae23fb16300:36bba25b51c8:c556dad89a7df1688feb11eeabfa555a`: "an HTTP status
code—even an accurate one—is not enough".
