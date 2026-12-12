# Specification quality checklist: Agent Builder schedules, fail-closed store then one owner

**Purpose**: Check that the specification is complete and good enough to plan from. It records what the documents contain, not what has been proven: no test has run yet.
**Created**: 2026-12-12 · **Revised**: 2026-12-12 (pass 2)
**Feature**: [spec.md](../spec.md)

## Content quality

- [x] The top section says what a person sees after slice 1 and slice 2, and lists every behaviour change (B-1 to B-8).
- [x] Implementation detail is limited to slice 1. Slice 2 is requirements and outcomes only.
- [x] No heading or success criterion claims no-loss delivery. The send guarantee is stated with its loss and unknown-outcome cases (S1-FR-07).

## Requirement completeness

- [x] No [NEEDS CLARIFICATION] markers remain. Open choices are D-1 to D-8, each with a recommended default, held until re-review.
- [x] S1-FR-01 to S1-FR-09 each map to at least one of T-1 to T-11.
- [x] Success criteria SC-1 to SC-6 are measurable (bytes and `lstat`, request counts, error codes, fresh-read contents).
- [x] Edge cases are listed: missing, unreadable, invalid, repeated, symlink, non-regular and foreign-owned files; refused and uncertain saves on a method and on a check; a method before start; a start that throws; a redirect; a held response; shutdown; both restart kinds; crash; automatic rollback; manual downgrade.
- [x] Scope is bounded: slice 1 touches only the extension and test support.
- [x] Assumptions are listed. Production file contents are unverified; the preflight is a rollout gate.

## Feature readiness

- [x] The rollback floor and the guarded downgrade are stated (S1-FR-09).
- [x] Hub promises are limited to the gateway's WS answer, and the existing divergence paths are named.
- [x] Execution identity and permission are preserved (S1-FR-08, T-10).
- [x] Tests that must fail on `DEV` first are named with their expected cause. Guards and new-function tests are labelled.
- [ ] Red receipts on `775811576a4` recorded (implementation PR, task A006).
- [ ] Green runs, gates and full shards on the implementation SHA recorded (task A010).

## Notes

- Pass 1's D-3 (leave the legacy store unchanged) was rejected by the independent review; pass 2 reverses it. The [dispositions table](../spec.md#review-dispositions-pass-2) maps each finding to its change.
