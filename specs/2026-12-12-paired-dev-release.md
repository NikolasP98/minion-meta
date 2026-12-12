---
id: 2026-12-12-paired-dev-release
title: Faster releases and paired Protopi DEV
stage: spec
status: draft
pass: 1
created: 2026-12-12
updated: 2026-12-12
repos: [minion-meta, minion, minion_hub]
proposal: 2026-12-12-paired-dev-release
verdict: pending
tags: [security, data, test]
---

# Faster releases and paired Protopi DEV

Item 136. See the [Spec Kit specification](170-paired-dev-release/spec.md),
[plan](170-paired-dev-release/plan.md), [tasks](170-paired-dev-release/tasks.md),
and [phase timing evidence](170-paired-dev-release/baseline.md).
S0 is a synthetic workspace prototype. Independent review and owner approval gate live work.

## 0. Product

An agent explicitly submits exact Hub and Gateway revisions from a worktree. DEV stages and
tests them together against synthetic data by default, then preserves the last verified
pair for rollback.

## Out of scope

PRD deploys, migrations or customer data access, tenant scope changes, and provider traffic
from the synthetic test stack.

## Verification

Run `python specs/170-paired-dev-release/prototype/test_pair.py` and follow the
[full validation contract](170-paired-dev-release/contracts/validation.md).
