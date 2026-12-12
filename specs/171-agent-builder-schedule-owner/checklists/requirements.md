# Specification quality checklist: Agent Builder schedules get one owner

**Purpose**: Check that the specification is complete and good enough to plan from
**Created**: 2026-12-12
**Feature**: [spec.md](../spec.md)

## Content quality

- [x] The top section says what a person sees: an unreadable file no longer erases schedules, failed saves fail in Hub, and one fire for each due time.
- [x] Implementation detail stays at contract level (owner, slot, save order). The task asked for line pins, callers and named test entry points.
- [x] All mandatory sections are complete.

## Requirement completeness

- [x] No [NEEDS CLARIFICATION] markers remain. Open choices are listed as D-1 to D-5, each with a recommended default.
- [x] FR-01 to FR-10 are each mapped to T-1 to T-10.
- [x] Success criteria SC-1 to SC-5 are measurable (file bytes, request counts, timer counts, error text).
- [x] Edge cases are covered: a missing file, an unreadable file, a bad entry, a repeated `flowId`, a save failure on a call and on a check, a service start failure, shutdown, in-process restart, crash and switch rollback.
- [x] Scope is bounded: the relay, reactions, data methods, event triggers and core cron do not change.
- [x] Dependencies and assumptions are listed. The production file shape is unverified and needs a read-only check before rollout.

## Feature readiness

- [x] The old path for callers outside the slice is stated (FR-10).
- [x] The ownership transition is argued at every handoff point.
- [x] Execution identity and permission checks are preserved (FR-09, T-9).
- [x] Tests that fail on `DEV` first are named (T-1 to T-3). Tests of new modules are labelled as such.

## Notes

- The spec deliberately departs from the spec 162 direction on hardening the legacy store (D-3). Reviewers should confirm or reject that.
