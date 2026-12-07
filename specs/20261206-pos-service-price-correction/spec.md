# Feature Specification: Review appointment service price differences in POS

**Status:** Draft for product, Finance and stock review. Item 95. The two-pass review and owner authorization to build are pending. Item 78 / spec 149 is approved for same-price build only and still requires its design demo shown first.

## 0. Product

A service error can affect the calendar, the sale and the stock record. Fix the appointment without making a second appointment or a second charge. If the corrected service changes the agreed value, show the amount at stake in POS, before any money or tax step.

## AS-IS

[Read the current path and evidence](research.md#as-is-current-hub-path). **Vender** can charge an existing matching appointment. Removing and re-adding a different service does not rewire the appointment or its stock. Neither the current drawer menu nor the product-only Ticket POS swap performs a service-price correction. This is source evidence, not a production replay.

## User scenarios & testing

### P1 — Preserve an existing visit when the price is unchanged

Given synthetic appointment CTA-DEMO-104 and sale POS-DEMO-028 L1, both priced S/ 350, choose a different service at the same price. Item 78 should keep the same appointment ID and sale line, change its service, reconcile the reservation or movement and show a receipt. Received money and original fiscal evidence remain untouched. If staff already made an eligible replacement, select it through **Servicios → … → Usar una cita existente**. Keep that ID, retire the original as collapsed history and prevent a second issue.

### P1 — Show the difference when the corrected service costs more

Given S/ 350 → S/ 450, show **+S/ 100 difference**. With no payment, show a proposed S/ 450 amount due if accepted, not a separate S/ 100 charge. With S/ 200 verified, show prospective S/ 250 remaining. With S/ 350 verified, show prospective S/ 100 remaining. In all three, Agenda cannot confirm the correction. Open the authorized POS review context without charging or editing anything.

### P1 — Show the decision when the corrected service costs less

Given S/ 450 → S/ 350, show **−S/ 100 difference**. With no payment, there is no refund and the proposed amount due is S/ 350. With S/ 200 verified, S/ 150 remains. With S/ 400 verified, display S/ 50 potential excess. With S/ 450 verified, display S/ 100 potential excess. No wallet credit or refund is implied by the estimate.

### Edge cases

- An existing sale already correctly charges the target service and only the appointment or link is wrong. Verify explicit identities, amount and relationship. Do not reprice against today's catalogue. A same-name or different-name match is not evidence.
- Missing/ambiguous quote, currency, allocation, active link, tender outcome, recipe, stock issue or document state → manual review, no writes. Other sale lines must not be treated as payment for this service.
- Staff-created replacement, in-progress or completed appointment, posted or counted stock, issued or pending fiscal document, closed shift, locked accounting period, package, discount or split tender retain separate status and next action. An issued document that requires correction stays on the Finance exception path. An unknown/delayed external attempt is not “not issued.”

## TO-BE requirements

- **FR-01.** Compare original agreed line value and proposed corrected value in the same currency and money precision. Separately show verified paid-to-date, estimated remaining and possible excess. No expected charge or refund when outside clean, attributable fixtures.
- **FR-02.** Real price changes return the spec 149 money refusal in Agenda. A clear **Revisar en POS** handoff opens the exact authorized Ticket POS, or uncharged appointment context in **Vender**. If there are no appropriate permissions, links or verified facts, show who owns the next review without disclosing restricted records.
- **FR-03.** No price-changing action changes appointment, flags, sale, tender, fiscal record, recipe or stock. Preview and navigation alone never settle anything. The proposed operational choices are [pending](research.md#money-and-tax-decisions).
- **FR-04.** Retain prior IDs, journal and fiscal snapshots as historical evidence. A future approved write must independently authorize and idempotently reconcile each leg. No cross-tenant or cross-customer inference, duplicate issue or silent retry of externally unknown outcomes.
- **FR-05.** Product owner validates both item boundaries, and Finance/stock approve the corresponding exceptions and reconciliation before a write spec is executable.

## Key entities

See the [read model and evidence boundaries](data-model.md). The current draft proposes no new stored state.

## DELTA

| Transition | Verified by |
| --- | --- |
| D1. Equal approved amount → item 78 | Synthetic before/after proves the same IDs and unchanged money, or explicit adoption and collapsed history. |
| D2. Higher or lower approved amount → blocked Agenda preview | Six paid-state/direction cases, plus partial overpayment, stale, unknown and RBAC cases. |
| D3. Authorized POS handoff → correct existing context | Route/read-only capture and tenant/capability tests. No submit, booking edit, refund, emission, or stock action. |
| D4. Issued/pending CPE, count, lock or ambiguous stock → named exception | Synthetic decision table and denial fixtures. Verify no writes, including on repeat. |

## Success criteria

- All seven unequal-price arithmetic vectors show amount difference separately from settlement exposure, and all stay blocked.
- Launch the two same-price paths at phone and desktop widths. The in-place example keeps the booking and payment links, and adoption leaves exactly one active appointment.
- Every known exception has a user-visible owner and next step. The draft assigns no refund, charge, fiscal or stock write to the handoff.
- Product and technical reviewers can trace each AS-IS behavior to the pinned Hub source outside production.

## Assumptions and scope

The examples use one synthetic direct-pay PEN service, no discounts or multi-line attribution, and exact minor units. That assumption is not a production inference rule. **Out of scope:** money, settlement data model, charge/refund/credit, tax, migrations, real customer data, production checks, new deployment, and any alteration to spec 149's branch. See [verification](quickstart.md).
