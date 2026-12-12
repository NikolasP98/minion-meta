# Specification quality checklist: Schedules (cron) apply settings changes in place

**Purpose**: Check that the specification is complete and good enough to plan from
**Created**: 2026-12-10 · **Revised**: 2026-12-11 (round 3, after review round 2)
**Feature**: [spec.md](../spec.md)

## Content quality

- [x] The top section says what a person sees: two faults removed, fault 2 no longer following an in-process restart, and two behaviour changes (`cron.store` at the next restart; a settings change no longer re-reads the schedule file).
- [x] Implementation detail stays at contract level: one new method, its guarantees, and the files it touches. The brief asks for line pins and named mechanisms.
- [x] All mandatory sections are complete.

## Requirement completeness

- [x] No [NEEDS CLARIFICATION] markers remain. Owner questions Q-1 to Q-3 are settled (11 December).
- [x] FR-01 to FR-07 are each mapped to T-0 to T-10.
- [x] Success criteria are measurable and stated as outcomes: SC-1 to SC-7 count runs, instances, timers, stranded markers and `stop()` calls.
- [x] Edge cases are covered:
  - an in-flight one-shot;
  - off during a run;
  - a tick waiting for the lock when schedules go off (rule R-1);
  - "off" during boot recovery's catch-up, and `stop()` during it;
  - `updateConfig` before boot's `start()`;
  - on after a disabled boot, including a job written to the file while off;
  - off and on during a run;
  - shutdown after boot `start()` failed;
  - a `cron.store` change combined with other keys;
  - `updateConfig` after `stop`.
- [x] Faults that exist today and are not fixed here are named with pins under "Not covered": fault 1 after a restart, crash replay, the 2-hour stuck-marker sweep, the unreadable file, the forced-run timeout and a tick armed before boot's `start()`.
- [x] Scope is bounded: slice 1 only, with direction and out-of-scope sections.

## Feature readiness

- [x] The slice is additive for callers: RPC, agent tool, boot, shutdown and file format keep today's path, pinned by named existing tests. Three swap-shaped tests change on purpose (two edits, one deletion) and are named in FR-02 (Q-3). Shutdown gains one always-registered stop.
- [x] Proof uses fixtures only: made-up orgs, a fake channel and fixture state directories. No production host, Protopi or hub database.
- [x] The tests that reproduce the faults (T-1, T-2, T-3, T-7, T-10 and the `stop()` case of T-4c) must fail on `DEV` `0b263bff9e34` before the fix, each for a stated reason. T-1 to T-3 use the proven `cron.add`-after-boot pattern with schedules switched on in the harness.

## Notes

- The 10 December draft, a Cordis generation slot behind a switch, was set aside by the owner's picks of 11 December. Its third fault (a stale RPC target) was fixed in minion-ai #411.
- Review round 1 (11 December) was not clean: 2 Blockers, 8 Majors and 11 Minors across two reports. Round 2 answered each one.
- Review round 2 (11 December) was not clean: 0 Blockers, 8 Majors and 17 Minors across two reports. This revision answers each one.
- Ready for review round 3, then for building slice 1.
