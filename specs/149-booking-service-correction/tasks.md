# Tasks: 149 booking service correction

The owner approved [spec.md](spec.md) on 2026-12-06: correct on the same appointment, with a separate path to adopt a replacement staff already made. Complete T018 and show the owner the demo before any Hub implementation, including fixtures and migrations.

## Design gate

- [ ] T018 Deliver a static, self-contained Spanish demo using the Hub component manifest, Storybook and semantic tokens. Show both drawer paths at 1280 and 390 px, from choice through stock and sale preview to receipt. Show the owner before starting Hub work.

## S1, backend + after-the-fact sheet

- [ ] T001 Incident fixture (synthetic): a visit with 3 Aileene appointments and a ticket with the rino line as Saypha and no appointment; completed; ledger 3 × Aileene. Store it in `src/server/services/__fixtures__/booking-service-correction.ts`.
- [ ] T002 Failing SQL integration test: original ID unchanged and title/event type/product corrected, Aileene +1, Saypha −1, old accruals released, new accruals point to the Saypha issue, and the ticket line is linked. Totals, payments and fiscal records are unchanged.
- [ ] T010 Migration: `stk_corrections` kind `booking_service` / source type `sched_booking` (D1). Migration test.
- [ ] T011 `patchBooking` re-accrues on a service change before completion; refuses `use_service_correction` after completion (D2). Unit tests.
- [ ] T012 `planBookingServiceCorrectionInTx` (in-place cases 1/2/3 and adoption, replacement eligibility, stock actions, recipe choices, link action, window, refusals).
- [ ] T013 `previewBookingServiceCorrection` / `applyBookingServiceCorrection` (D3). T002 passes.
- [ ] T014 `pos_settings.service_correction_window_hours` migration (default 24) + POS settings field + FACES = 168; window and capability matrix test (D4).
- [ ] T015 Idempotency and concurrency test (D5).
- [ ] T016 Routes `…/service-correction/preview` and `…/service-correction` with typed refusals and Spanish messages.
- [ ] T017 Detail read adds a `serviceCorrectionHint` (completed, unlinked appointment and exactly one eligible unlinked service line on a same-client, same-day live sale). Add tests for the incident and intentional name mismatch (D10).
- [ ] T019 `BookingServiceCorrectionSheet.svelte` + drawer hint + kebab item (D6). Use the house Picker for in-place service choice and open the existing-appointment selector from **… → Usar una cita existente**. Mounted test, Storybook story, i18n es/en.
- [ ] T020 Spec 126 facet regression on the fixture (D8).
- [ ] T021 Browser check on the local QA stack at 390 px and 1280 px: drawer → Picker or replacement selector → preview → confirm → receipt. Verify the surviving appointment, sale link and stock views agree. For adoption, start from **…**, confirm the original is a single collapsed, non-actionable history line and expand it to reach the receipt.
- [ ] T052 Adoption (D11): the POS-2026-00180 fixture keeps the already-linked sale line and realizes exactly one correct issue. Also test re-linking a valid line, keeping an already-issued entry, rejecting an ineligible replacement or ambiguous stock/links, and rolling back an injected failure. Include a race with an in-place correction.
- [ ] T054 Same-price service substitution (D13): synthetic POS-2026-00184 fixture updates the linked service without changing monetary/fiscal fields. Different-price substitution refuses without writes.

## S2, prevent at checkout

- [ ] T030 `SellCart.svelte`: appointment badge + "Cambiar servicio" button on booked lines opening `Picker` (single, `serviceColumns()`, services only, current picked); line keeps `bookingId`, takes the new catalogue price.
- [ ] T031 `submitTicket` applies `bookingServiceChanges[]` through case 1 in the ticket transaction. Integration test.
- [ ] T032 Trash on a booked line removes it from the sale, keeps the appointment pending, and shows the toast. Mounted test.

## After S1 ships

- [x] T040 POS-2026-00180 repaired by hand 28–29/11 (STE-00741 + STE-00757 cancelled, STE-00758 issued on the kept appointment, duplicate deleted).

## S1b, loopholes found 29/11

- [ ] T050 `cancelEntryInTx`: release booking-sourced `realized` reservations of the cancelled movement in the same transaction (D9). SQL integration test.
- [ ] T053 Past-dated `accepted` visit member flag in the drawer (D12); align with spec 134/135.
