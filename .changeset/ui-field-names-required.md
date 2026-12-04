---
'@minion-stack/ui': minor
---

`Input`, `Textarea` and `Select` now require an accessible name by type (new `FieldName` union): a visible `label`, `labelledBy` (id of a visible label elsewhere on screen) or `ariaLabel`. Breaking for call sites that pass none of them: add the field's visible label, point `labelledBy` at an existing one, or pass a localized `ariaLabel`. A native `aria-label` passed through rest props still reaches the control.
