---
id: 2026-12-09-hub-module-slots-spec
title: "Hub modules as plugins: slots, synergies and live changes"
stage: spec
status: draft
pass: 1
created: 2026-12-09
updated: 2026-12-09
repos: [minion_hub, minion-meta, minion]
tags: [infra, logic, ui, security, data, test]
type: feature
proposal: 2026-12-09-gateway-plugin-changes-without-restart
verdict: pending
---

# Hub modules as plugins: slots, synergies and live changes

## 0. Product

POS can contribute a Purchases tab to a CRM contact when both modules and both permissions are present. Removing POS withdraws the tab without reloading CRM. The [Spec Kit feature](163-hub-module-slots/spec.md) defines typed Svelte slots, module composition, live revision refresh and the shared install contract with [gateway spec 162](https://github.com/NikolasP98/minion-meta/pull/1227).

**AS-IS.** Hub compiles built-in routes into one app and uses per-org availability, direct integrations and four gateway iframe slots.

**TO-BE.** Existing module definitions own typed contributions and authorize their own data. Other screens do not import those modules' internals.

**DELTA.** Pilot one read-only CRM–POS contribution under a switch, then live updates, Stock → POS, and the shared install/renderer seam.

## Out of scope

No code, credentials, production data or deployment in this PR. No browser Cordis or third-party executable loader. Existing iframe surfaces remain compatible.

## Verification

The [test matrix](163-hub-module-slots/spec.md#delta-and-verification) covers Storybook and route/loader tests, gapped Broadcast hints, a scoped authorization matrix and chunk measurement. Implementation needs the Hub Bun design, token and accessibility gates plus independent review.
