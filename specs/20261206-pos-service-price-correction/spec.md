# Feature specification: Appointment service price correction in POS

**Status:** Draft for owner, Finance and Stock review, item 95. The demo shows a hypothetical money flow. It does not approve or implement it. Item 78 / spec 149 remains approved only for its existing no-money build and still has the gate to show its design demo before starting Hub work.

## 0. Product

Fix the booked service without destroying the visit or overwriting the payment. If the amount agreed with the customer changes, keep the Agenda write blocked. In the separate proposed POS flow, verify the links, document the customer's agreement and manager approval, then show a separate settlement and correction receipt.

## AS-IS

[Current source-backed path](research.md#as-is-current-hub-path). **Vender** can charge an existing matching appointment. Removing a booked cart line does not cancel that appointment, and adding another service does not rewire its links. Agenda and the product-only Ticket POS swap do not correct a booked service's price and stock together.

## User scenarios and tests

1. **Same price, item 78.** Keep appointment CTA-DEMO-104, original sale POS-DEMO-028 L1 and payment. Independently reconcile the reservation or movement. If staff already created CTA-DEMO-207 and it is eligible, explicitly adopt it and keep CTA-DEMO-104 collapsed as history. No new money flows.
2. **Upgrade, item 95 proposal.** Original agreed S/ 350, one verified S/ 350 card payment, correct service catalog S/ 450 and separately accepted agreed amount S/ 450. Agenda refuses the write. In Ticket POS, verify appointment/sale/stock, record agreement and manager approval, confirm a separate linked S/ 100 settlement. Preserve the original S/ 350 payment and show the correction and payment references in the simulated receipt.
3. **Lower price, item 95 proposal.** Original agreed S/ 450, one verified S/ 450 card payment, catalog and separately accepted agreed amount S/ 350. Stage S/ 100 back to the verified original tender. The receipt keeps the S/ 450 payment and shows the separate linked refund. Account credit is an unapproved alternative only. It has no selectable action.
4. **Staff error.** Correct service catalogs at S/ 450, original agreement/payment S/ 350. Keep the S/ 350 agreement and record no debt or settlement. The simulated decision does not mutate the booking, sale or stock. Refer the actual correction to the existing no-money guard, without expanding item 78 acceptance.
5. **Review only.** Show unpaid S/ 450 due (not S/ 100) and partial examples with attributed paid amounts. Keep unpaid and partial cases out of the initial settled-sale payment cohort. Show issued/pending/unknown CPE, discounted or package service, split/unallocated tender, closed shift/period, stale snapshots, stock uncertainty, audit permissions and locked records as distinct referrals. When allocation is unknown, do not project an amount from total ticket receipts.

## TO-BE requirements

- **FR-01.** Show original agreed amount, catalog amount of the target, and separately agreed proposed amount. The user must see verified paid allocation, settlement difference and balance as different facts. Compare minor units in the same currency. Refuse unknown allocation, identity or price.
- **FR-02.** Agenda never writes for a price-changing substitution. **Revisar en POS** navigates without charging or editing. Use the exact authorized Ticket POS for an existing identified sale, or Vender as review context before the first sale. No route authority comes from URL parameters.
- **FR-03.** In the proposed POS pilot: one fully paid, ordinary direct-pay PEN service with one verified tender/line allocation, a single existing appointment, unambiguous stock, an open shift/period and verified not-issued CPE. The responsible POS manager must approve, and the customer must accept the corrected service, agreed price and method. Catalog data never constitutes acceptance.
- **FR-04.** Record a linked incremental collection or an original-tender refund, never alter the original ticket, payment, cash close, journal or CPE. A no-money path must never create debt. An unsupported refund method, divided tender, discount, package or fiscal unknown cannot be silently substituted.
- **FR-05.** Hold the booking/stock finalization if the tender outcome is uncertain. Look up the same payment reference. Once settlement is verified, reconcile appointment link, sale reference, reservation or movement and receipt exactly once. For a known one-unit completed issue: one reversal of the wrong item and one issue of the correct item under the same appointment. For open reservation: release wrong reservation and reserve the correct item, without early issue. If reconciliation fails after settlement, show that it is pending and never touch tender again on that retry.
- **FR-06.** A durable future correction identity binds actor, customer agreement, authority, reason, before/after service, appointment, line, original tender, approved amount, currency, shift/period snapshot, stock IDs, status and payment reference. Same operation/payload replays the prior result. Changed payload, stale facts and competing operations fail closed. A correction pending financial or stock confirmation is not a final receipt.

## DELTA and success criteria

| Transition | Proof to require |
| --- | --- |
| Equal agreed value → item 78 | Same IDs and unchanged money, or explicit adoption + one retired history row. |
| Higher or lower proposed amount → blocked Agenda | Seven unpaid/partial/paid arithmetic cases plus permission and stale checks. Never show a write receipt from Agenda. |
| Eligible settled case → review, agreement, confirmation, receipt | Both S/ 100 directions through POS. The original tender stays immutable, approvals are independent, receipt shares the correction reference, and each stock action is shown once. |
| Staff error → no new debt | S/ 450 catalog beside S/ 350 still agreed and already paid. No money operation and no item 78 bypass. |
| Unknown outcome → consultation, not resubmit | Same correction and payment IDs in pending and reconciled views. Stock waits for verified settlement. |
| Outside cohort → named queue | Verify no draft settlement, including issued/unknown CPE, split tender, discount, package, unallocated payment, closed shift/period and unsupported or ambiguous stock. |

## Scope and verification

[Verification guide](quickstart.md), [design contract](contracts/review-handoff.md) and [pending policy decisions](research.md#money-and-tax-decisions). No real collection, refunds, credits, stock changes, CPE actions, migrations, provider/Hub behavior or production interfaces are authorized by this draft.
