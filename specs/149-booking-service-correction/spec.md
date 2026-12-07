---
id: 149-booking-service-correction
title: Fix the wrong service on an appointment in one step (stock follows, money does not move)
stage: spec
status: draft
verdict: approved
pass: 1
created: 2026-11-25
updated: 2026-12-07
repos: [minion_hub]
tags: [ui, data]
relationship: extends
related: [124-stock-correction-workflow, 133-pos-session-existing-appointment, 126-booking-product-consistency, 140-record-lock-policy]
---

# Feature Specification: Fix the wrong service on an appointment in one step

**Hub drafts**: [#827](https://github.com/NikolasP98/minion_hub/pull/827) is the independently reviewable D9 prerequisite. [#828](https://github.com/NikolasP98/minion_hub/pull/828) carries the transaction and drawer. [#830](https://github.com/NikolasP98/minion_hub/pull/830) is checkout prevention, stacked on #828.

**Created**: 2026-11-25

**Status**: Draft PR. The owner approved building the same-effective-price case for both modes. Home inspected both phone screenshots and supplied the T018 demo link in the owner's chat before Hub implementation began. This is evidence of presentation, not of the owner opening the demo. This is data-tagged work, so Home retains the merge gate. Item 95 and [meta #1192](https://github.com/NikolasP98/minion-meta/pull/1192) own future commercial adjustment rules.

**Input**: Owner, 2026-11-25: "there has to be a simpler way to make this change in case of a mistake. … Design the happy path and spec. Backend should be able to handle these short-term fixes."

**Related**:
- 124 owns the correction engine (preview, operation key, reason, receipt). Its US3.2 explicitly **blocks** booking-owned consumption, so this spec adds that missing kind.
- 133 links a cart line to an appointment that already exists. 149 changes **which service** a linked appointment is.
- 126 reads the products and stock of a visit. Its readers must keep agreeing after a correction.
- 140 decides when a record is locked. A correction obeys it.

## The incident: POS-2026-00180 (FACES, 2026-11-25)

Read-only prod reads, 2026-11-25 ~19:30 Lima. Hub `origin/master` `133c4154`.

1. At 19:07 staff booked four appointments for one client visit, all at 18:00. They were Reserva de Consulta, Labios Aileene vol. 3, Mentón Aileene Vol 3 and **Rino Sculpt Aileene Vol 3**. Each Aileene appointment reserved 1 × Aileene Vol 3.
2. The rino should have been Saypha. At 19:16 the cashier fixed it in the cart. The cart can only **delete** a line that belongs to an appointment (`SellCart.svelte` `remove(i)`), so the cashier deleted the rino line and added "RinoSculpt - Saypha Volume Plus" as a new line. The sale charged S/ 3,200 by card, and the Saypha line has no appointment.
3. At 19:17 the whole visit was completed. Completing an appointment issues what it reserved (`applyBookingStatus` → `realizeAccruals`, `src/routes/api/scheduling/bookings/_handlers.ts` ~373). The rino appointment still said Aileene, so it issued Aileene Vol 3 as STE-2026-00741.
4. Result:
   - The money is right.
   - Stock is wrong by one unit each way: one Aileene too few and one Saypha too many.
   - The client's history shows an Aileene rino.
   - The Saypha line has no appointment, so the schedule step may treat it as paid but not yet booked.
   - The staff member could not fix any of this. They sent a voice note asking how.

### What happened next (27/11 to 29/11)

- **27/11 21:22, staff tried to fix it themselves** in the way spec 116 intends ("a closed appointment is corrected by a new booking"). They added a fifth appointment to the same visit, "RinoSculpt - Saypha Volume Plus" for 25/11 18:00 (`accepted`, open reservation of 1 Saypha), and the sale's Saypha line was linked to it. The old Aileene rino stayed `completed`, with its Aileene issued. Completing the new appointment would have taken out Saypha a second time.
- **28/11, hand repair of the stock** (owner: "fix the stock by hand"): STE-2026-00741 cancelled (+1 Aileene) and STE-2026-00757 posted (−1 Saypha).
- **29/11, hand cleanup** (owner: "Please address these items"), via hub services in a one-off script (`hub-fix180/scripts/local-faces-pos180-cleanup.ts`, preview first, idempotent, JSON backup):
  1. Released the old rino's reservation, whose movement was already cancelled. No service can do this; it was one guarded `UPDATE`.
  2. Deleted the duplicate Aileene rino through `deleteBooking`, which refused before step 1 because a realized reservation blocks a delete.
  3. Cancelled STE-2026-00757.
  4. Completed the staff's Saypha appointment through the normal completion path, which issued STE-2026-00758.
  Net stock is unchanged (Aileene 17, Saypha 73). The visit now reads Consulta, Labios, Mentón, RinoSculpt-Saypha, each linked to its sale line, with one realized reservation each.

## AS-IS (source reading at `133c4154`; items 2 and 3 are not reproduced at runtime)

1. **The cart cannot change the service on a booked line.** It can only delete the line. Deleting it leaves the appointment in the visit with its old service. The app gives no warning (`SellCart.svelte`).
2. **Editing the service on an appointment changes only the label.** `patchBooking` (`scheduling-bookings.service.ts` ~3040) writes `eventTypeId`/`productId` but never re-accrues, and no route calls `accrueConsumption` after a patch. Completion then realizes the **old** open reservation (`realizeAccrualsInTx` builds lines from the open accruals, `stock-accruals.service.ts` ~395). So fixing the service **before** completion still issues the wrong supplies.
3. **After completion nothing can be corrected.**
   - Reservations that are settled never re-accrue ("a source with any realized/released row is settled and never resurrected", `stock-accruals.service.ts` ~81).
   - The correction engine supports only `sale_variant`, `sale_stock_repost`, `receipt_replace`, `product_mapping` and `receipt_chain` (prod check constraint `stk_corrections_kind_chk`). Spec 124 US3.2 deliberately refuses booking-owned stock.
   - The ticket "swap" (spec 120 S4) only works on **product** lines at the **same catalogue price** (`src/lib/pos/swap-options.ts`), so it cannot turn a service into another service.
5. **The intended fix for a closed appointment is only half built.** Spec 116 (`scheduling-bookings.service.ts` ~1049) says a closed appointment "is corrected by a new booking, never reopened". The new booking gets made, but nothing retires the old one: it stays `completed` and keeps its issued stock. It cannot be cancelled (`BookingTransitionError`). It cannot be deleted while a realized reservation exists (`collectBookingReferences`). The visit ends up with two appointments for one procedure, and two stock-outs once both are completed.
6. **Cancelling an appointment's stock movement leaves the appointment wrong.** Stock → "Anular" (`cancelEntryInTx`) reverses the ledger, but the appointment's reservation row stays `realized` and points at the cancelled movement. The appointment's stock view still claims the supply was used, and the appointment cannot be deleted. Found on STE-2026-00741; FACES had no other such row on 29/11.
7. **A late-added visit member sits in the past as `accepted`.** The 27/11 appointment was dated 25/11 and nothing asked anyone to complete or close it. It would have stayed "upcoming" in the past, holding a Saypha reservation (spec 134/135 territory).
8. **The charged name differs from the appointment name on purpose in 12 FACES sales.** "Afinamiento de Rostro (completo)" (no recipe, the price staff charge) sits on "Afinamiento Facial (individual)" appointments (recipe: 6 ml Ácido Desoxicólico), plus one NCTF-3S on an NCTF-1S. Stock follows the appointment, which is right. So "names differ" is not a mistake signal.
4. **Today's only fix is by hand.** Someone cancels the stock movement, posts a manual issue, and asks a developer to edit the appointment and relink the sale line in SQL. That takes four steps across three screens, plus a developer.

## TO-BE

### Happy path (what staff do)

**Correct this appointment (default):**

1. Staff open the appointment "Rino Sculpt Aileene Vol 3" (calendar → drawer). The drawer shows a hint: **"Se cobró como RinoSculpt – Saypha Volume Plus (POS-2026-00180). ¿Corregir la cita?"**
2. One tap on **Corregir** opens a confirmation sheet with **Cambiar en esta cita** selected:
   - Servicio: ~~Rino Sculpt Aileene Vol 3~~ → **RinoSculpt – Saypha Volume Plus**
   - Stock: **devuelve 1 Aileene Vol 3 · saca 1 HA Saypha Volume Plus**
   - Cobro: **sin cambios** (S/ 900 ya cobrado en POS-2026-00180, ahora unido a esta cita)
   - Motivo: chips "Me equivoqué de servicio" (default) / "El paciente cambió" / otro (text)
3. Staff tap **Confirmar**. A toast says "Cita corregida · stock actualizado", with a link to the correction receipt. The same appointment ID remains in the calendar, client history and visit. Its title, event type and product now reflect the corrected service.

Without the hint, the drawer's kebab item **"Corregir servicio…"** opens the house **Picker** window (`src/lib/components/ui/Picker.svelte`, `selectionMode="single"`, the shared `serviceColumns()`, services only). The current service shows as picked. The sale's unlinked service lines for this client are listed first. Picking a row opens the same confirmation sheet.

**Adopt an appointment that staff already made (27/11 precedent):**

1. From the original appointment drawer’s **…** menu, staff choose **Usar una cita existente**, then pick the replacement from eligible appointments in the same visit. Do not add a second adoption button to the drawer body. This action never creates an appointment.
2. The preview names both appointments and shows that the replacement stays active and the original is retired. It identifies the line that stays on, or is re-linked to, the replacement, and shows which stock moves will be reversed, issued or kept. The replacement's service comes from the appointment staff selected. If the only verified charge is an unlinked sale line, staff must choose that line before confirmation. An unresolved choice refuses.
3. Staff confirm once. The replacement is completed if needed. The original leaves the active visit and pending-payment lists. Keep it as one collapsed **Cita retirada** line under **Servicios de la visita**, with no appointment actions. Expand it to see its former service and the correction receipt, which links both IDs.

**At checkout (prevent the mistake):**

4. A cart line that belongs to an appointment shows a "Cita 18:00" badge and gets a **"Cambiar servicio"** icon button next to the trash icon. The button opens the house **Picker** window, the same primitive and service columns the appointment form uses, filtered to services, with the current service marked as picked. On a phone it opens as a bottom sheet (`compactPresentation="sheet"`). Picking an eligible same-effective-price service closes the Picker. The line keeps its appointment, customer-agreed price and allocations. A caption says the appointment changes when the sale is charged. When the sale is charged, the appointment and its reservation change in the same transaction. Completion later issues the correct recipe. If sameness cannot be verified or a real price difference exists, refuse the switch and show read-only POS review.
5. Deleting a booked line just removes it from this sale. **The appointment stays pending**, so it can be paid later or on a separate sale. No dialog appears; a toast says "La cita de las 18:00 queda pendiente de cobro". (Owner, 2026-11-26.)

### Rules

- **Money never moves.** A correction changes the appointment, its reservation or issued stock, and its link to a sale line. It never changes prices, totals, payments, payment dates or fiscal documents. If correcting the charged line would change the agreed amount, refuse without writes and show the linked sale as the next step (spec 124/120). A catalogue-price difference alone is not a reason to charge again when the correct service was already sold and only the appointment or link is wrong. The same-price guard still applies if the charged line itself needs substitution. The [price-difference decision brief](price-difference.md) evaluates a future commercial workflow. It does not change this rule or approve a price adjustment.
- **In-place correction keeps the original appointment ID.** Update title, event type and product together. The server chooses the stock case:
  1. *Appointment not completed*: change the service and **re-accrue** the open reservation to the new service's recipe. This also fixes AS-IS item 2 for every edit of the service, not only corrections.
  2. *Completed, stock issued*: in **one transaction**, cancel the issued movement (append reversal rows, never delete ledger history), release the old accruals and issue the correct recipe under the same appointment. Its new realized accruals point to the new entry. Change the service, reconcile the sale line and write the correction receipt in that transaction.
  3. *Completed, stock not issued* (a warning or a draft): change the service, re-accrue, then retry the existing realize.
- **Short-term fixes need no manager, and "short-term" is an org setting.** A new setting, `pos_settings.service_correction_window_hours`, defaults to **24 hours** for new orgs. **FACES is set to 168 (7 days)** (owner, 2026-11-26). The window is measured from the appointment's start time, which staff can see on the calendar. Within the window, anyone who can edit appointments may correct a completed appointment, unless spec 140 locks it. Outside the window, or when 140 locks it, the correction needs `stock:manage`, plus the owner unlock when 140 requires it. A locked accounting period refuses the correction outright. Owners and admins edit the window in POS settings. Appointments that are not completed (case 1) need no window.
- **The hint is precise, not a name comparison** (AS-IS item 8). It shows only when an appointment of the visit is `completed` **and not linked to any live sale line**, while a live sale of the same client on the same day has a service line **with no appointment**. That is the POS-2026-00180 pattern; FACES had 0 other matches on 29/11, against 12 intentional name differences.
- **Adoption replaces the active visit member, not the receipt history** (AS-IS item 5). For a completed original, adopt only a different, existing, `accepted` or `completed` appointment for the same org, client and visit, with the intended service. Retire the original without reopening or hard-deleting it. Release its open accruals and reverse its issued entry if still active. Complete the replacement and realize its recipe under its own ID if needed. If it already has exactly one valid issued entry for the right recipe with matching realized accruals, keep it and do not issue again. A cancelled original entry is not reversed twice. Confirm only when the resulting stock has one correct issue (or none for a recipe with no stock items) and no realized accrual points to a cancelled entry. Retirement, stock, sale link and audit commit together.
- **Cancelling an appointment's movement releases its reservation** (AS-IS item 6). `cancelEntryInTx` releases the matching `realized` reservation rows in the same transaction when the movement's `metadata.source` is `booking`, so the appointment's stock view and delete rules stay true.
- **Use one verified live service line.** Validate the organization and client as in spec 133, and find live links on both the original and any replacement before applying:
  - **In place:** keep a line already linked to the original. If that line has the wrong service, allow a same-price service substitution only. Update the line's service identity and description without rewriting its monetary fields or fiscal documents. If the intended service was already sold on a verified unlinked line, link it to the original without changing the line's service or amounts.
  - **Adopt:** keep the existing link if the correct line is already on the replacement, as on POS-2026-00180. Otherwise move the original's verified line or link the selected unlinked line to the replacement. Apply the same same-price rule if the line's service must change. The retired appointment must not keep a live sale link.
  - Do not infer a charge. If the appointment is verified unpaid, keep it unpaid. Refuse a void sale, non-service line, unrelated booking, conflicting live links or unresolved choice of lines. Never replace an intentional service mapping based only on a name difference.
- **Refuse without writes** for an ineligible or already retired replacement, an ambiguous stock source (including a detached manual issue that could double consumption), an unavailable recipe choice, insufficient stock, a stale preview, a price-changing substitution, or a missing required permission/unlock. Do not reschedule, change the client or practitioner, or turn a correction into a fiscal edit. A locked accounting period always refuses.
- **Recipe choices** (spec 131 substitutes): if the new service's recipe has a choice, the sheet asks for it. It never guesses.
- **Short bin**: if the new supplies are not in stock, the correction is refused before anything changes. The sheet names the item and quantity, using the existing negative-stock refusal. A half-applied correction never commits.
- **Idempotent**: one operation key per sheet. A retry or a double tap returns the same receipt. Two people correcting the same appointment get one win and one "ya se corrigió" refusal.
- **Same backend for people and agents.** The preview and apply endpoints carry every rule above. Support, scripts and agents use the same API with the same permissions and never touch SQL. The UI only displays the preview.

### API (backend owns the whole fix)

- Both endpoints take an explicit target: `{ mode: 'in_place', toProductId | toEventTypeId }` or `{ mode: 'adopt', replacementBookingId }`, plus `ticketLineId?` and `choices?`. The route ID always identifies the original appointment.
- `POST /api/scheduling/bookings/:id/service-correction/preview` → mode, stock case, before/after booking IDs and services, stock actions and deltas, unchanged-money facts, line action, lock/window state, typed refusal if blocked, and `previewHash`.
- `POST /api/scheduling/bookings/:id/service-correction` takes the same target plus `reason`, `previewHash` and `operationKey`. The receipt records original and surviving booking IDs, before/after service, sale line action, and the reversed, issued or retained stock entry IDs when present.
- Typed refusals, each with a Spanish message: `stale_preview`, `already_corrected`, `period_locked`, `record_locked`, `needs_manager`, `negative_stock`, `choice_required`, `line_not_linkable`, `same_service`, `replacement_not_eligible`, `price_change_not_allowed`, `manual_review`.

## DELTA

| # | Transition | Proved by |
|---|---|---|
| D1 | `stk_corrections` accepts `kind='booking_service'`, `source_type='sched_booking'`. The additive constraint matrix allows absent entry IDs when no reversal or issue is needed and distinguishes an issued entry from a retained one in the receipt | migration test + SQL integration test |
| D2 | `patchBooking` service/product change on a non-completed appointment re-accrues the open set (case 1); completion then issues the new recipe | service unit test: change Aileene→Saypha, complete, ledger = 1 Saypha |
| D3 | `correctBookingService` preview/apply in `stock-corrections.service.ts`, reusing `cancelEntryInTx`, `createServiceIssueInTx`, `submitEntryInTx`, the preview/payload hashes, record locks and audit | SQL integration: incident fixture → Aileene +1, Saypha −1, booking product = Saypha, ticket line linked, payments/totals byte-identical |
| D4 | `pos_settings.service_correction_window_hours` (int, default 24, check 1–8760) + POS settings field. Within the window: scheduling edit; outside: `stock:manage`; period lock refuses. FACES row set to 168 | migration test; capability matrix test (3 personas × inside/outside/locked); settings form mounted test |
| D5 | Idempotency and race: same key → same receipt; two keys concurrently → one applied, one `already_corrected` | concurrency integration test |
| D6 | Drawer hint + "Corregir servicio…" sheet (Spanish/English, keyboard reachable, design tokens) | mounted test + Storybook story + browser check at phone and desktop width |
| D7 | Cart booked lines show the appointment badge and a "Cambiar servicio" button that opens `Picker` (single, services, current marked picked). An eligible change keeps `bookingId` and agreed amounts. Submit verifies same effective price and changes the booking service in the ticket transaction. Trash removes the line, keeps the appointment pending and shows a toast | mounted test + `submitTicket` integration test, including direct price-change refusal |
| D8 | Spec 126 visit stock and sold facets agree after a correction (old rows `released`, new rows realized) | facet regression test on the incident fixture |
| D9 | `cancelEntryInTx` releases `realized` reservations whose `realized_entry_id` is the cancelled movement (booking-sourced only); the appointment can then be deleted | SQL integration: complete → cancel movement → reservation `released`, `deleteBooking` succeeds |
| D10 | Hint rule = completed + unlinked appointment AND same-client same-day live service line with no appointment; never a name comparison | unit test with the incident fixture (fires) and an "Afinamiento completo on individual" fixture (silent) |
| D11 | "Usar una cita existente": one transaction retires the original, reconciles the sale line and completes or retains the replacement with one correct realized stock issue | SQL integration on the 27/11 state plus already-issued replacement and refusal fixtures. One active visit member, one link and no duplicate issue. Mounted test: enter adoption from **…** and check the retired original renders as one collapsed, non-actionable history line with a receipt link |
| D12 | With the existing appointment-lifecycle rollout enabled, the drawer flags an accepted member whose local date is past as needing completion review. This does not change the member's persisted status or enable the rollout | fixture at prior local date with rollout on and off |
| D13 | Correct an already-linked, wrong service at the same price without altering totals, payments or fiscal records. Refuse a price-changing substitution | SQL integration on a synthetic POS-2026-00184 fixture plus a different-price refusal fixture |

## Slices

Current Hub evidence at `c714630e96775bf7c67c1a16d60d1070457a782c` changes the implementation order, not the approved product paths:

- #810 (`pos/sale-appointments.ts` and `realizeAccrualsInTx`) recognizes verified sale-owned consumption. Do not post again or detach a sale-owned movement. Refuse ambiguous ownership, including a plausible detached issue, and leave unrelated sale and stock rows untouched.
- #819 owns the optional lifecycle flag and #821 owns the drawer's one service-action menu. Preserve both. Adoption adds one entry in that menu. A retired booking must be excluded from active/calendar/payment admission without reopening it or turning it into an ordinary cancellation that would reverse redemptions or broadly detach lines.
- #824 can absorb a reversal or issue into a physical count. This correction instead refuses counted/absorbed stock before writes, and must not treat the environment flag as proof that a persisted checkpoint or skip does not exist.
- The current `stk_accruals_org_source_item_uniq` spans released rows and QA's `seed/stock.ts` relies on it as an `ON CONFLICT` arbiter. Keep it. When the new recipe reuses a released ingredient under the same appointment ID, archive the complete, exact released row in the immutable correction receipt before replacing the live reservation. Non-overlapping released rows stay in place. The reversal, archive and reissue are atomic.
- Spec 140 currently exposes record-ID lock/unlock only for stock receipts. Do not pass a booking ID through the stock-receipt route. A locked month is a hard refusal. A booking lock with no supported owner unlock must fail closed until the booking-specific opt-in is reviewed.

- **D9, prerequisite** (Hub #827). Release exactly the cancelled booking movement's realized accruals in the cancellation transaction while preserving its historical linkage and amounts.
- **S1a, transaction and read contracts** (D1–D5, D8, D10, D11, D13). Deliver and prove both modes before wiring the drawer.
- **S1b, drawer and receipt** (D6, D11 history, D12 coordination with #819). Preserve existing controls and show no difference-price action except read-only review.
- **S2, prevent at checkout** (D7). It depends on S1's service-change path.
- **Data repair of POS-2026-00180.** Done by hand 28–29/11 (see "What happened next").

## Non-goals

- Changing what was charged. Price, payment and fiscal corrections stay with spec 124/120 and the till corrections.
- Corrections older than the period lock, or any bulk historical repair (spec 122/144).
- Changing the date, time, professional or client. This feature changes only the service.
- A hub MCP tool. The API is agent-ready, and a tool can wrap it later.

## Design review before Hub implementation

Show the owner a self-contained Spanish desktop and phone demo of both drawer paths before any Hub implementation. Use the Hub component manifest, Storybook and semantic tokens as references. The demo uses synthetic data and performs no writes. It does not start S2 or replace the later Storybook and browser checks on working Hub code.

## Owner decisions (2026-11-26)

1. Window = configurable per org (`pos_settings.service_correction_window_hours`): FACES 7 days, 24 h default for new orgs.
2. Deleting a booked line at the till keeps the appointment pending ("it can be paid later or separately"). No dialog.
3. Service choice uses the house Picker primitive ("a primitive picker element that should pop out"), not an inline list.

## Owner decisions (2026-12-06, item 78 and demo follow-up)

4. How should a service correction work? **"Change it on the same appointment, plus a way to adopt a replacement staff already made"**. This is a narrow exception to spec 116's replacement convention. Neither mode reopens a closed appointment.
5. Approve spec 149 for build with that answer (design demo first)? **"Yes"**. This is build approval after the demo gate, not merge approval.
6. Where should staff start adoption? **"in the ... menu"**. Put **Usar una cita existente** in the original appointment drawer’s **…** menu.
7. How should the original appear after adoption? **"collapsed line"**. Keep the retired appointment visible as one collapsed history line in the visit, outside its active services.
8. What if the price changes? **"hmmm we need to consider the logistics and business logic for this in detail."** No repricing policy was approved. See the [price-difference decision brief](price-difference.md).
