---
id: 2026-12-06-hub-ime-touch-escape-spec
title: Fix Hub composition, touch disclosures and focused Escape
stage: test
status: review
pass: 2
created: 2026-12-06
updated: 2026-12-06
repos: [minion_hub]
tags: [ui, test]
type: fix
proposal: 2026-12-01-hub-modern-web-deeper
verdict: approved
pr: 1179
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


## Delivery review

The implementation is [Hub PR 806](https://github.com/NikolasP98/minion_hub/pull/806),
with this metadata in [meta PR 1179](https://github.com/NikolasP98/minion-meta/pull/1179).
Both remain unmerged; new merges require owner review. Hub final head
`f1cfbd3700448c5e46ea6c8441767f2bcdf68552` passed all local gates and
[CI 47622504869](https://github.com/NikolasP98/minion_hub/actions/runs/47622504869),
including downloaded complete 87- and 114-pair three-engine receipts. The tested
merge checkout includes the feature head and matches its product/fixture hashes.
Detailed production, profile and before/after evidence remains private.

The QA page axe comparison has zero regressions and retains 22 existing unmeasured
rows. The broader six-rule conformance comparison remains blocked by its missing
ledger, already recorded in the [accessibility program handoff](../proposals/2026-11-20-hub-accessibility-program.md).
Individual raw rule/runtime outcomes have no broader baseline proving them new or
pre-existing. No baseline is changed and no broad page-conformance pass is claimed.
The repository's automated review actions also skip their internal review when
default-branch workflow validation fails; successful job status is not counted as
an actual review. Independent bounded EGM and implementation Standards/Spec review
provide the recorded source-review evidence instead.
