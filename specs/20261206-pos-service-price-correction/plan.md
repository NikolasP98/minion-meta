# Implementation plan: Appointment service price review

**Status:** design draft, no implementation or merge approval. Source: [spec](spec.md) and [research](research.md).

## Summary

Show booking, sale, stock and document facts before a human chooses a commercial correction. Keep one no-money path in item 78. Use a separately reviewed POS handoff for any real agreed-price change. The local prototype renders only synthetic records and has no application network client.

## Technical context

Hub uses the existing booking drawer, shared Picker, `/pos/sell` and `/pos/tickets/[id]`. Scheduling and POS do not share write permissions implicitly. Use the current organization and shared authorization paths for every read. Do not pass price or approval as authoritative state in a URL. Refuse ambiguous identity, multiple live lines, quote, allocation, supply source, document or reconciliation state. The read model and contract are [here](data-model.md) and [here](contracts/review-handoff.md).

## Constitution check

- Spec precedes product work. Proposal and draft were prepared together for this design request. The formal two-pass review is pending.
- Source-backed AS-IS and acceptance evidence are separate from hypothetical outcomes.
- The actual development and PR bases must come from the fleet registry. No Hub code ships from this branch.
- Later UI follows the Hub component manifest, semantic tokens, route contract and Paraglide es/en. Validate `bun run lint:design`, `bun run lint:tokens`, route/auth coverage, and `i18n:compile` in the Hub PR. Register every new route/nav entry and API with RBAC if separately approved.
- Data-tagged approval and merge stay with the owner. Finance and stock decisions are unresolved on purpose and block any executable money spec, not this decision brief.

## Project structure

`research.md` pins the evidence and decisions. `data-model.md` defines input/output facts, `contracts/review-handoff.md` the no-write handoff, and `quickstart.md` the local verification. The standalone demo is a local companion. This plan creates no endpoint, database record, or external provider contract.

## Delivery boundaries

1. Review the demo and the difference between an agreed-price change and a verified link-only repair. Keep price-changing commits blocked in item 78. Product and Finance review the decisions.
2. If authorized, implement a read-only, capability-gated handoff with explicit state and navigation. Prove that preview, refresh, back and repeat cause zero writes. Reuse Ticket POS for settled rows and Vender for verified uncharged rows.
3. After a separate commercial flow is approved, qualify a narrow cohort: one direct-pay PEN line, open shift and period, no issued/pending CPE, known payment attribution, unambiguous stock, clear actor and customer agreement. Specify append-only settlement + reconciliation and every provider's unknown-outcome behavior before implementing any operation. Ship issued-CPE, packages, post-close and unresolved stock only after separately approved rules and tests.

## Complexity tracking

No new persisted entity is needed for the current proposal. A future durable case, payment and fiscal operation IDs, and a recovery owner are justified only by a separately approved write scope. The proof matrix and fixture guardrails live in [quickstart](quickstart.md).
