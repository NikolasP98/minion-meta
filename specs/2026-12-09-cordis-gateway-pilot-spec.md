---
id: 2026-12-09-cordis-gateway-pilot-spec
title: Reload Agent Builder data methods with Cordis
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

# Reload Agent Builder data methods with Cordis

## 0. Product

Replace the three Agent Builder data-method handlers on a `fileWriteDir` change without dropping Hub or channel sockets. Leave the relay, scheduler and flow executor alone. Keep `register(api)` and pin upstream Cordis behind the adapter. The owner chose Agent Builder (`flows`), followed by a per-number WhatsApp worker after its prerequisite merges. The [Spec Kit feature](162-cordis-gateway-pilot/spec.md) records the owner’s decisions, between-turn handoff and recovery targets. The [shared direction](162-cordis-gateway-pilot/plugin-direction.md) holds segmentation, the plugin map and bridges for later work.

**AS-IS.** Org toggles already work live. Global plugin lifecycle changes normally restart the gateway. Its crash journal reader is wired but the fatal paths do not call its writer.

**TO-BE.** The data-method service can replace its handlers and release only its own handles. Live relay settings take effect without a replacement. Durable records survive process replacement and keep uncertainty visible.

**DELTA.** Start with one adapter and pilot. Prove loader-safe registration and failure withdrawal, bring forward the per-number worker after its prerequisites, then qualify full-process recovery. The shared direction owns scoped schedules and future extension boundaries. The feature maps each step to acceptance evidence.

## Out of scope

No runtime change in this spec PR. No arbitrary production HMR, new private server execution engine, cross-host failover or turn resumption.

## Verification

The [feature’s verification matrix](162-cordis-gateway-pilot/spec.md#delta-and-verification) defines scoped synthetic tests, crash/reconnect budgets and the human security/data gates. No implementation or runtime validation is claimed by this draft.
