---
id: 2026-12-06-transcript-hybrid-pointer-space
title: Qualify deliberate mixed pointer and Space input in transcripts
status: approved
created: 2026-12-06
updated: 2026-12-06
repos: [minion_hub]
tags: [ui, test]
source: spec-160-qualification
---

# Transcript hybrid pointer and Space

AS-IS: a synthetic Chromium158 transcript fixture mouse-clicked its initial
Steps control, then touch-tapped disclosures and immediately pressed Space.
Some runs retained the same focused, connected button and uncancelled key
events but emitted no native click. Sources, Tool and Steps each exhibited the
observation. One trace records mouseout and loss of native `:active` between
keydown and keyup, alongside host resize-following scroll work. A causal root
has not been established. Plain and minimally animated native controls did not
reproduce it; no generic browser bug, production regression or hardware result
is claimed. Private failed receipts and event traces remain retained.

TO-BE: deliberately mixed mouse/touch/keyboard input has an explicit compatibility
contract and reproducible evidence, separate from a consistently coarse-pointer
test. Native click/focus/disclosure semantics and ordinary fine/coarse operation
remain intact.

DELTA: a future narrow investigation compares released and current host behavior,
captures native event/hit-test/layout ordering, and discriminates the mouse
prelude, disclosure transitions and resize following before proposing a fix.
Do not add custom Button keyboard handling or disable motion speculatively.

Spec160 corrects only its unintended coarse-test mouse prelude. It retains
immediate native Space/Enter and every geometry, state and focus assertion;
it adds no `:active` wait, timeout, retry, skip or baseline change. A real EGM
review rejected an inactive-CSS prerequisite as unproven and separately validated
consistent touch setup. Six diagnostic prefix samples with only that setup
change passed; those subsets are not full qualification or proof that the
deliberate hybrid sequence is fixed.

The exact-site handoff is in
`tests/fixtures/modern-web-deeper/verify.mjs` at the transcript pointer setup.
This draft authorizes no runtime correction or merge. Out of scope: replacing
native buttons, changing hotkey semantics, or reporting physical touch/Apple
Safari coverage from emulation.
