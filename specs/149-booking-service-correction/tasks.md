# Tasks: 149 booking service correction

Owner approval of [spec.md](spec.md) comes before T010.

## S1, backend + after-the-fact sheet

- [ ] T001 Incident fixture (synthetic): a visit with 3 Aileene appointments and a ticket with the rino line as Saypha and no appointment; completed; ledger 3 × Aileene. Store it in `src/server/services/__fixtures__/booking-service-correction.ts`.
- [ ] T002 Failing SQL integration test: apply the correction on the fixture, then Aileene +1, Saypha −1, booking product = Saypha, ticket line linked, payments and totals unchanged.
- [ ] T010 Migration: `stk_corrections` kind `booking_service` / source type `sched_booking` (D1). Migration test.
- [ ] T011 `patchBooking` re-accrues on a service change before completion; refuses `use_service_correction` after completion (D2). Unit tests.
- [ ] T012 `planBookingServiceCorrectionInTx` (cases 1/2/3, stock deltas, recipe choices, link candidate, window, refusals).
- [ ] T013 `previewBookingServiceCorrection` / `applyBookingServiceCorrection` (D3). T002 passes.
- [ ] T014 `pos_settings.service_correction_window_hours` migration (default 24) + POS settings field + FACES = 168; window and capability matrix test (D4).
- [ ] T015 Idempotency and concurrency test (D5).
- [ ] T016 Routes `…/service-correction/preview` and `…/service-correction` with typed refusals and Spanish messages.
- [ ] T017 Detail read adds a `serviceCorrectionHint` (exactly one linkable line for the same client and visit).
- [ ] T018 FigCraft proposal file (as-is/to-be) linked from spec.md; owner sees it before T019.
- [ ] T019 `BookingServiceCorrectionSheet.svelte` + drawer hint + kebab item (D6). Mounted test, Storybook story, i18n es/en.
- [ ] T020 Spec 126 facet regression on the fixture (D8).
- [ ] T021 Browser check on the local QA stack at 390 px and 1280 px: hint → sheet → confirm → toast; the history and stock views agree.

## S2, prevent at checkout

- [ ] T030 `SellCart.svelte`: appointment badge + "Cambiar servicio" button on booked lines opening `Picker` (single, `serviceColumns()`, services only, current picked); line keeps `bookingId`, takes the new catalogue price.
- [ ] T031 `submitTicket` applies `bookingServiceChanges[]` through case 1 in the ticket transaction. Integration test.
- [ ] T032 Trash on a booked line removes it from the sale, keeps the appointment pending, and shows the toast. Mounted test.

## After S1 ships

- [x] T040 POS-2026-00180 repaired by hand 28–29/11 (STE-00741 + STE-00757 cancelled, STE-00758 issued on the kept appointment, duplicate deleted).

## S1b, loopholes found 29/11

- [ ] T050 `cancelEntryInTx`: release booking-sourced `realized` reservations of the cancelled movement in the same transaction (D9). SQL integration test.
- [ ] T051 Hint predicate (D10): completed + unlinked appointment AND same-client same-day unlinked live service line. Unit tests: incident fires, "Afinamiento completo on individual" stays silent.
- [ ] T052 "Usar esta cita y retirar la anterior" (D11) in the correction service + sheet. SQL integration on the 27/11 state.
- [ ] T053 Past-dated `accepted` visit member flag in the drawer (D12); align with spec 134/135.
