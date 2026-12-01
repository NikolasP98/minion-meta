# Implementation plan

## Technical context and constitution check

Svelte 5, existing semantic tokens/shared Button, native dialog, TanStack hotkeys;
no new runtime dependency or schema. All changes remain UI/test scoped. Owner approval
covers these corrections; merge and deploy remain human gates. No extensions.yml hooks
are configured. Feature work stays on isolated branches from refreshed registered bases.

## Slice 1 — Five corrections, one combined validation boundary

1. Preserve original audit evidence and baseline SHA; copy its credential-free fixture
   into `minion_hub/tests/fixtures/modern-web-five/`, adding WeekStrip and Sheet cases.
2. Build baseline and run executable browser assertions that report each finding failure.
3. Correct WeekStrip track containment/scrolling, Dialog cancellation completion,
   FloatingAssistant remount focus (regular and active-call opening controls),
   palette IME guard and birth-date touch minimum.
4. Rebuild the combined fixture; run full acceptance matrix across installed engines.
5. Run focused mounted/unit regressions, `bun run check`, `bun run test`,
   `bun run build`, design/token lint, a11y and CI-equivalent changed-file formatting.
6. Commit task-owned changes and inspect no-mistakes config/doctor/current state.
   Follow the owner-authorized v1.57.0 route in [tool-limitations.md](tool-limitations.md):
   run intent/rebase/review/test/document/lint with `push,pr,ci` suppressed. Preserve
   other active runs. After terminal state and offered official custody recovery,
   freeze the returned head and run every required local gate and the combined
   browser proof there. Record/report the fresh item 31 receipt before publishing.
7. Open required meta and Hub PRs in policy order, only after validation. The meta
   fallback targets `dev`; the authorized manual Hub PR targets `master`. Own real
   remote checks and reviews to readiness. Skipped pipeline CI is not a passed
   check. Record immutable heads and limitations; never approve/merge/deploy.

## Safety facts and caller map

WeekStrip: BookingCalendar → both calendar page hosts; root fix must contain shared
Button widths rather than weaken them. Palette: local action boundary avoids changing
other Enter consumers. Dialog: Modal/Sheet/ConfirmDialog/bare share one native lifecycle;
completion must belong to the current closing epoch. Assistant: manual popover root
reparents through authority ownership; focus must honor that ownership and outside focus.
Regular launcher geometry and the current collapsed focus-return control have
separate lifetimes; the active-call transcript button participates in focus return.
QuickAdd: CustomerPicker and POS form callers retain native input semantics.

## Research phase (item 32, after validated fixes)

Bound the follow-up to other Enter consumers, asynchronous overlay close/focus paths,
responsive target constraints, and measured interaction/render costs. Record source and
caller map, exact scenario, compatibility tradeoff, expected/measured benefit and proposed
scope. No unrelated implementation. Use traces for performance conclusions.

## Review

Pass 1 (standards): semantic tokens, native semantics, runes, data-free fixtures, full
unit before push, no early PR, no merge/deploy. Pass 2 (spec): every five-finding scenario
above has an observable assertion; cross-engine and OS limitations are explicit.
These are local author reviews, not a claim of independent review. The committed
candidate still requires the no-mistakes independent review before readiness.
