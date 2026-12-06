---
id: 2026-11-28-hub-org-apps-install-state-spec
title: Which apps an org has added — the record and the rule, with no visible change (Apps program P1)
stage: spec
status: approved
verdict: approved
type: feature
pass: 2
created: 2026-11-28
updated: 2026-12-06
repos: [minion_hub, minion-meta]
tags: [data, logic]
proposal: 2026-11-26-hub-apps-clinic-package
---

# Which apps an org has added (Apps program P1)

## 0. Product

Owner (2026-11-28): "All orgs inherently have all modules, just unlocked via what UI they decide to pull." P1 records which apps each org has added (Clinic, plus an unlisted Extras for today's other modules) and makes a module's pages depend on it. Every existing and new org gets both, so nothing visible changes.

Owner approval (2026-12-06): "Yes, approve and build". This approval covers implementation, not the production dry-run or merge.

Board stub for the Spec Kit feature **[`specs/156-org-apps-install-state/`](156-org-apps-install-state/spec.md)**.

**Out of scope:** the Apps page and add/remove (P2), chat-only new orgs (P3), page copies (E1–E4), plan rules, gating anything but navigation and pages.

**Verification:** SC-001–SC-005 in the Spec Kit spec — zero navigation/page differences per existing org and role, repeatable fill, a test org without Clinic loses only pages, unreadable record hides nothing, no slower page loads.
