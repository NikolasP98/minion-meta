---
id: 2026-12-06-pos-service-price-correction-spec
title: Review appointment service price differences in POS
stage: spec
status: draft
verdict: pending
pass: 1
created: 2026-12-06
updated: 2026-12-07
repos: [minion_hub]
proposal: 2026-12-06-pos-service-price-correction
tags: [billing, data, ui]
---

# Review appointment service price differences in POS

## 0. Product

Item 95 defines the handoff when a service correction changes the customer's agreed price. It does not authorize money or tax writes. See the [Spec Kit draft](./20261206-pos-service-price-correction/spec.md), [plan](./20261206-pos-service-price-correction/plan.md), and [AS-IS evidence](./20261206-pos-service-price-correction/research.md). This extends item 78 / [spec 149](https://github.com/NikolasP98/minion-meta/pull/1097) without changing its approved same-price scope or its design-demo gate.

## AS-IS

Hub charge-existing keeps a matching booking link, but cart removal and re-addition do not substitute the booking service. Agenda and Ticket POS have no coordinated workflow for changing an appointment's agreed price.

## TO-BE

Preview appointment, settlement, fiscal and stock effects separately. Keep the Agenda write blocked for a real price change. Preserve source records and route to the correct POS context. The separate proposed workflow shows linked review, agreement, confirmation, recovery and receipt. Any actual implementation requires separate approval.

## DELTA

Equal price stays in item 78. Price increases and decreases show distinct paid-state outcomes and a fully simulated linked settlement. Staff error preserves the original agreement and creates no debt. Map those transitions to the [contract and proof](./20261206-pos-service-price-correction/contracts/review-handoff.md).

## Out of scope

Implementation, migrations, payment collection/refunds, account credits, tax and issued-document corrections, deployment and production verification.

## Verification

Follow the [synthetic quickstart](./20261206-pos-service-price-correction/quickstart.md). Use the source evidence to check every AS-IS claim and require the two-pass spec review and owner gates before development or merge.
