---
spec: 2026-12-01-hub-modern-web-five-spec
pass: 1
verdict: approved
reviewer: codex-author-two-pass
created: 2026-12-01
---

# Local author review

These are explicit author review passes, not independent pipeline review. The owner
has authorized the five corrections; final verification and independent Hub gate
review remain delivery requirements.

## Pass 1 — Standards

The patch uses Svelte 5 runes, existing native Button/Dialog/date semantics and
semantic tokens. WeekStrip contains shared Button widths rather than weakening
them. Dialog completion belongs to the current close epoch. Assistant focus remains
nonmodal and honors authority suspension and intentional outside focus. The palette
guard remains local. Broader findings have exact-site TODO/proposal tracking only.
No schema/auth/data/production operation, merge, deploy or shared token change is
introduced. Feature branches derive from refreshed registered bases.

## Pass 2 — Spec and evidence

All five observable before/after classes are represented by executable actual-component
tests, including real animation cancellation, reduced-motion timing, keyboard and
pointer input. The final candidate passes 87 scenarios across Chromium/Firefox/WebKit.
Exact Chrome 155 timing reproduces the retained modal at baseline and releases it
in fixed attempts. Native OS IME/device/Safari hardware proof is explicitly unclaimed.
The expanded mounted suite passes 62 tests.

PR readiness still requires final meta checks, a recorded/acknowledged item 31
receipt, policy-ordered meta/Hub PRs and the Hub no-mistakes review/CI. No skipped gate
or earlier prototype build is counted as final proof. The separate deeper report
records three reproduced families, caller/lifetime boundaries, compatibility and a
bounded interaction trace with no claimed optimization benefit.

## Approved validation prerequisite

The unchanged `user.service.test.ts` baseline times out at 5000ms while transforming
the service's lazy RBAC dependency. A reviewed test-only static import moves that
transformation into module setup: all six existing tests passed in 22ms after
33.62s import in the controlled comparison. The coordinator approved this exact
patch on 2026-12-01. Separate Hub commit `e85d45fb293b2ca19814caf7ce078121ca8444e4`
preserves every mock, assertion, timeout and production file. The final full suite
and remaining gates must pass on that resulting frozen head; the isolated comparison
is prerequisite evidence, not a substitute for the full suite.

The patch and both logs are retained in the audit implementation evidence as
`user-service-bootstrap-proposed.patch`, `user-service-baseline-isolated.log` and
`user-service-bootstrap-proof.log`.

## Frozen Hub qualification

Hub `e85d45fb293b2ca19814caf7ce078121ca8444e4` is clean and passes:

- Combined actual-component matrix: 87/87 across Chromium 149.0.7827.55,
  Firefox 151.0 and WebKit 26.5; no missing engines or page errors.
- Exact Chrome 155.0.8059.84 live-motion race: retained native modal at baseline
  in 5/5 new attempts; fixed native dismissal, opener focus and released lock in 5/5.
- Full unit suite: 1,218 files / 11,280 tests passed; existing 5 files / 326 tests
  skipped by the ordinary suite configuration. No new skips, retries or timeouts.
- Architecture: 3 tests; typecheck: 0 errors / 0 warnings; production build with
  client-boundary and mutation-canary checks; design/token lint and CI formatting.
- Accessibility: 202 story files / 1,227 stories passed and measured, zero
  regressions or unmeasured stories, plus 192 pattern tests and 18 focused spec cases.
  The default gate does not enable the separate backend page sweep. Existing
  accessibility debt remains under its ceiling; improvements are not all attributed
  to this patch (the calendar month changes the TimeOffCalendar count).

A controlled BookingCalendar diagnostic substitutes only the pinned baseline
WeekStrip through a task-local Vite loader. Both baseline and fixed variants pass
23/23 stories and log three ResizeObserver notifications; the full story runner
also reports overall success. This clears attribution to the WeekStrip correction,
not every underlying observer/caller. No product or gate configuration was changed.

Final meta checks, item 31 receipt acknowledgement, policy-ordered PRs and the Hub
no-mistakes review/CI remain delivery requirements. Screenshots and traces stay local;
neither public repository receives a public visual-report share.


## Final-head delivery review

This extends the two local author passes above; it does not replace the preserved
historical qualification. No-mistakes independently reviewed the Hub corrections
and found the additional focus/qualification cases described below.

Standards pass: current collapsed focus-return controls and regular launcher
geometry have separate lifetimes. Both launcher and active-call transcript controls
register for focus return; existing outside-focus, native caller redirection and
authority guards remain in place. Voice state in the fixture is inert and cannot
start a call. The launcher keeps its action name and describes status through a
sibling. Dialog completion remains epoch-owned. No broader product correction,
production access, token-contract change, merge or deployment was introduced.

Evidence pass: returned Hub head
`59024446691358a8bdc1ded84c7d6282a6963aa9` passes all 12 complete local gates after
validation-only custody recovery. The combined matrix qualifies 87/87 across
Chromium 149, Firefox 151 and WebKit 26.5; the strict qualifier rejects incomplete
matrices. Focused tests pass 76/76. The full suite passes 1,218 files / 11,280 tests,
with the existing 5 files / 326 tests skipped and no new skip, timeout or retry.
Type checking reports zero errors/warnings; architecture, production packaging,
client-boundary/canary, design/token lint, full story accessibility and formatting
pass. All 1,227 stories are measured, with zero regressions/unmeasured; the default
backend page sweep remains skipped and existing ledger debt is disclosed.

The new exact Chrome 155 replay retains the baseline modal in 4/5 attempts and
releases the fixed modal in 5/5 with scroll/focus restored. Ten native-browser
active-call focus cases also pass on inert state. The first supplemental raw-CDP
Enter omitted keypress text and did not activate a native button; the preserved
event diagnostic and corrected Browser Harness input distinguish harness failure
from product behavior. Native OS IME, Apple Safari hardware, physical touch and
screen-reader speech proof remain unclaimed. Final before/after images include the
transcript control and pass review layout/image checks at 390/1440px.

R1–R5 and both earlier immutable receipts are retained. The normal pipeline's
publication race and the owner-authorized validation-only/manual publication route
are recorded in [tool-limitations.md](157-hub-modern-web-five/tool-limitations.md).
Skipped publishing/CI stages are not passed checks. The fresh final-head receipt
must precede manual publication; actual remote CI/review remain delivery gates.
Item 32's separate deeper report/evidence were attached by the coordinator; broader
fixes remain recommendations with exact-site TODO/proposal tracking.


## PR delivery review

Standards: the final metadata update adds delivery links, receipt fingerprints,
completed task state and explicit review/merge boundaries. It changes no accepted
scenario, product API, token contract or runtime code. The owner-authorized meta
local-review/check fallback remains applicable; no base-sensitive meta gate runs
against `main`.

Evidence: the original 14 evidence files, updated 117 files and final 246 files
were hash-checked unchanged. PR creation timestamps follow their recorded
receipts. Hub PR 765 remains on `59024446`; its actual CI checks passed and its
Copilot review reports no open issues in a `COMMENTED` submission. Human approval
is not claimed. The final metadata commit receives the complete local CI sequence
before push and actual remote checks afterwards; the separate final delivery
receipt records its immutable head. Both full PR URLs, item 32 outcomes and all
native-input/platform/test-skip limits are in the delivery record.
