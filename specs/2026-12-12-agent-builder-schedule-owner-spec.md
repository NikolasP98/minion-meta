---
id: 2026-12-12-agent-builder-schedule-owner-spec
title: Agent Builder schedules get one owner and stop losing schedules
stage: spec
status: draft
pass: 1
created: 2026-12-12
updated: 2026-12-12
repos: [minion, minion-meta]
tags: [infra, logic, data, test]
type: infra
proposal: 2026-12-09-gateway-plugin-changes-without-restart
related: [2026-12-09-cordis-gateway-pilot-spec, 2026-12-10-cron-settings-in-place-spec]
verdict: pending
---

# Agent Builder schedules get one owner and stop losing schedules

## 0. Product

This is the next Cordis step for Agent Builder. Its schedules get one process owner with the generation slot that already owns the data methods, behind a new startup switch. The [Spec Kit feature](171-agent-builder-schedule-owner/spec.md) holds the line-pinned AS-IS, the requirements, the ownership proof, the owner decisions, the [plan](171-agent-builder-schedule-owner/plan.md) and the [slice 1 tasks](171-agent-builder-schedule-owner/tasks.md). Message checking (the relay) is slice 2.

**AS-IS.** At minion-ai `DEV` `775811576a4`, an unreadable `schedules.json` is read as "no schedules". The next activation overwrites it, and every other scheduled flow on that gateway stops firing while Hub still shows it active. A failed save is reported to Hub as success. The timer, map and store path are process globals owned by no one.

**TO-BE.** An unreadable file is kept and reported, and activation fails visibly. Saves are atomic and change memory only when they succeed. A due time is saved before its flow fires, so each due time fires at most once across restarts and failed saves. Shutdown and in-process restart close exactly one owner. Method names, payloads, permissions and the run request do not change.

**DELTA.** One minion-ai PR to `DEV`, behind `MINION_FLOWS_SCHEDULE_PILOT` (default off). Three e2e tests fail on `DEV` first. The legacy path stays as it is for rollback.

## Out of scope

No code, production access, rollout or merge in this PR. No change to the relay, reactions, data methods, event triggers, core cron or Hub.

## Verification

The [feature's DELTA table](171-agent-builder-schedule-owner/spec.md#delta-and-verification) defines T-1 to T-10. Fixtures are temporary state directories, made-up flow ids and a fake runner on loopback. A human approves this spec before code and merges the PR, because the slice changes how the schedule file is written. This draft claims no runtime result.
