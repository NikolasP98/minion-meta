# Tasks: 149 booking service correction

The owner approved [spec.md](spec.md) on 2026-12-06: correct on the same appointment, with a separate path to adopt a replacement staff already made. Complete T018 and show the owner the demo before any Hub implementation, including fixtures and migrations.

## Design gate

- [x] T018 Home inspected the phone views and supplied the self-contained Spanish design demo to the owner in chat before Hub implementation. The demo package contains 1280 px and 390 px captures of both paths. Owner viewing is not asserted.

## S1, backend + after-the-fact sheet

- [x] T001 Add the isolated incident-shaped fixture in `booking-service-correction.pg.test.ts` with a wrong issued service, an already-sold unlinked target, and an existing replacement variant. It uses synthetic data and the canonical accrual unique key.
- [x] T002 Verify the original ID, title/event/product, exact sale link and stock reversal/reissue in embedded PostgreSQL. Compare the sale, payment and fiscal evidence byte for byte.
- [ ] T010 Review-only migration in Hub #828 for `stk_corrections` kind `booking_service` / source type `sched_booking` (D1). The final candidate still needs CI migration and seed evidence.
- [x] T011 Normal booking edits re-accrue in the write transaction and refuse a completed service change. Focused scheduling atomic and update tests pass.
- [x] T012 Implement the plan for both correction modes, including verified open/posted ownership, explicit selection of a verified unlinked line, and fail-closed refusals for unresolved sources.
- [x] T013 Implemented in draft Hub #828. The embedded PostgreSQL synthetic incident test proves the original booking ID, reversal/reissue, exact link, replay and unchanged money. This does not establish release or the native CI race.
- [ ] T014 Window and owner/admin field implemented in #828. Embedded PostgreSQL proves default refusal, 168-hour synthetic admission, no edit authority and locked-period refusal even for a manager. Home owns later activation of the 168-hour live setting. A full mounted settings write remains unverified here.
- [x] T015 Verify exact operation replay, payload reuse refusal and a single committed receipt from competing correction and adoption requests locally. Independent connections are registered in native CI as a separate proof.
- [x] T016 Add preview, apply and authorized no-store receipt routes, with typed refusals and Spanish/English copy. Read admission is covered in the scheduling authority test.
- [x] T017 Verify the hint for a completed unlinked booking with one same-client, same-day unlinked sale line. An intentionally different service label on an existing link stays silent.
- [x] T019 Implement the drawer and correction sheet with the house Picker and one adoption entry in the existing **…** menu. The actual localized widgets and Storybook fixtures cover both paths.
- [ ] T020 Spec 126 facet regression on the fixture (D8).
- [ ] T021 The loopback widget fixture checks trusted desktop keyboard and compact touch, including the Picker, confirmation, receipt and one collapsed retired line. A browser-to-database readback through the fully built Hub QA stack remains unverified in this lane.
- [x] T052 Adoption verifies client and ownership gates, retaining a correct issue, moving or explicitly linking a verified sale line, no duplicate booking/issue, refusal for conflicting or detached evidence, competing correction and forced late receipt rollback.
- [x] T054 Same-price substitution and already-sold service link preserve monetary and fiscal fields. A different price refuses without writes and supplies the read-only review reference.

## S2, prevent at checkout

- [x] T030 #830 keeps the booked cart line linked and uses the house Picker with explicit same-price verification. Browser fixture proves unchanged amount and allocation and the read-only review link.
- [ ] T031 #830 applies each explicit line change in the ticket transaction. The local participant covers refusal and enclosing rollback. Hub CI only runs against `dev` or `master`, so Home must qualify the native sale, replay, stored money and no second issue when retargeting #830 after #828.
- [x] T032 Trusted keyboard and touch confirm that trash removes the booked line and shows the pending-payment toast without taking a scheduling action.

## After S1 ships

- [x] T040 POS-2026-00180 repaired by hand 28–29/11 (STE-00741 + STE-00757 cancelled, STE-00758 issued on the kept appointment, duplicate deleted).

## S1b, loopholes found 29/11

- [x] T050 Implemented in draft Hub #827 (not merged). `cancelEntryInTx` releases only the exact cancelled booking movement's `realized` rows and retains history. Embedded PostgreSQL regression is red on current base and green with the fix. Unrelated accrual and forced rollback cases pass.
- [x] T053 The per-member review text uses the existing opt-in lifecycle display cutoff. The actual drawer fixture verified off → on → off with the same past accepted appointment and no state mutation. No activation.
