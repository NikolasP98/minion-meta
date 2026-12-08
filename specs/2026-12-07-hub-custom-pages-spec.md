---
id: 2026-12-07-hub-custom-pages-spec
title: Custom pages — blank canvas, reviewable agent edits, and typed component actions
stage: spec
status: review
verdict: pending
type: feature
pass: 1
created: 2026-12-07
updated: 2026-12-07
repos: [minion_hub, minion-meta]
tags: [ui, logic, security, data]
proposal: 2026-12-07-hub-custom-pages
relationship: extends
related: [2026-11-25-hub-synced-pages-spec, 2026-11-28-hub-org-apps-install-state-spec]
---

# Custom pages

## 0. Product

Item 96 replaces the visible Sandbox canvas with pages a user creates blank and asks their agent to fill and wire. It builds on the dataset-backed blocks and filter behavior in synced pages (150). It leaves shipped Apps P1 (156) untouched.

See [spec](164-hub-custom-pages/spec.md), [contract](164-hub-custom-pages/contracts/page-runtime.md), [plan](164-hub-custom-pages/plan.md) and [retirement options](164-hub-custom-pages/retirement.md). Home reviewed and authorized the additive P1 draft. The legacy browser cutover and production schema activation are separate decisions.

## Out of scope

Template main-page copies, changes to roles or entitlements, app removal, data deletion, business writes, arbitrary user code, and production migration execution.

### Slice 1 — One end-to-end custom page

**Topics:** `ui`, `logic`, `data`, `security`

## Verification

[The acceptance criteria](164-hub-custom-pages/spec.md#verification) cover blank creation, ordinary assistant draft/apply, stable component IDs, keyboard interaction, a committed server action, tenant/RBAC refusals and synthetic legacy preservation and redirect.
