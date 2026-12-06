---
status: implementing
verdict: approved
created: 2026-12-04
updated: 2026-12-04
repos: [minion_hub]
tags: [ui]
---

# Hotfix spec: one entry per unit in the stock unit picker

**Hub branch**: `fix/unit-picker-dedupe`, PR base `master`.

**Status**: approved by the owner. Owner (2026-12-04, verbatim): "look into the available UNITS, some are duped", then "yes, remove the duplicate units" to the question "Remove the duplicate units (unidad, units) from the unit list for every org, via a small hub change?".

**Compressed cycle (AGENTS.md §"Spec-driven workflow": "A hotfix may compress the cycle but still produces a `spec.md` naming what it bypassed and why")**: this file is the whole Spec Kit record. Bypassed: `/speckit-clarify`, `/speckit-plan`, `/speckit-tasks`, `/speckit-analyze` and a board stub. Why: the change is one constant and one pure function in two option lists, with no stored-data, schema, permission or API change; the owner settled the only choice.

## 0. Product

Staff picking a unit for a stock item see each unit once. Today "Unidad", "unidad" and "units" all appear for the same unit.

## AS-IS (hub master `251b88da5`, read 2026-12-04)

| Fact | Anchor / evidence |
|---|---|
| The hub has no unit table. The option list is the code constant `UOM_PRESETS = ['Unidad', 'caja', 'ml', 'gr', 'units', 'unidad', 'sesión']` plus every unit the org's items use. | `src/lib/components/stock/stock-ui.ts:75`; `distinctUoms` in `src/server/services/stock.logic.ts:593` |
| Both lists merge presets and org units with `new Set` on the trimmed string, so case variants stay separate. | `src/lib/components/stock/UomPicker.svelte:36-38`; `src/routes/(app)/stock/items/PageBody.svelte:132-136` |
| In production FACES is the only org with stock items; no FACES item, recipe line or entry line uses "unidad" or "units". FACES uses "Jeringa" (7 items). | Read-only production query by the coordinator, 2026-12-04 |

## TO-BE

1. Presets are `['Unidad', 'Jeringa', 'ml', 'gr', 'caja', 'sesión']`. "Jeringa" is safe to add: the presets are only option labels (no translation key, enum or server check reads them).
2. One function, `uomChoices(orgUoms)`, builds both lists: the org's own units (trimmed, exact-deduped), then each preset the org does not already store under any capitalisation. The org's spelling wins.
3. Invariant: a unit value stored on any of the org's items is always an option, so every row can still show its value. Two spellings the org itself stores both stay listed.
4. No stored data changes, no migration, no new dependency.

## DELTA

| Transition | Proof |
|---|---|
| Presets lose "units" and "unidad", gain "Jeringa" | `stock-ui.test.ts` "offers no units…" (exact list) |
| An org storing "unidad" sees one entry, its own | `stock-ui.test.ts` "lists one unidad entry…" (fails on the old merge, which also lists "Unidad") |
| Org units keep their spelling and come first | `stock-ui.test.ts` "trims org units…" |
| Picker shows one "Unidad" | Storybook `Components/Forms/UomPicker`, opened with real clicks |

**Out of scope:** rewriting stored units; an org that stores two spellings of one unit (they stay listed, see TO-BE 3); a "same as an existing unit" typing hint.

**Verification:** the hub PR's unit test and CI (full `svelte-check` runs in CI only; it runs out of memory on the authoring laptop), plus the Storybook check above.
