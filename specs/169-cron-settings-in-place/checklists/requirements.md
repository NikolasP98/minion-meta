# Specification quality checklist: Schedules (cron) apply settings changes in place

**Purpose**: Check that the specification is complete and good enough to plan from
**Created**: 2026-12-10 · **Revised**: 2026-12-11 (in-place design)
**Feature**: [spec.md](../spec.md)

## Content quality

- [x] The top section says what a person sees: two faults removed and one behaviour change (`cron.store` at the next restart).
- [x] Implementation detail stays at contract level: one new method, its guarantees, and the files it touches. The brief asks for line pins and named mechanisms.
- [x] All mandatory sections are complete.

## Requirement completeness

- [x] No [NEEDS CLARIFICATION] markers remain. Owner questions are listed as Q-1 to Q-3, each with a pick.
- [x] FR-01 to FR-07 are each mapped to T-0 to T-9.
- [x] Success criteria are measurable and stated as outcomes: SC-1 to SC-6 count sends, runs, instances and timers.
- [x] Edge cases are covered:
  - an in-flight one-shot;
  - off during a run;
  - a claimed job not yet started;
  - on after a disabled boot;
  - off and on during a run;
  - a `cron.store` change combined with other keys;
  - `updateConfig` after `stop`.
- [x] Faults that exist today and are not fixed here are named with pins under "Not covered".
- [x] Scope is bounded: slice 1 only, with direction and out-of-scope sections.

## Feature readiness

- [x] The slice is additive for callers: RPC, agent tool, boot, shutdown and file format keep today's path, pinned by named existing tests. Two swap-shaped assertions change on purpose and are named (Q-3).
- [x] Proof uses fixtures only: made-up orgs, a fake channel and fixture state directories. No production host, Protopi or hub database.
- [x] The tests that reproduce the faults (T-1, T-2, T-7 and T-8) must fail on `DEV` `0b263bff9e34` before the fix.

## Notes

- The 10 December draft, a Cordis generation slot behind a switch, was set aside by the owner's picks of 11 December. Its third fault (a stale RPC target) was fixed in minion-ai #411.
- Ready for independent design review, then for building slice 1.
