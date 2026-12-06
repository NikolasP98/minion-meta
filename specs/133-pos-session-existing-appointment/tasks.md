# Tasks: Charging a service the client already has an appointment for (133)

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/api.md](contracts/api.md), [quickstart.md](quickstart.md)

**Repository**: `minion_hub`, one branch from `master` (`3ffa0557` at writing), one PR, base `master`. No migration.

**Tests**: requested. The DELTA table names a proof per transition, and the build goes tests first for the two owner paths (US1/US2: a service the client already has an appointment for; US4: charge first, book later).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: US1–US4 from spec.md

---

## Phase 1: Setup

- [X] T001 Fresh clone of `minion_hub` `master`, `bun install --frozen-lockfile`, `bunx svelte-kit sync`, `bun run i18n:compile`; branch `fix/133-pos-session-existing-appointment`
- [ ] T002 Baseline: run the scoped suites this feature touches on unmodified master (`src/server/services/pos.tickets.test.ts`, `src/server/services/scheduling-bookings-ticket-link.test.ts`, `src/lib/components/scheduling/*consumption*`) and record pass/fail, so later failures are attributable

---

## Phase 2: Foundational (shared rules)

- [X] T003 [P] Pure helpers in `src/lib/components/pos/sell-appointments.ts`: `billSessionOnCart(lines, sellable, redemption)` (convert the booked line for the same product, else prepend) and `appointmentChoicesFor(line, appointments, lines)` (same product, not used by another cart line, closest to now first); unit tests in `src/lib/components/pos/sell-appointments.test.ts`
- [X] T004 `unchargedAppointmentsInTx` in `src/server/services/pos/sale-appointments.ts`: same client (party, or no party and the client's CRM contact), status not `cancelled`/`rejected`/`no_show`, `start_time` within ±30 days, no chargeable service line of a `submitted` ticket points at it. At most 20, closest first. SQL fixture in `src/server/services/pos/sale-appointments.pg.test.ts`.
- [X] T005 `lineIssuedAtSaleInTx(tx, ctx, ticket, line)` in `src/server/services/pos.service.ts` (research R6: service line, redeemed or bundle, and the sale's live movement holds every stock item of its recipe); export `bundleProductIds` use stays internal

---

## Phase 3: User Story 1 — Charge a package session on the appointment (P1) 🎯 MVP

**Goal**: "Cobrar sesión" converts the appointment's line; one line, appointment kept, nothing issued at the sale.

**Independent test**: cart from an appointment → bill a session → submit: one service line with appointment and session; no stock line for it.

- [X] T006 [US1] Test first: `sell-appointments.test.ts` "billing a session on a booked line converts it, adds none" and "no booked line → prepends" (fails before T008)
- [X] T007 [US1] Test first: `pos.tickets.test.ts` redeemed service line with `bookingId` → no stock issue at the sale
- [X] T008 [US1] `billSession` in `src/routes/(app)/pos/sell/PageBody.svelte` uses `billSessionOnCart`
- [X] T009 [US1] `SellCart.svelte`: a booked line shows "Cita del dd/mm hh:mm" with the calendar-check icon (FigCraft frame 1 to-be); i18n es/en

---

## Phase 4: User Story 2 — Charge the appointment that already exists (P1)

**Goal**: a catalog service line offers "Cobrar la cita del …"; one click links it; submit validates every claimed appointment.

**Independent test**: client with an uncharged appointment for S; add S; action shows; click; submit: line linked, no new appointment, no schedule step.

- [X] T010 [US2] Test first: `pos.tickets.test.ts` refusals: foreign org (`booking_not_found`), other client (`booking_other_client`), cancelled (`booking_dead`), already charged by a service line of a live sale (`booking_already_charged`, names the sale); money and stock unchanged; product line on a charged booking still passes
- [X] T011 [US2] `submitTicket` in `src/server/services/pos.service.ts`: lock each claimed booking `for update` inside the money transaction and apply R7; new `PosError` codes mapped in `src/routes/api/pos/_errors.ts`; es/en messages from contracts/api.md
- [X] T012 [US2] `GET /api/pos/accounts/:clientKey` adds `appointments` from `unchargedAppointments` without changing the existing single-statement account service. `SellAccount.appointments` in `src/lib/components/pos/sell-session.svelte.ts`.
- [X] T013 [US2] `SellCart.svelte`: "Cobrar la cita del …" (accent-outline Button, calendar-check) on a service line without appointment when a choice exists; "Otra cita" lists the rest; after the click the line shows "Cita del …" with an X that unlinks (FigCraft frames 2 to-be); mounted test; i18n es/en
- [X] T014 [US2] Submit refusal surfaces the server message as today's sale errors do (FigCraft frame 4 copy)

---

## Phase 5: User Story 4 — Charge first, book later: supplies leave once (P1)

**Goal**: an appointment given after the sale to a line whose supplies left at the sale is marked; it reserves and issues nothing; void and swap stay exact.

**Independent test**: redeemed line charged without appointment → book from the schedule step → complete through the dialog: no second movement; dialog shows the single line.

- [X] T015 [US4] Test first: `scheduling-bookings-ticket-link.test.ts` new booking for a redeemed line → no accrual, `metadata.issuedAtSale` set; plain line → accrual as today, no mark
- [X] T016 [US4] Test first: realize guard: marked booking + dialog `lines` → no entry, open rows released, `issuedAtSale` returned; void sale → guard off
- [X] T017 [US4] `bookAndLinkTicketLine`: compute `lineIssuedAtSaleInTx`, write the mark in the line-claim transaction, skip `accrueForBooking` when marked
- [X] T018 [US4] `realizeAccrualsInTx` (`src/server/services/stock-accruals.service.ts`): live mark and no movement → release open rows, issue nothing; `reopenReleasedAccrualsInTx` for the void path
- [X] T019 [US4] `GET /api/stock/accruals` (`src/routes/api/stock/accruals/+server.ts`) returns `issuedAtSale` for a booking source
- [X] T020 [US4] `ConsumptionConfirmDialog.svelte`: a marked member shows "Los insumos ya salieron con la venta POS-…" instead of its rows; mounted test; Storybook story of that state; i18n es/en (coordinator C1, visible change not in the demo)
- [X] T021 [US4] Test + code: spec 124 swap on a sale with a marked line no longer refuses `stock_drift` (`resolveIssueLinesTx` counts the marked line as issued at the sale)
- [X] T022 [US4] Test + code: `voidTicket` clears marks naming the sale; live appointment → reservation reopened (or accrued); completed without own movement → realized once; completed with own movement (`issuedTwice`) → nothing
- [X] T023 [US4] Test: reschedule (`patchBooking` start/end) and service change (`updateBooking` event type) keep the mark; a reservation accrued later is released at completion

---

## Phase 6: User Story 3 — The schedule step offers the existing appointment (P2)

**Goal**: "Usar la cita del …" first; linking creates nothing; marked when the supplies left at the sale (C2 a).

- [X] T024 [US3] Test first: link-existing in `scheduling-bookings-ticket-link.test.ts`: stamps `booking_id`, inserts no booking; refusals as R7; idempotent replay; redeemed line + live booking → mark + release; redeemed line + completed booking with own movement → mark + `issuedTwice`, no movement
- [X] T025 [US3] `linkTicketLineToBooking` (`bookingId` input, row lock, R2/R7 checks, claim `booking_id is null`). `POST /api/pos/tickets/[id]/schedule` accepts `{lineId, bookingId}` for this mode and returns `linked: true`.
- [X] T026 [US3] `GET /api/pos/tickets/:id?appointments` adds the ticket client's uncharged appointments. `ScheduleStep` filters those candidates by product for pending service lines.
- [X] T027 [US3] `ScheduleStep.svelte`: "Usar la cita del …" (primary) above "Agendar nueva" (outline) for a line with candidates (FigCraft frame 3 to-be); mounted test of order and link; i18n es/en
- [X] T028 [US3] G1: `TODO(handoff)` in `src/routes/(app)/pos/appointments/PageBody.svelte` (`scheduleLine`) and `AppointmentCreatePanel.svelte` (sale-line mode): no "Usar la cita" there; server rules apply

---

## Phase 7: Polish and proof

- [X] T029 Storybook stories for the changed screens (cart line states, schedule step with a candidate, completion dialog marked). Build from the PR commit and capture real mouse and keyboard interactions in Chromium.
- [X] T030 Gates one at a time, foreground, capped (`systemd-run --user --scope -p MemoryMax=6G`): scoped Vitest, optimistic controls, design and token lint, Prettier, manifest, and accessibility. Full `svelte-check` stays in CI.
- [X] T031 Meta proposals: G1 (tray and create panel) and G2 (agenda booking after a counter sale: line stays "pendiente", a package picked in the agenda draws a second session) appended to an open proposal or a new one
- [X] T032 PR body: migration none; "Visible change not in the demo" (completion dialog line); how to list `issuedTwice` (research R6 query); what is proven and what is not
- [X] T033 Watch CI and reviews until green; report head commit and check state

---

### Build evidence

Hub [#810](https://github.com/NikolasP98/minion_hub/pull/810) carries the implementation. Focused tests exercise the POS and scheduling service seams, the schedule route and mounted cart. The PostgreSQL-logic fixtures use local PGlite, not a full real-database cashier journey. The stock-correction test proves the `resolveIssueLinesTx` derivation, not a complete swap. There is no retained unmodified-master baseline for T002, and the build did not contact production databases or SUNAT.

Storybook built from `8a49cdba67eb4b14a253afc03f77d54997a8ff83`. In the served fixture, Enter linked the cart line, the pointer unlinked it, and the agenda handoff had no unlink action. The schedule step offered the existing appointment first and moved the selected line to scheduled. The marked dialog displayed the sale number with no recipe rows at 1280 px and 390 px. Escape dismissed it at both widths.

183 focused tests passed. With Node 22 and loopback-only fixture settings, the local `bun run a11y --ci` run passed all four backend-free gates, including 198 pattern tests and 1,259 Storybook checks with zero regressions. The local page sweep was not run. The first full CI run exposed two void-route tests that used a fake error class. The test-only fix in `0c1459138c2ffbcbf4b246a4c8adc80cba1ee9ca` uses the shared domain class and passes all five void-route cases. No production or Storybook source changed after the captured proof.

On `0c1459138c2ffbcbf4b246a4c8adc80cba1ee9ca`, the full local unit suite recorded 11,571 passed and 303 skipped with zero failures. All 18 Hub PR checks passed, including the full Svelte check, build, hosted unit suite, accessibility, and critical journeys. Owner review and merge remain. Meta #1055 stays draft.

## Dependencies

- T003–T005 before every story.
- US1 (T006–T009) and US2 (T010–T014) are independent of each other; both are the MVP for the owner's first path.
- US4 (T015–T023) needs T005; US3 (T024–T028) needs T004 and T017 (the mark is shared).
- Polish after all stories.

## Parallel examples

- T003 and T004 (different files).
- T006/T007 (tests) while T012 (account detail) is written.
- T019 and T020 (route vs component) once T018 lands.

## Implementation strategy

Tests first for the two owner paths (T006, T007, T010, T015, T016), then US1 → US2 → US4 → US3, committing after each story with its tests green.
