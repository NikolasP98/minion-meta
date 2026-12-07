# Tasks — Custom pages

## Setup

- [x] T001 Verify remote Hub master, #824/#821 and landed #642/#735/#818, then pin the isolated Hub checkout and record anchors in research.md.
- [x] T002 Draft the security/data contract and compatibility plan in spec.md, contracts/page-runtime.md and plan.md.
- [ ] T003 Obtain independent review and owner pre-code authority for persistence and server action boundary.

## Foundation

- [ ] T004 Define tested document/component/action schema in src/lib/custom-pages/document.ts, with a registry-level validation seam in src/server/custom-pages/validate.ts.
- [ ] T005 Add expand-only RLS migration, matching Hub pg schema and seed-contract fixture for custom_pages. No schema execution in this dispatch. Implement and unit-test exact-org versioned writes in src/server/custom-pages/pages.service.ts.

## US1 — Empty page and agent draft

- [ ] T006 [US1] Add /home/pages and /home/pages/[id] list/create/detail, route-policy and nav matching, localization for en/es/pt, tests for create/reopen/403/404 and CAS conflict.
- [ ] T007 [US1] Integrate a mount-scoped staged assistant edit tool under src/lib/custom-pages/tools.ts and the page lease. Test accepted-run scoping, discard, conflict, confirm and navigation mid-turn using synthetic dispatch.

## US2 — Component ports and server action

- [ ] T008 [US2] Build native composition under src/lib/components/custom-pages, with read-only preview and component-addressed value/rows/press bindings. Mount-test keyboard naming and no execution on select.
- [ ] T009 [US2] Implement action endpoint under src/routes/api/custom-pages with role, page, revision and registry checks. Prove caller policy passes through to the existing provider, errors retain rows and stale results are ignored.

## US3 — Route retirement and legacy preservation

- [ ] T010 [US3] Add read-only archived page/library view and authorized source attachment, preserving original UUIDs/specs and variable wiring. Verify preservation with synthetic fixtures including two orgs and HTTP-only page keys.
- [ ] T011 [US3] Replace former sandbox browser route with localized redirect. Preserve API, external MCP gates and reserved slug behavior. Test nav, finder/gateway discovery, alias/landing behavior and no old mount.

## Qualification

- [ ] T012 Capture trusted keyboard inputs and document route and action evidence from synthetic browser fixtures. Do not start shared QA or use a live model.
- [ ] T013 Recheck current master, compile translations and run serial design/tokens/a11y/check/test/build gates. Rebuild affected catalog/baselines from actual master only. Review standards and spec separately.
- [ ] T014 Record exact refs and test results for Home and open owned draft PRs only. No release or merge.

T003 gates code, T004–T005 precede T006–T011, and both runtime and archive requirements must pass before T012–T014. Work is serial in this dispatch. No helper workers.
