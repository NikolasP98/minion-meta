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
pointer input. The combined fixture passed 87 scenarios across Chromium/Firefox/WebKit
at the first qualified code head; the final candidate is re-qualified after consumer
test updates and research comments. Exact Chrome 155 timing reproduced the retained
modal at baseline and released it in fixed attempts. Native OS IME/device/Safari
hardware proof is explicitly unclaimed. The expanded mounted suite passes 62 tests.

PR readiness still requires final full local checks, a recorded/acknowledged item 31
receipt, policy-ordered meta/Hub PRs and the Hub no-mistakes review/CI. No skipped gate
or earlier prototype build is counted as final proof. The separate deeper report
records three reproduced families, caller/lifetime boundaries, compatibility and a
bounded interaction trace with no claimed optimization benefit.

## Approved validation prerequisite

The unchanged `user.service.test.ts` baseline times out at 5000ms while transforming
the service's lazy RBAC dependency. A reviewed test-only static import moves that
transformation into module setup: all six existing assertions passed in 22ms after
33.62s import in the controlled comparison. The coordinator approved this exact
patch on 2026-12-01. Separate Hub commit `e85d45fb293b2ca19814caf7ce078121ca8444e4`
preserves every mock, assertion, timeout and production file. The final full suite
and remaining gates must pass on that resulting frozen head; the isolated comparison
is prerequisite evidence, not a substitute for the full suite.

The patch and both logs are retained in the audit implementation evidence as
`user-service-bootstrap-proposed.patch`, `user-service-baseline-isolated.log` and
`user-service-bootstrap-proof.log`.
