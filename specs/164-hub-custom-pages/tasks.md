# Tasks — Custom pages

## Setup

- [x] T001 Verify remote Hub master, #824/#821 and landed #642/#735/#818, then pin the isolated Hub checkout and record anchors in research.md.
- [x] T002 Draft the security/data contract and compatibility plan in spec.md, contracts/page-runtime.md and plan.md.
- [x] T003 Obtain independent review and owner pre-code authority for additive P1 persistence and server action boundary. Home relayed scope on 2026-12-07.

## Foundation

- [x] T004 Define tested document/component/action schema in src/lib/custom-pages/document.ts, with registry-level validation in src/server/custom-pages/commands.ts.
- [x] T005 Prepare review-only expand SQL outside the migration runner. Implement and test exact-org versioned writes in src/server/custom-pages/pages.service.ts. Leave activation and seed parity for separately authorized DB qualification.

## US1 — Empty page and agent draft

- [x] T006 [US1] Add /home/pages and /home/pages/[id] list/create/detail, route-policy and nav matching, localization for Hub's en/es, tests for create/reopen/403/404 and CAS conflict.
- [x] T007 [US1] Integrate a mount-scoped staged assistant edit tool under src/lib/custom-pages/tools.ts and the page lease. Test accepted-run scoping and navigation, owner/scope changes, stop and superseded turns using synthetic dispatch. Qualify Apply and discard boundaries separately from staging.

## US2 — Component ports and server action

- [x] T008 [US2] Build native composition under src/lib/components/custom-pages, with read-only preview and component-addressed value/rows/press bindings. Mount-test keyboard naming and no execution on select.
- [x] T009 [US2] Implement action endpoint under src/routes/api/custom-pages with role, page, revision and registry checks. Prove caller policy passes through to the existing provider, errors retain rows and stale results are ignored.

## US3 — Separate route retirement and legacy preservation decision

- [x] T010 [US3] Compare archive, native conversion and capability-limited compatibility on synthetic typed, mixed and raw pages in retirement.md.
- [ ] T011 [US3] Defer broad cutover and legacy migration code until Home gets the owner’s decision. In P1 prove the old namespace is unchanged.

## Qualification

- [x] T012 Capture trusted keyboard inputs in the loopback Hub editor fixture with in-memory transport. Exercise the actual route/service/compiler separately with synthetic storage and permission fixtures. No shared QA or live model.
- [ ] T013 Recheck current master, compile translations and run serial design/tokens/a11y/check/test/build gates. Rebuild affected catalog/baselines from actual master only. Review standards and spec separately.
- [ ] T014 Record exact refs and test results for Home and open owned draft PRs only. No release or merge.

T003 gates code, T004–T005 precede T006–T009, and T012–T014 verify additive P1. T011 is a later release decision. Work is serial in this dispatch. No helper workers.
