# Feature Specification: Booking screens say why a change failed

**Feature Branch**: `spec/158-booking-screens-error-messages` (meta), `fix/booking-screens-error-messages` (Hub)
**Created**: 2026-12-04
**Status**: Approved by the owner, 2026-12-04, verbatim: "yes, write and review Slice B".
**Input**: Improvement 2 ("Slice B") of the UI/UX research report
`~/.orca/bots/kip/memory/minion-uiux-calibre-improvements-2026-12-04.md`. It is the client half of house
rule 7 (`proposals/2026-11-19-hub-opinionated-erp-standards.md`, rule 7: "The client helper turns
403 into 'your role can't do this'"), applied early to three screens: the booking drawer, the POS
calendar and the scheduling calendar.
**Repos**: `minion_hub` (base `master`). This spec lives in `minion-meta` (base `dev`).

## Problem

Staff change appointments in the booking drawer and on the two calendars. When the server
refuses a change, these screens show one of three things:
- a bare status number, such as "403";
- an `HTTP 403` line under the title of an error toast;
- a fixed message that names the wrong cause. A missing permission on "remove service" reads
  "Ya está pagado, facturado o consumido".

Staff cannot tell whether they lack permission, the appointment changed, or the slot is taken.

### AS-IS (hub `master` `d5616b95`, every site checked line by line on 2026-12-04)

All paths are in the hub repository.

| # | Site | Action | What a refused write shows today |
|---|---|---|---|
| 1 | `src/lib/components/scheduling/BookingDetailDrawer.svelte:597` | move the visit (not a 409) | `403`, `400` or `500` as the drawer's error line (`:1665`) |
| 2 | same file `:671` | reorder services | the status number |
| 3 | same file `:690` | separate a service | the status number |
| 4 | same file `:784` | add a service (not a 409) | the status number |
| 5 | same file `:874` | add a product | the status number |
| 6 | same file `:892` | remove a product | the status number |
| 7 | same file `:910` | change a product's quantity | the status number |
| 8 | same file `:715-723`, dialog `:1843-1852` | remove a service | every refusal (403, 409 `last_service`, 400, 500) reads `m.sched_detail_service_remove_blocked()`: "Ya está pagado, facturado o consumido…" |
| 9 | same file `:795-802`, dialog `:1854-1865` | add a service over a time conflict | every refusal reads `m.sched_book_unavailable()`: "Ese horario ya no está disponible" |
| 10 | `src/routes/(app)/pos/appointments/PageBody.svelte:607-609` | drop an unscheduled service on a time | toast "No se pudo mover la cita", detail `HTTP 403` |
| 11 | same file `:920-923` | split a service off the visit | toast title, then detail `j.message ?? HTTP 403`; the central 403 has no `message` |
| 12 | `src/lib/components/scheduling/kit/booking-mover.ts:105-116` | drag to move, on both calendars | toast "No se pudo mover la cita", detail `j.message ?? HTTP 403` |
| 13 | same file `:170-177` | reorder from the calendar menu | same as 12 |

**What a refused write sends.** Both calendars write through one handler,
`groupBookingResponse` (`src/routes/api/scheduling/bookings/_handlers.ts:574-666`), and the move PATCH
uses the same family of replies:
- 409 `{ error: <code>, message }` with codes `conflict`, `referenced`, `last_service`;
- 400 `{ message: <English text> }` from SvelteKit's `error(400, …)`;
- 403 from the central write gate: `{ error: 'You do not have permission to perform this action.' }`
  (`src/hooks.server.ts:641-644`). The POS route answers 403 through `requireOrgCapability`.
- POS-only routes (`/api/pos/*`) answer `{ error: <English text>, code }` (`src/routes/api/pos/_errors.ts:84-86`).

**Sites checked and dropped** (not defects in scope):
- Calendar week loads (`pos/appointments/PageBody.svelte:130`, `scheduling/calendar/PageBody.svelte:94`):
  `CalendarWindowIssues` already shows a localised message.
- Reads that end in a localised message: `ConsumptionConfirmDialog.svelte:83`, `AppointmentForm.svelte:352`,
  `BookingCreateForm.svelte:192`, `ShiftDialogs.svelte:129`, `ShiftBanner.svelte:140`.
- POS ticket void (`pos/appointments/PageBody.svelte:974`) already maps 403 through `voidRefusalKey`.
- Status change (`BookingDetailDrawer.svelte:510-518`): owned by spec 134.
- Drawer load (`BookingDetailDrawer.svelte:307`, `:363`): owned by Slice A (its 404 case).

## Fix

On these 13 sites, a refused write shows one Spanish (or English) sentence that names the cause:
- 403 → `m.no_permission()` ("No tienes permiso para esto.").
- 404 → "Esta cita ya no existe."
- A known refusal code, read as `details.code ?? details.error`, gets its own message:
  - `conflict` → `m.sched_detail_conflict()`
  - `referenced` → `m.sched_detail_service_remove_blocked()`
  - `last_service` → "Una cita debe conservar al menos un servicio."
- Anything else → "No se pudo guardar el cambio. Inténtalo de nuevo."

The screen never shows a status number, `HTTP <n>`, "Request failed", or the server's English
text.

**One example.**
- Before: a receptionist without edit rights opens an appointment and removes a service. The dialog says
  "Ya está pagado, facturado o consumido — cancélalo o sepáralo".
- After: it says "No tienes permiso para esto." The same person dragging an appointment on the POS
  calendar sees "No se pudo mover la cita · No tienes permiso para esto." instead of
  "… · HTTP 403".

### TO-BE invariants (must not change)

- Every message that is localised today keeps its text and its branch:
  - `m.sched_status_final()`;
  - the move-conflict and service-overlap dialogs;
  - `m.pos_appt_drop_conflict()`;
  - the calendar's conflict dialog;
  - `m.cal_move_property_refused()`;
  - `voidRefusalKey`.
- No load function, API route or reply shape changes. Client only.
- No layout changes. The same element shows the message; only its text changes. No FigCraft step.
- Status-change errors stay with spec 134.

### DELTA

- One pure helper, `writeRefusal(res, fallback)`, maps a refused `Response` to a sentence.
- Each of the 13 sites calls it in place of `String(res.status)`, `HTTP ${res.status}` or the fixed
  dialog text.
- The two dialogs (sites 8 and 9) get their failure text from a state value set before the throw.
  `BookingEditForm.svelte:240-252` already uses this pattern.
- Three new message keys are added, in both `messages/en.json` and `messages/es.json`.

## Overlap with other work

- **Spec 138, hub #693 → #698 → #700 (drafts).**
  - Spec 138 builds the server half of rule 7. #700 makes thrown scheduling errors carry
    `{ message, error, code }`. This spec reads `code` first, so it keeps working after #700. Until
    then, 400s fall back to the generic sentence. It does not wait for the chain.
  - #700 does not change the hand-built 409 bodies in `_handlers.ts`; I checked its diff read-only.
  - #693 counts `String(res.status)` sites. This change lowers that count, so whichever of the two
    lands second updates #693's baseline.
- **Spec 134 (meta #1056).** It owns status-change writes and their refusal text. This spec does not
  touch `:510-518`.
- **Slice A (appointment links, workspace `uiux-booking-links-a`).**
  - It edits the same drawer file (load `catch` at `:363`) and the POS calendar page (deep-link
    reader near `:277`).
  - This spec edits other lines in both files. Slice A lands first, and this PR is rebased on it.
- **Slice A2 (inbox rules, stock `entry-document.ts`).** No shared files.

## Book advice (advice, not proof)

[Book] Lauret, *The Design of Web APIs*, `OEBPS/Text/c05.xhtml`, citation ID
`247c91f7-6799-4288-a34f-aae23fb16300:36bba25b51c8:c556dad89a7df1688feb11eeabfa555a`: "an HTTP status
code—even an accurate one—is not enough". The book is about API design. Here it supports reading
the machine code and showing a clear message. It does not prove that staff are confused today. No
usage data was read.

## Requirements

- **FR-001** On sites 1–13, a refused write never shows a 3-digit status, `HTTP <n>`, "Request
  failed", or text the server wrote in English.
- **FR-002** A 403 on a write shows `m.no_permission()`.
- **FR-003** A refusal is identified by `code`, then `error`. The 409 codes `conflict`, `referenced`
  and `last_service` get their own message. An unknown code shows the generic sentence.
- **FR-004** The remove-service dialog shows "already paid" only for `referenced`.
- **FR-005** Every localised branch listed under TO-BE keeps its behaviour.
- **FR-006** New keys exist in both message files.

## Success criteria and proof plan

- **SC-001** A unit test feeds `writeRefusal` 403, 404 and 409 replies in the scheduling shape
  (`error`) and the POS shape (`code`), plus a 400 with English `message` and a body that is not
  JSON. It asserts the sentence for each.
- **SC-002** The mounted drawer test mocks refused replies for reorder, remove service (403 and
  409 `referenced`) and add product. It asserts the visible text, and that no 3-digit number
  appears.
- **SC-003** `booking-mover.test.ts` asserts that a 403 move gives `onError(m.no_permission())`, and
  that the property refusal still uses `m.cal_move_property_refused()`.
- **SC-004** The existing tests for the drawer, the consumption dialog, the calendars and the
  mover still pass. `bun run check`, `bun run lint:design` and `bun run lint:tokens` show no new
  debt.
- **SC-005** Click-through on a running hub: "remove service" as a role without
  `scheduling:edit`, and a failed move. If no runnable signed-in stack is available, this goes under
  Not covered with the concrete blocker. Production is never used.

## Not covered

- Site 10 and site 11 sit in the POS calendar page, which has no mounted test harness. They are
  covered by the helper's unit test and by the click-through only.
- Reads that show a number outside these screens: `ClientAccountDrawer.svelte:136`, the charge
  pre-read at `pos/appointments/PageBody.svelte:935`.
- Writes outside these screens:
  - `BookingEditForm.svelte:262`: delete on the edit page reads "time no longer available" on a 403;
  - `CashCountDue.svelte:95`.

  Recorded for house-rules rule 11.
- The drawer load's non-404 failures (`:307`). Slice A owns that line. A follow-up can route them
  through the same helper once Slice A lands.
- Server text quality, and the 400 messages becoming sentences: spec 138 (#700).
