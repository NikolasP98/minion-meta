# Spec 163 state

| Entity | Source and invariant |
| --- | --- |
| Slot and contribution | Typed IDs `crm.contact.grid` and POS `offers` in label-free facts. Keep `crm-contact-detail-v2` and card ID `offers`. Client renderer map does not enter server availability imports. |
| Scope snapshot | Resolved org and profile; fresh member grants and CRM owner filter from the same effective snapshot. Unchecked empty app list after successful read; Clinic required when app rows exist. Personal org, disabled module, failed check or inaccessible contact cannot produce occupancy. |
| Offers payload | Existing POS catalog aggregates `bought`, `suggestions`, `topSellers`, including allowed catalog prices, scoped by verified contact or party and org. No schema/data shape expansion. |
| Mount | Startup/configured `HUB_MODULE_SLOTS_PILOT` defaults off. Both renderer paths see the same gate. SSR serializes occupancy, never offers. |
| Live hint | Private org event `modules.changed`, payload `{version:1}`. Not authorization. Hide first, then permit only after a post-hint recheck for the same scope. Ignore old contact/org and older in-flight results. |
