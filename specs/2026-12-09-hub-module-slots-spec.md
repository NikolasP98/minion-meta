---
id: 2026-12-09-hub-module-slots-spec
title: "Put the POS offers card in a Hub module slot"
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

# Put the POS offers card in a Hub module slot

## 0. Product

POS supplies the existing purchases and offers card in the CRM contact grid when both modules and both permissions are present. Disabling POS withdraws that card without reloading CRM. The [Spec Kit feature](163-hub-module-slots/spec.md) defines one typed slot, a POS-owned read on demand and contact-local live reconciliation. Shared install and bridge design are in the [plugin direction](162-cordis-gateway-pilot/plugin-direction.md) from [gateway PR #1227](https://github.com/NikolasP98/minion-meta/pull/1227).

**AS-IS.** Hub compiles built-in routes into one app and uses per-org availability, direct integrations and four gateway iframe slots.

**TO-BE.** Existing module definitions own typed contributions and authorize their own data. Other screens do not import those modules' internals.

**DELTA.** Pilot one read-only CRM–POS contribution under a switch, then live updates, without changing the POS–Stock write transaction. Choose a second slot only after the first is live.

## Out of scope

No code, credentials, production data or deployment in this PR. No browser Cordis or third-party executable loader. Existing iframe surfaces remain compatible.

## Verification

The [test matrix](163-hub-module-slots/spec.md#delta-and-verification) covers Storybook and route/loader tests, missed Broadcast hints and a scoped authorization matrix. Implementation needs the Hub Bun design, token and accessibility gates plus independent review.
