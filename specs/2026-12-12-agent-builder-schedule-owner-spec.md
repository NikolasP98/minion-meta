---
id: 2026-12-12-agent-builder-schedule-owner-spec
title: Agent Builder schedules get a fail-closed store, then one owner
stage: spec
status: approved
pass: 3
created: 2026-12-12
updated: 2026-12-12
repos: [minion, minion-meta]
tags: [infra, logic, data, test]
type: infra
proposal: 2026-12-09-gateway-plugin-changes-without-restart
related: [2026-12-09-cordis-gateway-pilot-spec, 2026-12-10-cron-settings-in-place-spec]
verdict: approved
---

# Agent Builder schedules get a fail-closed store, then one owner

## 0. Product

This is the next Cordis step for Agent Builder, revised after two independent reviews. The [Spec Kit feature](171-agent-builder-schedule-owner/spec.md) holds the line-pinned AS-IS, the requirements, the behaviour changes, the review dispositions and the owner decisions, with the [slice 1 plan](171-agent-builder-schedule-owner/plan.md) and [tasks](171-agent-builder-schedule-owner/tasks.md).

**AS-IS.** At minion-ai `DEV` `775811576a4`, an unreadable `schedules.json` is read as "no schedules" and overwritten by the next save, so other scheduled flows stop firing while Hub still shows them active. A failed save is reported as success. `register` saves values boot cannot use. A check sends even when it cannot save its claim, and a send follows redirects.

**TO-BE, slice 1 (no switch).** Registration and boot share one validator. A refused file is preserved and every schedule method fails visibly. Saves write a complete exclusive temp file, apply the mode, flush, rename and sync the containing directory. Uncertainty after rename fences the service for that boot. Readiness follows a successful read and interval arm. The scheduler invokes fetch at most once per saved claim and declines redirects. The HTTP transport can redispatch. Preflight runs from source in the candidate image.

**R-1 (separate release gate).** Before the first hardened process touches state, each enabled start route must enforce a schedule-compatible digest allowlist. A failed cutover pauses for forward repair when no verified safe fallback exists.

**TO-BE, slice 2 (switch, requirements only).** One owner in the Cordis generation slot. The switch changes ownership only.

**DELTA.** Slice 1 is one minion-ai PR to `DEV` that touches only the Agent Builder extension and test support. The [baseline gate](171-agent-builder-schedule-owner/spec.md#exact-head-gates-slice-1-implementation-pr) requires eight failing test IDs on the pinned `DEV`. T-8 contributes three separate failing subcases and has two separate guards. Slice 2 gets its own plan after slice 1 runs. Message checking is slice 3.

On item 130 the owner approved safe rollback as policy (D-7), one scheduler dispatch (D-9), and implementation after this spec merges. Release qualification and recovery below the floor require separate authorization. [Owner decisions](171-agent-builder-schedule-owner/spec.md#approved-on-item-130)

## Out of scope

No code, production access, rollout or merge in this PR. No change to the relay, reactions, data methods, event triggers, core cron, Hub or the runner. No runner receipt, retry, lease or replay. No controller, slot or Swarm change (that is R-1's separate release task).

## Verification

The [feature's DELTA](171-agent-builder-schedule-owner/spec.md#delta-and-verification) defines T-1 to T-14, the test-only fixture and the exact-head gates. Fixtures are temporary state directories, made-up flow ids and a loopback receiver. The implementation and release receipts remain pending. The owner merges the data-tagged implementation PR.
