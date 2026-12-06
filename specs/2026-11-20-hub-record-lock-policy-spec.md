---
id: 2026-11-20-hub-record-lock-policy-spec
title: Record lock policy — after X days, month close, SUNAT, or webhook
stage: deploy
status: shipped
pass: 1
created: 2026-11-20
updated: 2026-12-05
repos: [minion_hub]
verdict: approved
type: feature
tags: [data, security]
---

# Record lock policy — after X days, month close, SUNAT, or webhook

## 0. Product

Each organization sets when past records stop being editable: after X days, at month close (today), after SUNAT acceptance, or when an external system calls a lock webhook. Locked records name the rule and who can unlock; owners can unlock one record with a reason; everything is audit-logged. Purchases first (spec 135 corrections).

The canonical [Spec Kit specification](140-record-lock-policy/spec.md) contains AS-IS evidence, TO-BE invariants, DELTA and acceptance scenarios.

## Verification

- Slices 1–4 shipped 2026-11-25 (hub #723, #731, #732, #733). Slices 5 and 6 are not built; each needs owner confirmation.

## Out of scope

Locking sales and manual stock entries (later slices, each with owner confirmation), stock checkpoints (spec 135), SUNAT emission itself.

## Human gates

Tagged `data`: the owner approves this spec before code and merges each PR.
