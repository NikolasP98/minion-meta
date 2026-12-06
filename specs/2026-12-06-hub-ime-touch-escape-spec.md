---
id: 2026-12-06-hub-ime-touch-escape-spec
title: Fix Hub composition, touch disclosures and focused Escape
stage: dev
status: implementing
pass: 2
created: 2026-12-06
updated: 2026-12-06
repos: [minion_hub]
tags: [ui, test]
type: fix
proposal: 2026-12-01-hub-modern-web-deeper
verdict: approved
---

# Hub IME, touch and focused Escape

## 0. Product

People can confirm composed text without sending it, operate narrow-screen
transcript disclosures and dismiss their focused ordinary dialog while keeping
the background assistant available. Ordinary keyboard/pointer behavior remains
available on every affected surface.

Spec Kit: [160-hub-ime-touch-escape/spec.md](160-hub-ime-touch-escape/spec.md).
This is the owner-authorized build continuation of three researched families
after the original five-fix release. D-04 remains quiet profiling only.

AS-IS at baseline `e5cef83c`: Enter boundaries, private disclosure minima and assistant Escape
retain the researched seams; fresh three-engine component baseline and sequential EGM reviews confirm them.

TO-BE: confirmation does not submit, coarse disclosures honor the shared floor,
and focused ordinary dialogs own Escape without losing existing assistant rules.

DELTA: the feature maps every transition to red/green browser and caller proof.
No schema, auth, route, token value, dependency or user string is proposed.
New deeper PR merges remain an owner gate.


## Out of scope

No schema, auth, route, token value, dependency, user string or global hotkey
engine rewrite. D-04 is bounded profiling; no virtualizer optimization is assumed.
The independently reproduced ordinary Dialog opener redirect has a separate
draft proposal and comment-only handoff, with no runtime change in this slice.
New deeper PR merges remain an owner gate.

## Verification

The feature contract pins38 scenarios across Chromium, Firefox and WebKit
(114 pairs), plus the original87-pair release regression matrix on the same final
head. Actual helper callers pair zero synthetic confirmation effects/requests
with positive ordinary input. Native modal dismissal and focus routing use real
browser input; synthetic IME, emulated touch/Mac platform and hardware limits are
reported separately. Full local/type/build/governance checks, independent
Standards/Spec review, final-head custody proof and real CI precede PR readiness.
