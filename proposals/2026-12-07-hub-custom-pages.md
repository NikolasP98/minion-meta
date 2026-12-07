---
id: 2026-12-07-hub-custom-pages
title: Replace Sandbox with custom pages people create and agents wire
status: review
created: 2026-12-07
updated: 2026-12-07
repos: [minion_hub, minion-meta]
tags: [ui, logic, security, data]
effort: L
source: owner-item-96
spawned_spec: 2026-12-07-hub-custom-pages-spec
---

# Custom pages people create and agents wire

## AS-IS

Hub master at c714630e shows one admin-only Sandbox canvas. It edits elements immediately and has no create-blank-page flow or approval step. Its underlying HTTP and MCP surfaces already serve named pages. In the sidebar, copying a built-in page makes a navigation alias, not a new editable document. [Source map and baseline](../specs/164-hub-custom-pages/research.md).

## TO-BE

In Organization → Custom pages, create a named blank page, ask ordinary chat to add a Select and a Table, try the proposed page, then apply or discard the draft. Selecting a category filters the Table by component ID. An explicit Refresh button reads current catalog rows from the Hub and updates that Table. The page builder records what to do, while the backend still decides what the viewer may read.

## DELTA

1. Give blank pages a durable identity and version independent of their components. Route them through /home/pages using the existing Organization section and admin capability.
2. Use one page-scoped draft operation, one human Apply, and one checked write. Keep component addresses intact across title and layout edits.
3. Wire typed component state to other components and bind explicit user events to server-owned capabilities. Reuse the dataset compiler instead of granting arbitrary code or credentials.
4. In a later approved cutover, replace the old browser screen with a bookmark redirect while retaining the old HTTP and MCP contracts. The additive P1 leaves /sandbox working. Compare typed conversion with archive-only retention and an isolated compatibility renderer before approving cutover. [Retirement and rollout options](../specs/164-hub-custom-pages/retirement.md).

## Out of scope and open items ledger

- Drafts are tab-local, with no historical rollback, agent deletion, or concurrent draft merge. Consider durable drafts and audited rollback separately.
- The 93-entry catalog is documentation, not a page runtime allow-list. S1 exposes Select, Table and Button. Add accessible typed adapters with per-kind contracts as needed.
- P1 proves closed typed client logic and one bounded data action. The full goal includes richer component business logic and explicitly authorized server actions, including mutations where the relevant domain allows them. Add typed ports and allow-listed action families without granting credentials or ambient authority.
- Existing author permission is a compatibility floor for P1, not the final audience. Decide custom-page view/author grants independently. A viewer can never borrow the author’s module or record permissions.
- Stored raw code is not executed by the new renderer. Preserve existing execution in the old surface until the migration choice is approved. Removing a working widget is a behavior change even if its source survives.
- No module-template copies, permission widening, app install changes, business-flow editing, app removal or data deletion.

## Definition of done

P1 creates an empty page, proves a synthetic agent draft and confirmed apply with stable IDs, and exercises Select and Refresh by keyboard. Refused or stale requests must not read or write and legacy HTTP/MCP must remain compatible. Full replacement also requires a functional migration decision and a final redirect that no longer serves the old canvas. No production checks are part of this draft.
