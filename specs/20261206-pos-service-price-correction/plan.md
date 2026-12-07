# Implementation plan draft: Appointment service price correction in POS

**Status:** design only. No implementation, deployment or merge approval. See the [spec](spec.md) and [source comparison](research.md).

## Summary

Keep item 78 as the no-money repair. Stop a real amount-changing write in Agenda and hand off without mutation. Show a complete proposed POS flow with review, manager/customer agreement, separate settlement, recoverable pending state and receipt. The local simulation never calls Hub or a payment or fiscal system.

## Technical context and delivery boundaries

1. **Read-only handoff.** Reuse the booking drawer, shared Picker, `/pos/tickets/[id]` and `/pos/sell` with org- and capability-scoped reads. Resolve the exact line, booking and tender allocation. No write on preview/access/refresh. Review individual exceptions rather than accepting price or approval from a link.
2. **Approved future write pilot only.** Limit to one fully paid, direct-pay PEN service with one verified tender and allocation, one retained appointment, open shift/period, unambiguous stock and verified no-issued-CPE with Finance sign-off. Require customer agreement and scoped POS manager approval. Permit separate linked collection or verified original-tender refund only after a dedicated write review. No automatic credit or invoice action. Preserve original payment and records.
3. **Audit and recovery.** Use one durable correction identity, versioned approved facts and a separate provider operation reference. After a verified settlement, reconcile only its linked booking/stock leg exactly once. If result is unknown, query the same reference and withhold a final receipt. If settlement is verified but local finalization fails, resume only the local leg. Do not define an external provider action or treat retrying as permission here.
4. **Exceptions.** Staff-error decision honors the old price, does not collect or refund and must satisfy existing item 78 requirements before any repair. Keep issued/pending/unknown CPE, closed shift/period, split/deferred/partial payment, discount, package and ambiguous stock outside the pilot. Named reviewers decide paths in separate scope.

## Constitution check

- Source-backed AS-IS and simulated future UX have distinct evidence. The two-pass review remains pending.
- Actual branches must follow the fleet registry. This PR changes docs only. Any production implementation requires explicit authorization and owner merge.
- Later UI follows Hub primitives, semantic tokens, route contract and Paraglide es/en, with `bun run lint:design`, `bun run lint:tokens`, route/auth checks and `i18n:compile`. No new route/action may bypass RBAC.
- Finance/Stock policy and integration criteria gate future write work, not the design demonstration. [Decision list](research.md#money-and-tax-decisions).

## Project structure and verification

[Read model](data-model.md), [flow contract](contracts/review-handoff.md), [quickstart](quickstart.md). Avoid a single cross-system transaction assumption. A future persisted case and recovery records require a distinct approved storage/provider spec. No new schema, live endpoint or provider contract is defined here.
