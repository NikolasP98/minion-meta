---
id: 2026-12-06-pos-service-price-correction
title: Review appointment service price differences in POS
status: review
created: 2026-12-06
updated: 2026-12-07
repos: [minion_hub]
source: item-95
tags: [billing, data, ui]
---

# Review appointment service price differences in POS

Item 95 asks what happens when the correct appointment service costs more or less. Staff need to correct the service without losing the appointment or accidentally charging twice, posting stock twice, or changing a fiscal document by editing a ticket.

## AS-IS

**Agenda → Cobrar en POS → Punto de venta / Vender** can charge a matching existing appointment. Removing a booked cart line only removes it from that sale. Adding a different service does not move the link to it. **Agenda → Servicios → …** can reorder, separate or remove a row, not correct its service and stock together. The current Ticket POS swap is for products, not a service adjustment. See the [source comparison and examples](../specs/20261206-pos-service-price-correction/research.md).

## TO-BE

Keep item 78 / spec 149 for corrections that do not change the amount agreed with the customer. Keep the same appointment by default or explicitly adopt one the team already made. Reconcile the sale link and the actual supplies, with a receipt. If the change really changes the agreed amount, stop the Agenda write and send the user to the correct POS context. Show what differs and who has to act. Do not create a charge, refund, credit or fiscal change just by opening the handoff.

Show the separately proposed POS workflow from verifying customer-agreed versus catalog amounts through the linked stock and sale review, customer and manager agreement, separate settlement, unresolved-outcome recovery and receipt. Keep the original payment. Start with one fully paid direct-pay service, one verified allocation/tender, open shift and accounting period, verified no-issued-CPE and clear stock. The prototype never moves money or inventory. Review the [remaining decisions](../specs/20261206-pos-service-price-correction/research.md#money-and-tax-decisions) before any money work.

## DELTA and definition of done

1. Equal effective amount → item 78 preview shows unchanged money and exact booking/link/stock consequences. The staff-created replacement remains a separate explicit choice.
2. S/ 350 → S/ 450 → show the S/ 100 **price difference**, show any different **remaining balance**, and keep the drawer blocked. In the fully paid case, simulate a separate S/ 100 collection only after agreement and approval.
3. S/ 450 → S/ 350 → show the lower price. Show a possible overpayment only if verified payments already exceed S/ 350. In the fully paid case, simulate S/ 100 back to the original tender after agreement and approval. No account credit choice.
4. For a staff error, show catalog S/ 450 beside the retained original agreement of S/ 350 with no debt. For uncertainty, recover by the same payment reference rather than submitting twice.
5. Pass the synthetic comparison for unpaid, partial and paid examples and preserve all records on blocked, stale or unauthorized paths. Land only a draft and a portable review demo. Human approval of this design and the eventual separate write spec precede their implementations.

**Out of scope:** Hub code, historical repairs, collection, credits, refunds, fiscal actions, migrations, production verification, and altering the item 78 branch. This proposal and the companion draft were prepared together for review. The two-pass spec review is pending and neither artifact approves implementation.
