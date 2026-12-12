# Specification quality checklist: Agent Builder schedules, fail-closed store then one owner

**Purpose**: Check that the specification is complete and good enough to plan from. It records what the documents contain, not what has been proven: no test has run yet.
**Created**: 2026-12-12 · **Revised**: 2026-12-12 (pass 3)
**Feature**: [spec.md](../spec.md)

## Content quality

- [x] The top section says what a person sees after slice 1 and slice 2, and lists every behaviour change (B-1 to B-8).
- [x] Implementation detail is limited to slice 1. Slice 2 is requirements only; the release floor is a separate gate (R-1).
- [x] No heading or success criterion claims no-loss delivery or one wire request. The guarantee is one scheduler dispatch per saved claim, with loss, unknown-outcome and transport-redispatch cases stated (S1-FR-07).

## Requirement completeness

- [x] The [item 130 selections](../spec.md#approved-on-item-130) approve the first-cutover policy (D-7), the scheduler dispatch contract (D-9) and starting slice 1 after spec merge. Slice 2 choices belong to its own approval.
- [x] S1-FR-01 to S1-FR-09 and R-1 each map to at least one test or release receipt (T-1 to T-14; R-1 rehearsal).
- [x] The register truth table distinguishes missing keys, including non-record containers, from present invalid field values such as `unit: null`.
- [x] The writer's outcomes, descriptor handling, mode, durability scope and platform behaviour are stated.
- [x] Readiness and the uncertain fence say when they are published, held and cleared.
- [x] Success criteria SC-1 to SC-6 are measurable (identity, type, mode and bytes; dispatch counts; error codes; fresh-read contents; exit status).
- [x] Scope is bounded: slice 1 touches only the extension and test support.
- [x] Assumptions are listed. Production file contents are unverified; the preflight and R-1 are rollout gates.

## Feature readiness

- [x] R-1 requires the release receipt to prove which routes enforce the digest allowlist or are disabled before the first hardened process touches state.
- [x] Hub promises are limited to the gateway's WS answer, and the existing divergence paths are named.
- [x] Execution identity and permission are preserved (S1-FR-08, T-10 E2E and GW).
- [x] Each test names its lane, its steps and its red, new or guard status. The exact-head commands list every test file.
- [ ] Red receipts on `775811576a4` recorded (implementation PR, task A006).
- [ ] Green runs, packed preflight, gates and full partitions on the implementation SHA recorded (task A011).
- [ ] R-1 release receipt recorded (separate release task).

## Notes

- The [pass 3 dispositions](../spec.md#review-dispositions-pass-3) map each re-review finding to its change; the pass 2 table is kept for history.
