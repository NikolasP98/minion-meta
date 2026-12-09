---
id: 2026-12-09-cordis-gateway-pilot-spec
title: A small gateway core with Cordis plugins
stage: spec
status: draft
pass: 2
created: 2026-12-09
updated: 2026-12-09
repos: [minion, minion_hub, minion-meta]
tags: [infra, logic, security, data, test]
type: infra
proposal: 2026-12-09-gateway-plugin-changes-without-restart
verdict: pending
---

# A small gateway core with Cordis plugins

## 0. Product

Reload the bundled Agent Builder extension gateway-wide without dropping the Hub WebSocket, channel sockets or unrelated work. Keep `register(api)` and pin upstream Cordis behind the adapter. The owner chose Agent Builder (`flows`), followed by a per-number WhatsApp worker after its prerequisite merges. The [Spec Kit feature](162-cordis-gateway-pilot/spec.md) records the owner’s decisions, exclusive-writer handoff and recovery targets. The [shared direction](162-cordis-gateway-pilot/plugin-direction.md) holds segmentation, the plugin map and bridges for later work.

**AS-IS.** Org toggles already work live. Global plugin lifecycle changes normally restart the gateway. Its crash journal reader is wired but the fatal paths do not call its writer.

**TO-BE.** A qualified plugin can activate, drain, stop and fail alone. Durable records survive process replacement and keep uncertainty visible.

**DELTA.** Start with one adapter and pilot. Prove containment, bring forward the per-number worker after its prerequisites, then qualify full-process recovery and scoped schedules separately. The feature maps each step to acceptance evidence.

## Out of scope

No runtime change in this spec PR. No arbitrary production HMR, new private server execution engine, cross-host failover or turn resumption.

## Verification

The [feature’s verification matrix](162-cordis-gateway-pilot/spec.md#delta-and-verification) defines scoped synthetic tests, crash/reconnect budgets and the human security/data gates. No implementation or runtime validation is claimed by this draft.
