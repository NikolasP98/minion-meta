---
id: 2026-12-10-cron-settings-in-place-spec
title: Schedules (cron) apply settings changes in place
stage: spec
status: draft
pass: 3
created: 2026-12-10
updated: 2026-12-11
repos: [minion, minion-meta]
tags: [infra, logic, data, test]
type: infra
proposal: 2026-12-09-gateway-plugin-changes-without-restart
related: [2026-12-09-cordis-gateway-pilot-spec]
verdict: pending
---

# Schedules (cron) apply settings changes in place

## 0. Product

Keep one schedule (cron) scheduler for the gateway's whole life, and apply hot-reloaded `cron.*` settings changes to it in place with a synchronous on/off flag, the way heartbeat already works. This needs no Cordis and no switch, per the owner's picks of 11 December. The [Spec Kit feature](169-cron-settings-in-place/spec.md) holds the line-pinned AS-IS, the requirements, the [contract](169-cron-settings-in-place/contracts/cron-update-config.md), the [plan](169-cron-settings-in-place/plan.md) and the [slice 1 tasks](169-cron-settings-in-place/tasks.md).

**AS-IS.** At minion-ai `DEV` `0b263bff9e34`, a `cron.*` change stops the scheduler and starts a new one. A one-time reminder that is being sent during the change can go out twice. After "schedules off", the old scheduler can keep running jobs. minion-ai #411 already fixed a third fault: requests no longer reach the stopped scheduler.

**TO-BE.** One scheduler per gateway process. A hot-reloaded settings change never sends a reminder twice, "off" stops new scheduled runs straight away, and no job is ever left with a running marker and no result. One behaviour changes: a `cron.store` change (the schedule file path) takes effect at the next restart, with a warning.

**DELTA.** One minion-ai PR to `DEV` with no file format change. The tests that reproduce the faults come first and fail on `DEV`. The faults that exist today and stay out of scope are named in the feature spec: settings changes that restart the gateway, crash replay, the unreadable schedule file, and the forced-run timeout.

## Out of scope

No code, production data or rollout in this PR. No Cordis work, heartbeat change, `agents.list` reload fix or Agent Builder scheduler change.

## Verification

The [feature's DELTA table](169-cron-settings-in-place/spec.md#delta-and-verification) defines T-0 to T-9. The tests use fixture state directories, made-up orgs, a fake channel and fake timers, with no production host, no Protopi and no hub database. A human approves at merge, because the slice changes when running markers are written to the schedule file. This draft claims no runtime result.
