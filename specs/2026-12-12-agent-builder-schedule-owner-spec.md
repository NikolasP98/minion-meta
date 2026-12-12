---
id: 2026-12-12-agent-builder-schedule-owner-spec
title: Agent Builder schedules get a fail-closed store, then one owner
stage: spec
status: draft
pass: 2
created: 2026-12-12
updated: 2026-12-12
repos: [minion, minion-meta]
tags: [infra, logic, data, test]
type: infra
proposal: 2026-12-09-gateway-plugin-changes-without-restart
related: [2026-12-09-cordis-gateway-pilot-spec, 2026-12-10-cron-settings-in-place-spec]
verdict: pending
---

# Agent Builder schedules get a fail-closed store, then one owner

## 0. Product

This is the next Cordis step for Agent Builder, revised after the independent review of pass 1. The [Spec Kit feature](171-agent-builder-schedule-owner/spec.md) holds the line-pinned AS-IS, the requirements, the behaviour changes, the review dispositions and the owner decisions, with the [slice 1 plan](171-agent-builder-schedule-owner/plan.md) and [tasks](171-agent-builder-schedule-owner/tasks.md).

**AS-IS.** At minion-ai `DEV` `775811576a4`, an unreadable `schedules.json` is read as "no schedules" and overwritten by the next save, so other scheduled flows stop firing while Hub still shows them active. A failed save is reported as success. `register` saves values boot cannot use. A check sends even when it cannot save its claim, and a send follows redirects.

**TO-BE, slice 1 (no switch).** One validator for `register` and boot. A refused file is kept and every schedule method fails visibly. Saves are exclusive-temp, `fsync`, rename and directory `fsync`, and change memory only after the rename. A due time is saved before its send, and one send is one request. The slice 1 image becomes the rollback floor, and a legacy-file preflight gates rollout.

**TO-BE, slice 2 (switch, requirements only).** One owner in the Cordis generation slot, with every slot outcome handled and a shutdown fence outside the services queue. The switch changes ownership only.

**DELTA.** Slice 1 is one minion-ai PR to `DEV` that touches only the Agent Builder extension and test support. Seven e2e tests must be recorded failing on `DEV` first. Slice 2 gets its own plan after slice 1 runs. Message checking is slice 3.

## Out of scope

No code, production access, rollout or merge in this PR. No change to the relay, reactions, data methods, event triggers, core cron, Hub or the runner. No runner receipt, retry, lease or replay.

## Verification

The [feature's DELTA](171-agent-builder-schedule-owner/spec.md#delta-and-verification) defines T-1 to T-11, the test-only fixture and the exact-head gates. Fixtures are temporary state directories, made-up flow ids and a loopback receiver. A human approves this spec before code and merges the implementation PR, because slice 1 changes how the schedule file is written. This draft claims no runtime result.
