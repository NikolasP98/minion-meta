# Implementation Plan: 149 booking service correction

**Spec**: [spec.md](spec.md) · **Repo**: `minion_hub` (base `master`) · **Status**: owner approved on 2026-12-06. Show the owner the design demo before starting Hub implementation. No merge approval.

## Technical context

Hub implementation base `c714630e96775bf7c67c1a16d60d1070457a782c` includes #810 sale-owned stock, #819 lifecycle, #821 one-menu drawer, #824 physical count checkpoints and #825 WhatsApp controls. Keep them. Split D9 first (Hub #827), S1 transactional invariants and eligibility next, drawer/Picker/adoption and receipt presentation after that, and checkout prevention in its own PR. Identify shared UI/generated paths to Home before editing them.

- SvelteKit 2 / Svelte 5 runes, Drizzle on Supabase Postgres with forced RLS (`app.current_org_id`, `app.current_profile_id`).
- Reuse the spec-124 engine in `src/server/services/stock-corrections.service.ts`: preview/payload hashes, `operationKey`, reason, `recordAuditInTx`, `recordLockFor` / `consumeUnlockInTx` and the `stk_corrections` receipt.
- Stock primitives already exist in `stock.service.ts` (`cancelEntryInTx`, `submitEntryInTx`, `lockBinsInTx`, `lockStockWrite`) and in `stock-accruals.service.ts` (`accrueConsumption`, `realizeAccrualsInTx`, `createServiceIssueInTx`).
- Migrations run in the prod build (hub house rule). Keep them additive.

## Design

### Server: `correctBookingService` (new, in `stock-corrections.service.ts`)

1. `planBookingServiceCorrectionInTx(tx, ctx, req)` is read-only. For `in_place`, load the original appointment and active target product/event type. For `adopt`, load the original and existing replacement, validate eligibility and use the replacement's service. Resolve accruals and booking-sourced entries for every affected appointment (`stk_entries.metadata.source='booking'`, `sourceId`), the live sale links and candidate line, and record/period locks. Use the original start time for the correction window. Return the mode, selected stock case, recipe choices, stock and line actions, unchanged-money facts and any blocking refusal.
2. `previewBookingServiceCorrection` hashes the plan (`previewHashOf`).
3. `applyBookingServiceCorrection` opens one `withOrgCoreTransaction`. Reuse a receipt only for a matching operation key and payload. Use `lockStockWrite` and lock affected bookings and line rows in a stable order. Re-plan and check `previewHash`, permissions, locks and projected balances before writes. Persist the operation and its receipt in that transaction.
   - **In place:** patch title, event type and product on the original ID. Case 1 replaces the open accruals. Case 2 uses `cancelEntryInTx` (D9 releases the old realized accruals), then issues the correct recipe and attaches its realized accruals under the same ID. Case 3 replaces the unposted accrual/draft state and realizes the corrected recipe. Keep or attach the verified sale line to that ID.
   - **Adopt:** release the original's open accruals and cancel its active issue if present. Complete the replacement and issue under its ID, or keep its verified correct issue and accruals. Keep the verified line on the replacement or re-link it to the replacement. Retire the original with a traceable pointer to the receipt and surviving appointment. Never hard-delete either record.
   - **Both:** the line can switch service identity only under the same-price rule. Preserve monetary and fiscal fields. Write before/after appointment IDs, the line action and reversed/issued/kept entry IDs with the audit. A conflict or late failure rolls back booking, line, ledger and receipt together.

### Migration

`stk_corrections`: extend `stk_corrections_kind_chk`, `stk_corrections_source_type_chk` and `stk_corrections_kind_matrix_chk` with `booking_service` / `sched_booking`. Keep the original appointment as the correction source. Record the surviving ID and stock actions in the receipt, including a retained issue. Prove the race with booking locks first. Do not use the presence of a replacement entry as the uniqueness condition, since an adoption can retain an existing issue.

Keep the existing `stk_accruals` conflict arbiter. Changing it to a partial index was incompatible with the actual QA seed's `ON CONFLICT` statement. Preserve an overlapping released accrual's complete history in `stk_corrections.before.archivedAccruals` in the same commit as its replacement row. The local PostgreSQL fixture uses the unmodified index and tests the shared-ingredient case.

### Booking edit (D2)

`patchBooking`: when the service changes on a non-completed booking, replace open accruals in the same transaction as the service change. Completed bookings refuse a service change through the general editor and point to the correction (`409 use_service_correction`). This stops the silent label-only edit.

### Routes

- `src/routes/api/scheduling/bookings/[id]/service-correction/preview/+server.ts`
- `src/routes/api/scheduling/bookings/[id]/service-correction/+server.ts`
- Capability: the route gate is `scheduling:edit`. The service decides whether the window also needs `stock:manage`.

### UI

- `BookingDetailDrawer.svelte`: precise unlinked-sale hint plus "Corregir servicio…" in the kebab menu. For in place, use the house `Picker` (single, `serviceColumns()`). Offer "Usar una cita existente" in the same **…** menu when the original is completed and an eligible replacement exists. Let staff select and identify the replacement before confirmation. After adoption, show the original under the visit as one collapsed **Cita retirada** history line with a receipt link on expansion.
- Window setting: `pos_settings.service_correction_window_hours` (additive column, default 24). `pos_settings` has `pos_settings_lock_*` statement triggers, so check that the update trigger admits the new column. Add a field in POS settings (owner/admin). Qualify end-to-end with a local 168-hour FACES-shaped fixture. Home owns the later activation step setting FACES to 168. Do not write any live organization row from the implementation lane.
- New `BookingServiceCorrectionSheet.svelte` (house `Modal`/drawer, reason chips, preview table). Reuse `CorrectionFlow.svelte` patterns for preview → confirm → receipt. Show the surviving appointment, what happens to the old one, any sale link change, and whether each stock entry is reversed, issued or kept. Deliver a static desktop and phone demo of both paths before Hub implementation.
- S2: `SellCart.svelte`, with a booking badge + swap button opening `Picker` on lines that have `bookingId`; trash keeps the appointment pending (toast only). `submitTicket` checks the same-effective-price guard against server evidence and applies booking service changes inside the ticket transaction without repricing. Persisted amounts and allocations stand. An unprovable or different price refuses and directs staff to read-only POS review.

### i18n, a11y, design

- Paraglide keys in es and en.
- Every action reachable by keyboard; the sheet is a dialog with focus trap and return focus.
- Semantic tokens only; run `bun run lint:design && bun run lint:tokens`.

## Gates (foreground, one at a time)

`bun run test -- <touched test files>`, the SQL integration tests for corrections, and the design lints. Use CI for the full Hub type check. Do not run full svelte-check locally or the full gateway suite.

## Risks

- **Spec 126 facets read accruals.** Flipping old rows to `released` must keep its "posted" view right. Test D8 covers it.
- **Draft entries from failed realizes (case 3)** must not leave two active source entries. Re-plan inside the transaction and refuse `manual_review` when two exist.
- **Retirement touches booking consumers.** Verify calendar, client history, visit membership, unpaid scheduling queues, spec 126 stock facets and spec 133 sale links. The retired appointment is not actionable or counted as active or pending payment. In the visit, its collapsed history line expands to the previous service and correction receipt.
- **Detached issues and fiscal descriptions.** Refuse uncertain stock attribution and do not rewrite a fiscal document even when the internal line description changes. Prove that the preview says this before confirmation.
