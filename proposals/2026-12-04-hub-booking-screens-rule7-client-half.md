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

**Owner decision (2026-12-04, verbatim):** "yes, write and review Slice B".

## Problem

When the server refuses a change in the booking drawer or on the POS and scheduling calendars,
staff see one of three things:
- a status number ("403");
- an `HTTP 403` line under the title of an error toast;
- a wrong fixed message. A missing permission on "remove service" reads "Ya está pagado,
  facturado o consumido".

I checked 13 sites at hub `master` `d5616b95`. The list, with what each one shows today, is in
[spec 158](../specs/158-booking-screens-error-messages/spec.md).

## Fix

A refused write shows one localised sentence:
- 403 → "No tienes permiso para esto.";
- 404 → "Esta cita ya no existe.";
- the 409 codes `conflict`, `referenced` and `last_service` → their own messages;
- anything else → "No se pudo guardar el cambio. Inténtalo de nuevo."

The change is client only: no load function, API route or reply shape changes, and no layout
changes.

Before: a receptionist without edit rights removes a service and reads "Ya está pagado…".
After: "No tienes permiso para esto."

## Proof plan

- Unit tests for the mapping, in both reply shapes.
- Mounted drawer tests with mocked 403, 404 and 409 replies.
- A mover test.
- The existing localised branches stay green.
- A click-through on a local stack. If no local stack can be signed in to, the PR says so;
  production is never used.

## Overlap

- **Spec 138** (hub #693 → #698 → #700) builds the server half of rule 7. This spec reads `code`
  first, so it keeps working after #700 and does not wait for it.
- **Spec 134** (meta #1056) owns status-change errors. Those are left alone here.
- **Slice A** (appointment links) edits the same two files on other lines and lands first.

## Not covered

- Reads and writes outside these screens:
  - `BookingEditForm` delete;
  - `ClientAccountDrawer`;
  - `CashCountDue`;
  - the charge pre-read.
- The drawer load's non-404 failures, which belong to Slice A.

## Book advice (advice, not proof)

Lauret, *The Design of Web APIs*, `OEBPS/Text/c05.xhtml`, citation
`247c91f7-6799-4288-a34f-aae23fb16300:36bba25b51c8:c556dad89a7df1688feb11eeabfa555a`: "an HTTP status
code—even an accurate one—is not enough".
