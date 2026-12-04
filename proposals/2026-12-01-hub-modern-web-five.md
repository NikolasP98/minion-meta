---
id: 2026-12-01-hub-modern-web-five
title: Correct five reproduced Hub touch, keyboard and dismissal defects
status: in-spec
created: 2026-12-01
updated: 2026-12-01
repos: [minion_hub, minion-meta]
spawned_spec: 2026-12-01-hub-modern-web-five-spec
tags: [ui, test]
---

# Correct five reproduced Hub interaction defects

Owner: "fix all five and validate them before opening a PR. Keep looking for deeper opportunities".

## AS-IS

The 2026-12-01 audit at Hub `d1c7b06565433258d06c2819a0af4392b606317e`
reproduced overlapping WeekStrip day targets, composition Enter executing a command,
assistant launcher focus loss, an invisible retained modal after a live motion change,
and a 28px coarse-pointer birth-date input. Refreshed origin/master has the same SHA.
The preserved report, findings and provenance are in
`.local/audits/2026-12-01-modern-web/`; evidence is synthetic actual-component rendering.

## TO-BE

Each day target selects its date; native dismissal always releases its modal state;
assistant opening and closing preserve useful keyboard focus; composition confirmation
does not execute commands; the native birth-date control meets the 44px touch floor.
All five pass executable regression and combined browser validation before any PR opens.

## DELTA

The implementation and acceptance matrix are in
[`specs/157-hub-modern-web-five/spec.md`](../specs/157-hub-modern-web-five/spec.md).
Each correction has a before/fixed observable regression. Shared components are
qualified together. New broader findings are research only and tracked separately.

## Out of scope

No merge, deployment, production database access, production writes, assistant
conversations, workshop opening, new product features or general native-API rewrite.

## Definition of done

All five regressions pass; required local Hub checks pass; no-mistakes reviews the
committed candidate without auto-merge; policy-ordered narrow PRs are ready for owner
review; the visual report and separate deeper investigation contain concrete evidence.
