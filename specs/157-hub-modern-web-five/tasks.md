# Tasks

## Setup and baseline

- [x] T001 Recover audit report/findings/provenance and refresh repository bases.
- [x] T002 Read minion-context, UI/a11y decisions and repository/skill instructions.
- [x] T003 Prepare local spec, plan and two review passes under specs/157-hub-modern-web-five/.
- [x] T004 Build combined tests/fixtures/modern-web-five/ and retain five baseline failures.

## Corrections

- [x] T005 [US1] Correct and prove WeekStrip.svelte independent targets and reachable navigation.
- [x] T006 [US2] Correct and prove foundations/Dialog.svelte animation completion/cancellation.
- [x] T007 [US3] Correct and prove FloatingAssistant.svelte remount focus ownership.
- [x] T008 [US4] Correct and prove CommandPalette.svelte composition-safe Enter.
- [x] T009 [US5] Correct and prove CustomerQuickAdd.svelte native date touch minimum.

## Validation and delivery

- [x] T010 Run combined browser acceptance matrix and required Hub checks; retain local proof.
- [x] T010a Coordinator records/acknowledges the original and updated item 31 receipts before authorized publication runs.
- [ ] T010b Freeze the returned validation-only head and repeat every required local gate and combined browser proof; record/report a fresh receipt before manual Hub PR.
- [x] T011 Commit task-owned changes and run owner-authorized no-mistakes review/test/document/lint, with publishing stages suppressed and no auto-merge.
- [ ] T012 Open policy-ordered meta/Hub PRs after validation; own checks/reviews to readiness.
- [x] T013 Update .local/audits/2026-12-01-modern-web/ visual report with real before/after screenshots; verify 390/1440px rendering.
- [x] T013a Update the final-head visual review and retain the call-pill focus before/after proof.
- [x] T014 Conduct bounded deeper investigation and retain separate report/evidence.
- [x] T014a Coordinator attaches separate evidence to item 32.

Dependency: T004 precedes fixes; T005–T009 precede T010; T010 precedes every PR-capable
pipeline stage; T010 also precedes T014. No subagents; all implementation by this worker.

T010 records the earlier qualified heads, not the later R5 code. T010b is the
updated owner-authorized publication boundary after the v1.57.0 full-suite gap;
see [tool-limitations.md](tool-limitations.md). The final receipt is reported
without another acknowledgement, and real remote CI/review remain required.
