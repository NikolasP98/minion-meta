# Appointment-to-POS correction design contract

Design only. It defines the simulation and what a separately approved implementation must prove. It does not authorize route, storage, payment, fiscal or stock work.

| Step | Proposed UI | Required invariant |
| --- | --- | --- |
| Agenda guard | Explicit in-place or existing replacement Picker. Show quote difference and **Revisar en POS**. | Item 78 owns eligible no-money applies. Agenda never saves a price-changing substitution. Preview and navigation have no write, assume no agreement, and reveal no inaccessible ticket. |
| POS review | Verified ticket/line/customer, appointment, payment method and attributed amount, original agreement, corrected-service catalog quote, corrected agreement, stock, open shift/period and verified no-issued-CPE. | Start with one fully paid direct-pay item, one tender, one existing appointment and known stock. Deny closed/unverified evidence and direct to the named reviewer. No guessed value from catalog, package or another line. |
| Agreement | Customer accepts service, actual amount and remedy. POS manager separately approves. For a staff error show original agreed amount and no new debt. | Store auditable approval/consent references scoped to this version. Reconfirm any changed quote, allocation, appointment, inventory evidence or eligibility. Staff-error review does not bypass item 78. |
| Proposed confirmation | Higher → separately collect the positive amount. Lower → refund verified excess against the original tender. Staff error → no financial operation. | Original payment/ticket history immutable. No account credit option in first cohort. No second appointment or automatic fiscal action. |
| Pending outcome | Show correction and payment references and a read/consult/reconcile action only. | Unknown tender outcome is not a failure that permits resend. No stock finalization until settlement is verified. Verified payment but failed local finalization resumes only that finalization. |
| Receipt | Show correction ID, original ticket/line/tender, linked new operation, resolved balance, exact before/after service and stock, approver, agreement and fiscal unchanged. | Same operation key and normalized payload return one outcome. Different payload or stale versions refuse. Concurrent duplicates do not repeat collection, refund or stock. Separate reference per payment operation; audit who reconciles and when. |

A completed, known wrong issue is reversed once and the correct supply issued once under the retained appointment ID. An open reservation is replaced with the right reservation; issue stays at appointment completion. Counted or uncertain stock remains with Stock review. If the customer receives a refund, that fact alone says nothing about stock.

Use the existing `/pos/tickets/[id]` context for a known sale and `/pos/sell` for uncharged review. Opening POS does not preload a changed charge. Existing routes are not evidence that a new action is implemented. Keep authorization explicit across Agenda, POS and stock. The demo uses UI states only, not old or new Hub APIs.
