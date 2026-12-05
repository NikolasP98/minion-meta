---
id: 2026-12-04-crm-wait-fixes-open-ends
title: "CRM wait fixes: what F1a, F1b and F5 leave open"
status: draft
created: 2026-12-04
updated: 2026-12-04
repos: [minion_hub]
tags: [crm, data]
effort: S
source: minion-backend-perf-prod-queries-2026-12-04
---

# CRM wait fixes: what F1a, F1b and F5 leave open

Open-items ledger for three hub pull requests built from the production-query report
(`minion-backend-perf-prod-queries-2026-12-04.md`, Kip memory; statistics window 2026-10-12
to 2026-12-04, about 53 days). The owner approved the fixes: "Build the fixes that need no
production access (1, 2, 3, 4, 5, 7) as pull requests? → Yes, all six".

| PR | Fix | Status |
|---|---|---|
| hub #781 | F1a: Hygiene tab reads message counts from `crm_contact_activity_stats` | open; nothing left open |
| hub #785 | F1b: channel-account statistics cached for the account manager | open; item 1 |
| hub #787 | F5: guardian candidates load when the picker is used, CRM edit only | open; items 2 to 4 |

Each item below has a `TODO(handoff)` comment at the code site.

## 1. Channel statistics: the first request after the cache empties is still slow

**AS-IS (after #785).** `getAccountScope` reads a per-org cached copy of `listLedgerAccounts`
(10 min TTL, 1 h stale-while-revalidate). A cache miss, and a legacy org's first account
write (`currentConfigs`, deliberately live), still run the whole-ledger aggregate. In
production it averaged 49.5 s per call. The coalescer in `@minion-stack/cache` shares a miss
only inside one server instance.

**TO-BE.** The aggregate is fast enough that no request waits on it, even on a miss.

**DELTA.** Read the production plan of the aggregate (report read 6, not yet run). Then decide
on an index that covers `account_id`, `sender_id`, `direction`, `is_bot`, `is_group`,
`occurred_at` and `created_at`, so the aggregate can run as an index-only scan. That decision
needs a migration and owner approval.

Code: `minion_hub/src/server/services/crm-contacts.service.ts`, above `listLedgerAccountsCached`.

## 2. Guardian candidates: no search or limit

**AS-IS (after #787).** The add-guardian picker fetches every adult contact in the caller's
scope when it is first used: about 2,366 rows per call in production, rendered as `<option>`
elements.

**TO-BE.** The picker searches as the user types and receives at most N rows.

**DELTA.** Add `q` (with `%` and `_` escaped) and `limit` to the
`GET /api/crm/contacts/[id]/guardians?candidates=1` branch, and replace the `Select` with the
house search combobox. Test: a query returns only matching names and never more than `limit`.

Code: `minion_hub/src/server/services/crm-guardians.service.ts`, above
`listAdultGuardianCandidates`.

## 3. Birth dates of linked guardians still reach masked callers

**AS-IS.** `listGuardians` returns `dob` for each linked guardian, in the contact page data
and in `GET …/guardians`, to every caller, masked or not. No screen displays it. The open
contact's own date of birth is shown unmasked to masked callers. Birth dates are not in
`CRM_PII_FIELD_KEYS`, so the codebase does not treat them as masked fields.

**TO-BE.** One owner decision on whether a birth date is masked personal data, applied
everywhere: the open contact, linked guardians, guardian candidates (#787 already masks
these), and the roster.

**DELTA.** Owner call first. If birth dates are masked: add them to the field-level masking
contract, mask `party.dob` in `getContact`, and drop or mask `dob` in `listGuardians`.
Test each surface with a masked principal.

Code: `minion_hub/src/server/services/crm-guardians.service.ts`, above `listGuardians`.

## 4. Touch devices: the picker can open before the list arrives

**AS-IS (after #787).** The list loads on the picker's first focus or pointer-enter. On a touch
device the native picker may open before the reply arrives. It then shows only "Loading…",
and the user has to open it again.

**TO-BE.** Covered by item 2: a search combobox renders results as they arrive.

## Out of scope

Production timing of the three PRs, which is the owner's acceptance step in the report.
