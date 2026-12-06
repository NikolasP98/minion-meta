---
id: 2026-12-05-receipt-cost-from-invoice-addendum
title: "Addendum to spec 144: receipt cost comes from the invoice's own fields, and the owner decides how past costs are corrected"
status: draft
created: 2026-12-05
updated: 2026-12-05
repos: [minion_hub]
tags: [data, logic]
effort: M
source: erp-books-icm-2026-12-05
---

# Addendum: receipt cost from the invoice, and how past costs are corrected

This addendum extends existing work and does not replace any of it:

- **Spec 144 "Stock value always adds up"** (minion-meta PR #1072, draft; hub PR #721, draft). Its item 5 adds a non-blocking warning when a receipt line's unit cost is at least 2.5× or at most 1/2.5 of the item's average. This addendum keeps that rule and threshold.
- **Spec 123** (FACES receipt valuation) and its open-ends ledger `2026-11-17-faces-receipt-valuation-open-ends`; hub PR #685 (draft, operator CLI for a mis-valued receipt chain).
- **Spec 124** (stock correction workflow) and hub PR #684 (merged: correct a stock receipt with preview, reason and one-time confirm).
- Hub PR #696 (draft: stock ledger rows are final), PR #697 (draft: each ledger row records when it was written), PR #695 (draft: one live stock movement per source).
- **Spec 149** (minion-meta PR #1097, draft: fix the wrong service on an appointment in one step) and **proposal #1166** (open: SUNAT credit notes).

## Problem

Evidence: the FACES invoice review of 2026-12-04/05 (MINION memory `faces-unit-costs-from-invoices-2026-12-04.md`; claude-mem #48611). It is a preview only; nothing was applied. Six FACES receipts carry the wrong unit cost, with four kinds of error:

| Kind | Example | Factor off |
|---|---|---|
| Wrong currency | STE-2026-00559 took the invoice's US$ subtotal before IGV as soles, spread over 89 units; the invoice lists 50 | about ÷7 (currency, IGV and quantity together; the other 39 units are unexplained) |
| Line total typed as the unit rate | STE-2026-00555: rate 880, real 51.92 | × the quantity |
| Wrong quantity | STE-2026-00635 spread over 1,456 U; the invoice is 2,000 U | ×0.73 |
| Tax left out | the F001-8564 receipts were entered before IGV | ÷1.18 |

The same kind of error happened before: on 2026-11-17 one wrong rate spread into stock value and 22 realized treatment costs (claude-mem #42562); on 2026-08-28 a correction lowered total stock value by 28% (#36229).

Two gaps remain after spec 144:

1. **The hub stores only a unit rate.** The invoice's currency, exchange rate, tax-inclusive flag, invoice quantity and line total are not kept as fields, so a reviewer has nothing to compare the rate against except the item's average.
2. **No written rule says how a past cost is corrected.** The merged receipt fix (hub #684) throws on adjustments and transfers. Past repairs were one-off scripts (POS-2026-00180, POS-2026-00184, the receipt-rate script), and one pre-apply backup was 0 bytes (handover `pos180-spec-149.md`, 2026-11-28).

## Proposed change

1. **Store what the invoice says and derive the rate.** A receipt line records currency, exchange rate, tax-inclusive flag, invoice quantity and line total. The unit rate in soles is computed from them: `line total × exchange rate ÷ (1.18 if entered without IGV and the org keeps IGV included) ÷ invoice quantity in stock units`.
2. **Keep spec 144's 2.5× warning** and run it on the derived rate.
3. **Write down one correction rule** after the owner answers the question below, and route every future cost correction through it.

**Example (illustrative numbers).** An invoice line reads 10 units, US$1,000.00 including IGV. Staff enter currency USD, exchange rate 3.451, tax included, quantity 10 and total 1,000.00. The hub stores S/ 3,451.00 as the line value and S/ 345.10 as the unit rate. It never asks for a unit rate.

## Experiment, measure and baseline

Everything below runs locally with no production data.

1. **Property tests** for the derivation (Effective Software Testing ch. 5; a library such as fast-check). For random quantity, total, currency and exchange rate, the stored line value equals the input total in soles to the cent. A USD line without an exchange rate is rejected.
2. **Replay the six bad receipts** from the 2026-12-04 preview twice: once through the derivation with the invoice's fields, once through spec 144's 2.5× warning alone. Count catches separately.
   - Expected, not yet measured: the 2.5× warning catches total-as-rate errors when the quantity is 3 or more, and currency errors when the item's average is right. It never catches a missing 18% IGV or the 1,456-vs-2,000 quantity error. Only the stored invoice fields catch those.
3. **False warnings.** Run the 2.5× warning over the last 50 correct receipts. Target: at most 2 warnings.

| Measure | Baseline | Target |
|---|---|---|
| Bad receipts caught at entry (replay) | 0 of 6 (no check existed) | 6 of 6 with invoice fields; warning-only count reported separately |
| Warnings on the last 50 correct receipts | not measured | at most 2 |
| Receipt-cost fixes per month | at least 3 episodes August–December | falling |

## Questions for the owner

1. **How should a wrong past cost be corrected?**
   - **Repost forward:** cancel and re-post from the wrong entry's date, recomputing every later average rate and treatment cost. ERPNext calls this "Repost Item Valuation". Past reports change.
   - **Variance today:** post the difference at today's date and leave past periods as they were. Past reports stay fixed; the difference shows in this period.

   The owner's stated preference, fix the source sale rather than add an adjustment (`faces-stock-count.md`, 2026-12-04), is closer to repost forward. This addendum does not decide it.
2. **IGV in cost (for the clinic's accountant).** On 2026-12-05 the owner chose to keep IGV included in stock cost. IAS 2 excludes from cost any tax the business later recovers. Whether FACES recovers IGV depends on its tax regime. That is the accountant's call, not an engineering choice.

## Needs the owner's go-ahead

- The schema change for the invoice fields on receipt lines (a migration).
- Any correction of the six existing receipts in production. Each correction follows the chosen rule and needs its own approval.
- Production reads for the false-warning baseline, if the 50 correct receipts are taken from FACES rather than from a seed.

## Not covered

- Landed cost (freight and customs spread over lines): a later step if invoices start carrying it.
- A unit-of-measure table with conversion factors (report row E4; spec 159 fixed only the picker's duplicates).
- Credit notes for corrected sales: proposal #1166.
- Negative stock policy (issues posted before receipts): spec 144 item 1 covers the engine side.
