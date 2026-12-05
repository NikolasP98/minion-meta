---
id: 2026-12-04-hub-sunat-credit-notes
title: "SUNAT credit notes: a corrected sale gets a matching document"
status: draft
created: 2026-12-04
updated: 2026-12-04
repos: [minion_hub]
tags: [billing, logic, data]
value: 7
effort: M
source: pos-2026-00184-correction-2026-12-02
---

# SUNAT credit notes: a corrected sale gets a matching document

## Owner decision (4 Dec 2026)

Asked "SUNAT: leave this test document and plan credit notes before real emission?", the owner
answered: "Yes, proposal for credit notes".

This proposal answers item 5 of
[`2026-11-14-hub-till-corrections-followups`](2026-11-14-hub-till-corrections-followups.md),
which asked to "confirm what `voidTicket` does to an accepted document; design the credit-note
flow".

## Why

On 2 Dec 2026 a FACES sale, **POS-2026-00184**, was corrected after the fact. The appointment and
the charged line both said "Mentón - Saypha Volume". The right service was "Mentón - Saypha Volume
Plus", at the same price. A one-off script fixed the data and the stock. The electronic document
for that sale still carries the old description.

Today that document binds nothing, because it was sent to SUNAT's test service. Once FACES emits in
production, the same correction leaves a real document that no longer matches the sale. The hub has
no way to fix that document today.

Evidence: hub `origin/master` @ `b6c350cf4`, read only. Paths are relative to `minion_hub/`. No
production database was queried for this proposal.

## AS-IS

### What the hub does

1. **Every document is a test document, by construction.** The emission service allocates numbers
   and writes rows with `environment: 'beta'` only
   (`src/server/services/pos-emission.service.ts:306,324,392,399`). The settings validator accepts
   emission mode `off` or `shadow` and rejects anything else, including a production mode
   (`src/server/services/pos/settings.ts:272`). On 2 Dec all 221 FACES `pos_emissions` rows were
   `environment='beta'`; that count is from the 2 Dec check and was not repeated here.
2. **Test documents bind nothing.** The correction guard counts a document only when it is not
   `error` and not `beta` (`src/server/services/pos.service.ts:1663`). Corrections on FACES sales
   are therefore never blocked by a document today.
3. **No re-emission.** `emitTicketNow` refuses a ticket that already has any emission that is not
   `error`, pending or accepted, with `already_emitted`
   (`src/server/services/pos.service.ts:728-729`). One live emission per ticket is also enforced by
   the index `pos_emissions_org_ticket_live_uniq`
   (`supabase/migrations/20261114120000_pos_emissions_one_live_per_ticket.sql`).
4. **No credit note.** `EmissionDocType` is `'01' | '03'`, factura and boleta only
   (`src/server/finance/emission/types.ts:9`). The XML builder produces an `Invoice` only.
5. **Resumen diario and comunicación de baja exist as library code, unused by the till.**
   `submitResumen` and `submitBaja` are in `src/server/finance/emission/index.ts:75,91`. The till
   sends every document, boletas included, one by one through `emitToBeta` → `sendBill`
   (`src/server/services/pos-emission.service.ts:190`). The reference file records "Comunicación
   de baja window = 7 calendar days" from the CDR (`src/server/finance/SUNAT-API-REFERENCE.md:106`).
6. **A void does nothing fiscal.** `voidTicket` checks period lock, reconciliation, party and shift,
   then reverses money and stock (`src/server/services/pos.service.ts:2767`). It never reads
   `pos_emissions`. With a real document, a void would leave that document live at SUNAT.
7. **The correction flows stop at the document or do not see it.**
   - Spec 120 "Anular y volver a cobrar" (`src/routes/(app)/pos/tickets/[id]/PageBody.svelte:234`)
     voids and re-rings. Spec 120 states that replacing a real document is unresolved and must be
     checked with the accountant (`specs/120-till-corrections/spec.md:389-391`).
   - The same-price swap from hub #671 (`planSaleVariantInTx`,
     `src/server/services/pos.service.ts:1729`) refuses service lines with `line_not_product`
     (`:1749`), and refuses any sale with a real document through the shared guard.
   - Spec 149 (meta draft PR #1097) states that a correction "never changes … fiscal documents",
     and has no case where both the appointment and the charged line are wrong at the same price.

### What SUNAT requires (sources read for this proposal)

| Case | Factura (01) | Boleta (03) |
|---|---|---|
| Wrong description, same price (the POS-2026-00184 case) | Nota de crédito, type **03** "Corrección por error en la descripción", carrying the corrected description | Same, type **03** |
| Lower price, or one line returned | Nota de crédito type **09** "Disminución en el valor" or **07** "Devolución por ítem" (accountant picks) | Same |
| Higher price | Nota de débito (catálogo 10). Out of scope here; use void and re-ring | Same |
| Full void, document already handed to the customer | Nota de crédito type **01** "Anulación de la operación" (or **06** "Devolución total", accountant picks) | Same |
| Full void, document **not** handed over, within 7 calendar days | Comunicación de baja (`VoidedDocuments`, RA) | Comunicación de baja or resumen diario line with estado 3 (accountant confirms which) |
| Issued to the wrong RUC | Nota de crédito type **02** "Anulación por error en el RUC" | Not applicable |

Rules that hold for every row:

- A credit note modifies one earlier document of the **same customer**. The 2025 SUNAT report
  quotes the regulation: credit notes "solo podrán ser emitidas al mismo adquirente o usuario para
  modificar comprobantes de pago otorgados con anterioridad".
- Its series starts with **F** when it modifies a factura and with **B** when it modifies a boleta
  (Anexo N.° 3, field 8).
- For type 03, "se deberá colocar la descripción corregida" (Anexo N.° 3, field 18).
- Types 03, 10 and 13 fall under the regulation's "otros" concept, not anulación, descuento,
  bonificación or devolución (Informe N.° 000057-2025-SUNAT/7T0000, conclusions).
- Boletas and their notes are reported in the daily resumen ("un Resumen Diario con la información
  de las boletas de venta y sus notas asociadas"); factura notes go to SUNAT one by one.
- Comunicación de baja applies only to documents "que no han sido entregadas a sus clientes". FACES
  hands the boleta over at the till, so for FACES a full void will almost always be a credit note
  type 01, not a baja.

**Accountant must confirm** (not settled by what was read): the amounts on a type 03 note (the
original totals or zero); 01 versus 06 for void and re-ring; 09 versus 07 for a lower price;
whether a boleta void goes in the comunicación de baja or as estado 3 in the resumen; whether the
7-day baja window and the boleta send path (resumen versus one by one) are still current, because
the SUNAT guidance page read uses 2012 examples; whether a note may be issued in a month the
accountant has closed.

Sources:

- RS 097-2012/SUNAT, Anexo N.° 3 "Nota de Crédito Electrónica", as amended:
  <https://www.sunat.gob.pe/legislacion/superin/2024/anexo-000032-2024.pdf> (series rule, type 03
  description rule).
- Catálogo N.° 09, 2015 list of codes 01–10:
  <https://www.sunat.gob.pe/legislacion/superin/2015/anexoD-357-2015.pdf>. Codes 11–13 were added
  later and are not used here.
- Restriction on codes 02 and 03 for the documents in art. 24.1, second paragraph:
  <https://www.sunat.gob.pe/legislacion/superin/2021/anexo-165-2021.pdf>. Which documents those are
  was not checked; FACES documents are ordinary facturas and boletas.
- Informe N.° 000057-2025-SUNAT/7T0000 (21 May 2025):
  <https://www.sunat.gob.pe/legislacion/oficios/2025/informe-oficios/i000057-2025-7T0000.pdf>.
- SUNAT orientation page "03. Operatividad" (baja conditions, 7-day window, resumen, F/B series):
  <https://orientacion.sunat.gob.pe/3529-operatividad>.

The gob.pe and `cpe.sunat.gob.pe` pages refused automated reads, and the consolidated text of
RS 097-2012 was not read.

## TO-BE

- When a sale with a **real** accepted document is corrected, the hub issues the matching SUNAT
  document in the same guided flow. The user is told what will be issued before confirming, and is
  never left with a refusal that has no next step.
- A credit note is a `pos_emissions` row with document type `07`, its own series (B… for boleta
  notes, F… for factura notes), the catálogo 09 type, a reason, and a link to the emission it
  modifies.
- Sales with only test documents behave exactly as today: corrections pass, and nothing fiscal is
  issued.

Invariants that must not change:

- A document is never edited or re-sent under its own number. Corrections are new documents.
- Money, stock and the correction receipts behave as specs 120, 124 and 149 define.
- Production emission stays impossible until it is switched on separately (S5).

## DELTA

| # | Transition | Proof |
|---|---|---|
| D1 | `EmissionDocType` gains `'07'`. A `CreditNote` UBL builder writes `BillingReference` (original serie-número and type), `DiscrepancyResponse` (catálogo 09 code and reason) and the lines | Golden XML fixture per note type; beta `sendBill` accepted for a factura note |
| D2 | The resumen builder accepts note lines that reference a boleta (`summary.ts` accepts only `03` today) | Beta resumen with one boleta and one note, CDR accepted |
| D3 | `pos_emissions` gains `modifies_emission_id`, `note_type`, `reason`. `pos_emissions_org_ticket_live_uniq` is narrowed to `doc_type in ('01','03')`, so a note can hang off the same ticket | Migration test; SQL test: one live boleta plus one live note on one ticket |
| D4 | Note series: one active series per (org, `07`, environment, modified type). The current index `pos_series_one_active_per_env` (org, doc type, environment) allows only one, but notes need a B series and an F series | Migration test; allocator test for both series |
| D5 | `emitCreditNote(ctx, { emissionId, noteType, reason })` refuses a missing, `error` or `beta` original, a different customer, and a total above what is still uncredited | Service tests, one per refusal |
| D6 | `voidTicket` on a sale with a real document issues a type 01 note (or the baja the accountant picks) in the same flow; the confirm dialog names the document | Service test with a non-beta fixture; mounted dialog test |
| D7 | Spec 120 "Anular y volver a cobrar" shows that the old document gets a credit note and the new sale gets a new document | Mounted test |
| D8 | `emitTicketNow`'s `already_emitted` message names the next step ("Corregir la venta" issues a credit note) | Unit test on the message |
| D9 | The #671 swap and spec 149 D13 (below) on a sale with a real document issue a type 03 note with the corrected description, instead of refusing | Service tests with non-beta fixtures |

## Addendum for spec 149: D13

Add this to `specs/149-booking-service-correction/spec.md` in PR #1097. This proposal does not edit
that PR.

In **Rules**, after "Money never moves.":

> - **When the charged line is wrong too, at the same price.** If the appointment's sale line holds
>   the same wrong service, and the new service has the same catalogue price, the sheet also offers
>   "Corregir también la línea cobrada". In the same transaction the line's service and description
>   change to the new service. Price, totals, discounts and payments stay byte-identical. If the
>   sale has a document that is not `error` and not `beta`, the apply also issues a credit note type
>   03 with the corrected description (proposal `2026-12-04-hub-sunat-credit-notes`, slice S4).
>   With no document or a test document, nothing fiscal happens. A different price keeps today's
>   pointer to spec 120's "Anular y volver a cobrar".

In the DELTA table:

| D13 | Same-price charged-line correction from the 149 sheet: line service and description follow the appointment; money untouched; a credit note type 03 only for a real document | SQL integration on the POS-2026-00184 fixture: line = Volume Plus, totals and payments byte-identical, no new emission under `beta`; with a non-beta fixture, exactly one `07` emission with `note_type='03'` linked to the original |

In **Non-goals**, change "Price, payment and fiscal corrections stay with spec 124/120" to "Price and
payment corrections stay with spec 124/120; the same-price description fix is D13".

D13 ships the line change without the note first. The note part waits for S4 here.

## Existing test documents and the switch to production

**Existing documents: do nothing.** The 221 FACES documents went to SUNAT's test service. They are
not in SUNAT's real records, the hub already treats them as binding nothing, and a credit note
against them would also have to be a test document. POS-2026-00184's test document stays as it is.

Before production emission is switched on, all of this must be true:

1. S1–S4 are built and proven against the test service, including a resumen that carries a note.
2. Every path that changes a sale with a document (void, re-ring, #671 swap, spec 149 D13, price
   correction) either issues the matching document or refuses with a next step. A test lists the
   correction refusal codes and fails when a new one appears without a fiscal decision.
3. The accountant has signed off the case table above and the open questions below.
4. The boleta send path is decided: resumen diario, or one by one as today in the test service.
5. The org has a real certificate, production series for boletas, facturas and both note series,
   and a production mode that the settings validator accepts.
6. Pending and failed notes appear in the hub inbox, like pending documents do today
   (`src/server/services/inbox/rules/sunat-pending.ts`).

## Slices (smallest first)

- **S0, no code.** The accountant answers the questions below and confirms the case table.
- **S1, library.** D1 and D2. A credit note builder and resumen note lines, tested against the test
  service only.
- **S2, data.** D3, D4 and D5. Columns, indexes, note series and `emitCreditNote`, test service
  only.
- **S3, void paths.** D6, D7 and D8. Void and "Anular y volver a cobrar" issue a type 01 note; the
  `already_emitted` refusal points to the correction.
- **S4, same-price fixes.** D9 and the note part of spec 149 D13. The #671 swap and the 149 sheet
  issue a type 03 note instead of refusing.
- **S5, production switch.** Its own proposal and spec, gated on the owner and the accountant.

## Open questions

Owner:

1. Must the patient receive the credit note (PDF by WhatsApp or email), or is it filed only?
2. Who may issue a credit note: the people who may void today, or a manager only?
3. Should a same-price description fix issue the note automatically, or ask first?

Accountant:

1. Which catálogo 09 code per case (03 for description; 01 or 06 for void and re-ring; 09 or 07 for
   a lower price)?
2. On a type 03 note, are the amounts the original totals or zero?
3. Is a comunicación de baja ever right for FACES, given that boletas are handed over at the till?
4. Do boletas and their notes go in the resumen diario in production, or one by one?
5. Can a note be dated in a month already closed in the books, and how does it appear in SIRE?
6. Which series names for notes (for example `BC01` and `FC01`)?

## Out of scope

- Notas de débito.
- Switching production emission on (S5).
- Re-emitting or crediting the existing test documents.
- Hub code in this proposal, and edits to meta PR #1097.

## Definition of done

The accountant has answered the questions, spec 149 carries D13, and S1–S4 each have a merged spec
with the proofs listed in the DELTA table.
