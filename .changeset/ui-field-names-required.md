---
'@minion-stack/ui': minor
---

`Input`, `Textarea` and `Select` now require an accessible name by type (new `FieldName` union): a visible `label`, `labelledBy` / `aria-labelledby` (id of a visible label elsewhere on screen) or `ariaLabel` / `aria-label`; a native spelling wins over its camelCase twin. Breaking for call sites that pass none of them: add the field's visible label, point `labelledBy` at an existing one, or pass a localized `ariaLabel`.
