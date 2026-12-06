# Feature Specification: Booking screens say why a change failed

**Feature Branch**: `spec/158-booking-screens-error-messages` (meta), `fix/booking-screens-error-messages` (Hub)
**Created**: 2026-12-04
**Status**: Approved by the owner, 2026-12-04, verbatim: "yes, write and review Slice B".
**Input**: Improvement 2 ("Slice B") of the UI/UX research report
`~/.orca/bots/kip/memory/minion-uiux-calibre-improvements-2026-12-04.md`. This is the client half of house
rule 7 (the house-rules proposal behind spec 138, not yet on `dev`; rule 7: "The client helper turns
403 into 'your role can't do this'"), applied early to three screens: the booking drawer, the POS
calendar and the scheduling calendar.
**Repos**: `minion_hub` (base `master`). This spec lives in `minion-meta` (base `dev`).

## Problem

Staff change appointments in the booking drawer and on the two calendars. When the server refuses a change, these screens show one of four things:
- a bare status number such as "403";
- an `HTTP 403` line under an error toast's title;
- English text written by the server;
- a fixed message that names the wrong cause. A missing permission on "remove service" reads "Ya está pagado, facturado o consumido: cancélalo o sepáralo en su lugar".

Staff cannot tell whether they lack permission, the appointment changed or the slot is taken.

### AS-IS (hub `master` `d5616b95`, every site checked line by line on 2026-12-04)

All paths are in the hub repository.

| # | Site | Action | What a refused write shows today |
|---|---|---|---|
| 1 | `src/lib/components/scheduling/BookingDetailDrawer.svelte:592-597` | move the appointment or visit | 409: the server's English `message`, e.g. `Conflicts with "X" from 2026-…Z to …Z`; any other refusal: the status number in the error line (`:1665`) |
| 2 | same file `:671` | reorder services | the status number |
| 3 | same file `:690` | separate a service | the status number |
| 4 | same file `:776-784` | add a service | 409: the overlap dialog body shows the server's English `message`; any other refusal: the status number |
| 5 | same file `:874` | add a product | the status number |
| 6 | same file `:892` | remove a product | the status number |
| 7 | same file `:910` | change a product's quantity | the status number |
| 8 | same file `:715-723`, dialog `:1843-1852` | remove a service | every failure, including a 403, a 409 `last_service`, a 400, a 500 or a network error, reads `m.sched_detail_service_remove_blocked()` ("Ya está pagado…") |
| 9 | same file `:795-802`, dialog `:1854-1865` | add a service over a time conflict | every failure reads `m.sched_book_unavailable()` ("Ese horario ya no está disponible") |
| 10 | `src/routes/(app)/pos/appointments/PageBody.svelte:607-609` | drop an unscheduled service on a time | toast "No se pudo mover la cita", detail `HTTP 403` |
| 11 | same file `:920-923` | split a service off the visit | toast title, detail `j.message ?? HTTP 403`. The central write gate answers first, and its 403 has no `message`, so it shows `HTTP 403`; a 400 shows English text |
| 12 | `src/lib/components/scheduling/kit/booking-mover.ts:105-116` | drag to move, on both calendars | toast "No se pudo mover la cita", detail `j.message ?? HTTP 403` |

Sites 1–7 also show the browser's English text ("Failed to fetch") when the network fails, because their `catch` blocks show `e.message`.

**What a refused write sends.**

| Route family | Used by | Refusal bodies |
|---|---|---|
| `groupBookingResponse` (`src/routes/api/scheduling/bookings/_handlers.ts:574-666`), behind both `/api/scheduling/bookings/[id]/group` and `/api/pos/appointments/[id]/group` | sites 2–9, 11, the mover's merged-visit move | 409 `{ error: 'conflict' \| 'referenced' \| 'last_service', message }`; 400 `{ message: <English> }` |
| `patchBookingResponse` (`_handlers.ts:423-465`, with `statusFailureResponse` `:402-421`) | site 1 without a visit, the mover's plain move | 409 `{ error: <code>, message }`; 400 `{ message }` |
| `/api/pos/tickets/[id]/schedule` (`bookAndLinkTicketLine`, `handlePosError`, `src/routes/api/pos/_errors.ts:84-86`) | site 10 | `{ error: <English>, code }`; 404 when POS is off or the ticket or line is gone |
| Central write gate (`src/hooks.server.ts:641-644`, capability map `src/server/services/rbac.service.ts:1080-1095`) | every `/api/scheduling` and `/api/pos` write; it runs before the route handler | 403 `{ error: 'You do not have permission to perform this action.' }` |
| `requireOrgCapability` (`src/server/services/rbac.service.ts:1116-1119`) | the POS group route, reached only after the central gate passed | 403 `{ message: 'pos: edit required' }` |
| Module switched off (`.../group/+server.ts:23-24`) | both group routes | 403 `{ message: 'scheduling module disabled' }` |
| Property refusal (`_handlers.ts:77-78`, `:113`) | the mover's move | `{ error: 'property', code, message: code }`; the mover keeps its own branch for it |

**Sites checked and dropped** (no defect in scope):
- Calendar week loads (`pos/appointments/PageBody.svelte:130`, `scheduling/calendar/PageBody.svelte:94`): `CalendarWindowIssues` already shows a localised message.
- Reads that end in a localised message: `ConsumptionConfirmDialog.svelte:83`, `AppointmentForm.svelte:352`, `BookingCreateForm.svelte:192`, `ShiftDialogs.svelte:129`, `ShiftBanner.svelte:140`.
- POS ticket void (`pos/appointments/PageBody.svelte:968`) already maps 403 through `voidRefusalKey`.
- `booking-mover.ts:170-177` (`reorderVisit`) has no UI caller (`:74-77`). Nobody sees it.
- Status writes are owned by spec 134 (meta #1056):
  - drawer status change `:505-531`;
  - "Mark completed" in `ConsumptionConfirmDialog.svelte:202`.
- Drawer load (`:307`, `:363`) is owned by Slice A, for its 404 case.

## Fix

A refused or failed write on these 12 sites shows one localised sentence:
- **403** → `m.no_permission()` ("No tienes permiso para esto.").
- **Known refusal code.** The helper looks up the body's `code` field first. If `code` is missing or unknown, it looks up the `error` field. Each known code gets its own message:
  - `conflict` → `m.sched_detail_conflict()` ("Ese horario ya está ocupado para este miembro del equipo."). Site 9's 409 changes from "Ese horario ya no está disponible. Elige otro." to this text;
  - `referenced` → `m.sched_detail_service_remove_blocked()`;
  - `last_service` → a new message, "Una cita debe conservar al menos un servicio." (en: "An appointment must keep at least one service.")
- **Anything else** → a new message, "No se pudo guardar el cambio. Inténtalo de nuevo." (en: "The change could not be saved. Please try again.") "Anything else" covers 400, 401, 404, 500, an unknown code and a network failure.

The screen never shows a status number, `HTTP <n>` or text the server wrote in English.

**One example.** Before, a receptionist whose role has the `pos:create` capability but not `pos:edit` removes a service, and the dialog reads "Ya está pagado, facturado o consumido…". After, it reads "No tienes permiso para esto."

### TO-BE invariants (must not change)

- The calendar conflict dialog still opens on a move 409 that carries `conflicts` (`booking-mover.ts:112`).
- `m.pos_appt_drop_conflict()` is still shown on site 10's 409.
- `m.cal_move_property_refused()` is still shown for a property refusal.
- `m.sched_status_final()` is unchanged.
- `voidRefusalKey` is unchanged.
- The overlap dialog still opens on site 4's 409. Its body becomes the localised `m.sched_detail_service_overlap_message()` and no longer shows the server's English text.
- No load function, API route or reply shape changes. Client only.
- No layout changes. The same element shows the message; only its text changes. There is no FigCraft step.
- Status writes stay with spec 134.

### DELTA

- One pure helper, `refusalMessage(status, body)`, maps a refusal to a sentence. A small `refusalBody(res)` reads the JSON body, or `null`.
- Sites 1–3 and 5–12 call the helper where they showed `String(res.status)`, `HTTP ${res.status}`, `j.message` or a fixed dialog text. Site 4 calls it for non-409 refusals; its 409 opens the overlap dialog with the fixed `m.sched_detail_service_overlap_message()`.
- The seven drawer `catch` blocks show the generic sentence instead of `e.message`.
- The two dialogs (sites 8 and 9) take their failure text from a state value. `ConfirmDialog` stays open and shows `failureMessage` only when its confirm handler throws (`ConfirmDialog.svelte:62-67`). So the handler resets the value when it starts, sets it from the helper, then throws. This is the `BookingEditForm.svelte:240-255` pattern.
- Two new message keys are added in both `messages/en.json` and `messages/es.json`.

## Overlap with other work

- **Spec 138, hub #693 → #698 → #700 (drafts).** Spec 138 builds the server half of rule 7.
  - #700 makes thrown scheduling errors carry `{ message, error, code }`.
  - #700 does not change the hand-built 409 bodies in `_handlers.ts`. I read its diff read-only; `_handlers.ts` appears only in a debt-count file.
  - Because the helper reads `code` first, it keeps working after #700. It does not wait for the chain.
  - #693 adds a debt counter for `String(res.status)` sites. This change lowers that count. If #693 lands after this PR, its stored baseline must be re-captured.
- **Spec 134 (meta #1056).** It owns status writes and their refusal text. This spec does not touch them.
- **Slice A (appointment links, workspace `uiux-booking-links-a`).** It edits the same drawer file (the load `catch` at `:363`) and the POS calendar page (a deep-link reader near `:277`). This spec edits other lines in both files. Slice A lands first, and this PR is rebased on it.
- **Slice A2 (inbox rules, stock `entry-document.ts`).** No shared files.

## Book advice (advice, not proof)

[Book] Lauret, *The Design of Web APIs*, `OEBPS/Text/c05.xhtml`, citation ID
`247c91f7-6799-4288-a34f-aae23fb16300:36bba25b51c8:c556dad89a7df1688feb11eeabfa555a`: "an HTTP status
code—even an accurate one—is not enough".

The book is about API design. Here it supports reading the machine code and then showing a clear message. It does not prove that staff are confused today. I read no usage data.

## Requirements

- **FR-001** On sites 1–12, a refused or failed write never shows a 3-digit status, `HTTP <n>` or text written by the server or browser in English. One accepted edge: site 12's property branch keeps its `HTTP <n>` fallback inside `m.cal_move_property_refused`, which the server cannot reach today because it always sends `code` (`_handlers.ts:78`).
- **FR-002** A 403 shows `m.no_permission()`.
- **FR-003** A refusal is identified by the body's `code` field, or, if that is missing or unknown, its `error` field. `conflict`, `referenced` and `last_service` get their own message. Everything else gets the generic sentence.
- **FR-004** The remove-service dialog shows "Ya está pagado…" only for `referenced`.
- **FR-005** Every TO-BE invariant holds.
- **FR-006** New keys exist in both message files.

## Success criteria and proof plan

- **SC-001** Unit tests for `refusalMessage` cover:
  - 403 in each 403 body listed above;
  - 409 `conflict`, `referenced` and `last_service`;
  - a 400 with English `message`;
  - a 404 in the POS shape `{ error: 'ticket not found', code: 'not_found' }`;
  - a 401;
  - a `null` body;
  - a body whose `code` is unknown and whose `error` is a known code.

  None of the results contains a 3-digit number or the English source text.
- **SC-002** The mounted drawer test returns, per request:
  - 403 to reorder;
  - 409 `referenced`, 409 `last_service` and 403 to remove service;
  - 500 to remove product;
  - a rejected `fetch` to separate.

  It asserts the text of the error line (`.bad`) or of the dialog's `role="alert"`.
- **SC-003** `booking-mover.test.ts` asserts:
  - a 403 move calls `onError(<no_permission>)`;
  - a property refusal still uses `cal_move_property_refused`;
  - a 409 with `conflicts` still returns them;
  - the two `moveBooking` assertions on English text (`:126`, `:136`) are updated to the generic sentence. `reorderVisit`'s test is left unchanged.
- **SC-004** The existing drawer, consumption-dialog, calendar and mover tests still pass. `bun run check`, `bun run lint:design` and `bun run lint:tokens` show no new debt.
- **SC-005** Click-through on a local hub bound to 127.0.0.1, on `/pos/appointments`, signed in with a role whose capabilities include `pos:create` but not `pos:edit`.
  - Why this role: the page shows it the drawer's service controls and lets it drag (`canSchedule = pos:edit || pos:create`, `pos/appointments/PageBody.svelte:274`). The central write gate refuses its writes with 403. `PATCH /api/pos/appointments/[id]`, `POST …/[id]/group` and `POST /api/pos/tickets/[id]/schedule` all need `pos:edit` (`rbac.service.ts:1080-1095`); only the exact collection paths are `create` work (`:952-960`).
  - Each action and its expected text:

    | Action | Site | Expected after the fix |
    |---|---|---|
    | (a) remove a service from a two-service appointment | 8 | the dialog's alert reads "No tienes permiso para esto." |
    | (b) drag an appointment to a new time | 12 | toast "No se pudo mover la cita", detail "No tienes permiso para esto." |
    | (c) drop an unscheduled service on a time | 10 | toast "No se pudo mover la cita", detail "No tienes permiso para esto." |
    | (d) split a service off a visit | 11 | the toast detail reads "No tienes permiso para esto." |

  (a) and (b) are required; (c) and (d) run if the seed data has an unscheduled service and a multi-service visit.

  If no signed-in local stack can run, this goes under Not covered with the concrete blocker. Production is never used.

## Not covered

- Site 9 (add over a conflict) has no automated test. It uses the same state-and-throw pattern as site 8, which SC-002 tests.
- Sites 10 and 11 sit in the POS calendar page, which has no mounted test harness. The helper's unit test covers the mapping. Only click-through steps (c) and (d) cover the wiring, and only if the click-through runs.
- A switched-off module answers 403 and reads "No tienes permiso para esto." The real cause is a module setting. Telling those apart needs a server code (spec 138).
- The overlap dialog no longer names the conflicting appointment, because the server only sends that name as English text with ISO timestamps.
- Reads that show a number:
  - `ClientAccountDrawer.svelte:136` (outside these screens);
  - the charge pre-read at `pos/appointments/PageBody.svelte:935` (on the POS calendar, but a read, not a write).
- Writes outside these screens, recorded for house-rules rule 11:
  - `BookingEditForm.svelte:262` (a delete refused with 403 reads "time no longer available");
  - `CashCountDue.svelte:95`.
- `BookingsView.svelte:75-79` builds a mover with `onError: () => {}`, so failures there stay silent.
- The drawer load's non-404 failures (`:307`) have no owner today. Slice A covers only the load's 404. This is an open end, recorded in the proposal; a follow-up can route them through the same helper.
- Turning the server's 400 texts into sentences is spec 138 (#700).
