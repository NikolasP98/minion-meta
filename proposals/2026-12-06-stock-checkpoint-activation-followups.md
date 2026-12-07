---
id: 2026-12-06-stock-checkpoint-activation-followups
title: Verify checkpoint activation and complete the counted-stock correction paths
status: draft
created: 2026-12-06
updated: 2026-12-06
repos: [minion_hub]
effort: M
source: 135-stock-checkpoints
tags: [data]
---

# Verify checkpoint activation and complete the counted-stock correction paths

## AS-IS

Spec 135 slice 1 ships an empty organization allow-list and a separately invoked historical backfill. The checkpoint records, once registered, are immutable. The paired correction paths protect covered quantities. A receipt that changes both cost and quantity for one covered bin across different lines asks for separate operations. Older stock movements that never recorded a physical time fall back to their original posting time. The source audit does not establish which historical corrections, receipts, reversals, or later physical counts are in FACES production today.

## TO-BE

Before activating an organization, reconcile its planned count and later manual adjustments with the ledger. List historical sources for which posting time is not a reliable proxy, decide what to do with each class, and test the same replay before changes go live. Document an owner-approved pause or rollback procedure that cannot reopen already-absorbed stock deductions. Qualify rate and quantity correction for counted receipts with the remaining spec 135 workflows, including the use of the existing spec 140 record-lock policy and an explicit audit of split or combined corrections.

## DELTA

- Owner runs a read-only count preview in the intended organization and compares every item and stock UOM with the original count. Apply and activation are separate actions. Repeating the command must plan no writes.
- Exercise a price-only correction on a counted receipt, a receipt combining different lines in one covered bin, and a pre-count POS void that has a post-count physical return. Compare quantity and value ledgers, bins, correction receipts, and staff copy.
- Re-audit repair and import scripts that may write the ledger directly. Route real stock operations through the gated writer or explicitly authorize a dedicated replay procedure.
- Implement S3's general backdated-posting refusal and separately qualify any wider correction eligibility. S1 keeps the established posting, history and shortage admission rules.

## Out of scope

No a priori approval to access production, apply the historical count, change the allow-list, change SUNAT behavior, or build a new payment rule.
