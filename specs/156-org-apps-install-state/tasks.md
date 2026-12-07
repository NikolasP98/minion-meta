---
description: "Tasks — spec 156: which apps an org has added (Apps program P1)"
---

# Tasks: Which apps an org has added (P1)

**Input**: `specs/156-org-apps-install-state/` (spec.md pass 2, plan.md, research.md, data-model.md, contracts/apps.md, quickstart.md)
**Repo**: minion_hub, worktree `~/.cache/claude-tmp/hub-156` on `feat/156-org-apps` from `origin/master`; one PR to `master`.
**Gate before T001**: the owner approved this spec on 2026-12-06 (data-tagged). For this delivery, do not run the production dry-run (T016). It was not approved. State that limitation in the PR and leave the merge to the owner.
**Tests**: required (SC-001…SC-006); each task ships its tests and leaves `bun run check` green. Paths relative to the hub root.

## Phase 1: Setup

- [ ] T001 `git -C ~/.cache/claude-tmp/hub-queue fetch origin && git -C ~/.cache/claude-tmp/hub-queue worktree add ~/.cache/claude-tmp/hub-156 -b feat/156-org-apps origin/master`; `bun install --frozen-lockfile`; `bunx svelte-kit sync && bun run i18n:compile`; `.env.local` with empty `PUBLIC_POSTHOG_KEY=` / `PUBLIC_POSTHOG_HOST=`; `bun run check` = 0 errors
- [ ] T002 Baseline: `bunx vitest run src/lib/modules src/lib/access src/server/services/modules.service.test.ts` pass count

## Phase 2: Foundational

- [ ] T003 Prove the insert path under forced RLS FIRST, in the CI-style throwaway Postgres (recipe: memory `hub-local-qa-stack-recipe` trap 2): create a scratch copy of the planned table + trigger and insert an org as the role the hub creates orgs with. If the insert is refused, the trigger function sets `app.current_org_id` to `new.id` for the insert and restores the previous value (`set_config(..., true)`). Record the result in `research.md` and use the working form in T004
- [ ] T004 Migration `supabase/migrations/<UTC timestamp>_org_apps.sql` (idempotent, one file, in this order): table `org_apps (org_id uuid not null references public.organizations(id) on delete cascade, app text not null, added_by uuid, added_at timestamptz not null default now(), primary key (org_id, app))`; enable + force RLS; `revoke all … from public, anon, authenticated`; select/insert/delete policies `org_id::text = current_setting('app.current_org_id', true)` (guarded by `pg_policies` checks like `20261029100000_org_entitlements.sql`); `grant select, insert, delete on public.org_apps to app_ledger`; function `public.org_apps_seed()` (security definer, `set search_path = public`) + `create trigger organizations_seed_apps after insert on public.organizations`; backfill `insert … select o.id, a.app from public.organizations o cross join (values ('clinic'),('extras')) a(app) on conflict do nothing`. Header comment with the rollback statements
- [ ] T005 [P] Drizzle table `src/server/db/pg-schema/org-apps.ts` (follow `pg-schema/entitlements.ts`), exported where the pg schema barrel expects it
- [ ] T006 [P] `src/lib/modules/apps.ts`: `APPS = { clinic: ['finances','stock','pos','sales','scheduling','team','crm','ads'], extras: ['memberships','support'] }`, `NO_APP_MODULES = ['workforce','pulse','teamSettings','posAppointments']`, `appOfModule(id)`; test `apps.test.ts`: every `MODULE_MANIFEST` id is in exactly one app or in `NO_APP_MODULES`, none in two (FR-013)
- [ ] T007 Postgres-lane test `src/server/services/org-apps.sql.integration.test.ts` (same harness and loud-skip guard as the existing `*.sql.integration.test.ts`; add it to the CI lane that runs them): migration applies twice without change; a new org gets both rows from the trigger; a second backfill run inserts 0 rows; `app_ledger` inside `withOrgCore` reads both rows; without the org GUC reads none (SC-002, SC-006)

## Phase 3: User Story 2 — a module shows only when its app was added (P1)

- [ ] T008 [US2] `src/lib/modules/availability.ts`: `team.appPrefixes` → `['/team']`; add `teamSettings: { appPrefixes: ['/settings/team'], kinds: ['business'] }`; `ModuleAvailabilityContext.apps?: readonly string[]` (doc: absent = not checked); in `isModuleAvailable`, after the kind check: `const app = appOfModule(moduleId); if (app && ctx.apps && !ctx.apps.includes(app)) return false;`. Update `availability.test.ts:56-57`; keep `route-guard.test.ts:91` green
- [ ] T009 [US2] Tests in `src/lib/modules/availability.test.ts` + `route-guard.test.ts`: (a) exhaustive equivalence — for every manifest id × kind ∈ {business, personal, undefined} × switch ∈ {absent, true, false}: result with `apps: ['clinic','extras']` equals result with `apps` absent (SC-001); (b) `apps: ['extras']` blocks every Clinic module path and navigation check, leaves `/settings/team`, `/workforce`, `/pulse`, unmapped paths open; (c) `apps: ['clinic']` + pos switch false ⇒ pos blocked; (d) unknown app name ignored; (e) `/pos/appointments` follows Clinic
- [ ] T010 [US2] `src/server/services/org-apps.service.ts`: `listOrgApps(ctx)` — `cached(keys.hub('org-apps', { t: ctx.tenantId }), { ttl: '5m', swr: '1m', tags: [...tags.tenantDomain(ctx.tenantId, 'apps')] }, …)` over a `withOrgCore` select; returns `undefined` and logs `[org-apps] unreadable` (on throw) or `[org-apps] empty` (zero rows) with the org id; `// TODO(handoff): the empty rule goes away in P3 (proposals/2026-11-26-hub-apps-clinic-package.md)`. `setOrgApp(ctx, app, present, addedBy?)` under `withOrgCore`, then `invalidateTags`. Unit tests with the mocked-db pattern used by `modules.service` tests: both rows → array; throw → undefined + log; empty → undefined + log; set → invalidates. Add the file to `src/server/db/rls-bypass-inventory.json` if it calls `getCoreDb` (class `org-scoped`)
- [ ] T011 [US2] Wire: `src/hooks.server.ts:467` add `listOrgApps({ db: getCoreDb(), tenantId, profileId })` to the existing `Promise.all` (its own `.catch(() => undefined)`), set `event.locals.orgApps`, pass `apps` to `isAppRouteBlocked`; `src/app.d.ts` `orgApps?: readonly string[]`; `src/routes/(app)/+layout.server.ts` return `orgApps: locals.orgApps` in every branch that returns `moduleStates` (incl. the role-simulation branch at `:119-132`) — never `[]`; `src/lib/access/can.svelte.ts:106,115` pass `apps: accessData().orgApps`; extend the access-data type
- [ ] T012 [US2] Tests: hook-level (existing hook/route-guard test harness) — org without Clinic ⇒ `/crm` 404, `/settings/team` and `/home` 200; `can.svelte.test.ts` — navigation hides Clinic entries when `orgApps: ['extras']`, shows them when `orgApps` undefined

## Phase 4: User Story 1 — every existing org keeps what it has (P1)

- [ ] T013 [US1] Non-page readers unchanged (FR-007, FR-011, SC-003): tests that with the org's apps set to `['extras']`, `listModuleStates`, `isModuleEnabled`, `bothEnabled`, `effectiveModuleEnabled`, the system-agents registry module list (`src/lib/server/system-agents/registry.ts:156-166`) and the layout's `schedulingEnabled` / `stockEnabled` return exactly what they return with both apps
- [ ] T014 [US1] Fail-open end to end (SC-004): with `listOrgApps` rejecting, and with it resolving `undefined`, the hook lets every page through and logs once per request with the org id

## Phase 5: User Story 3 — new orgs unchanged (P2)

- [ ] T015 [US3] In the Postgres-lane test: creating an org through `organization-bootstrap.service` and through provisioning (`organization-provision.service.ts:301-386`) leaves both rows; calling provisioning twice does not fail (FR-004)

## Phase 6: Polish & release

- [ ] T016 Pre-flight on production (needs the owner's explicit OK; read-only except inside the rolled-back transaction; session port `:5432`, never `SET` on the pooler): `begin; \\i <migration>; select count(*) from organizations; select count(*) from org_apps; rollback;` — rows = 2 × orgs; confirm no lock wait over 3 s (`set local lock_timeout = '3s'`)
- [ ] T017 Gates in the foreground: `bun run check`; targeted vitest (T002 set + new); the Postgres lane for T007/T015; `bun scripts/rls-bypass-inventory.ts --check`; `bun scripts/qa/check-migration-seed-pairing.ts` (add the seed assertion it asks for); rls-coverage test (no allowlist entry expected: the table has an org policy); prettier on every changed and created file; `bun run build`
- [ ] T018 Draft PR `feat(apps): record which apps an org has added (no visible change)` with the spec link, SC evidence and the T016 output; ready only when CI is fully green; owner merges
- [ ] T019 After deploy (read-only): every org has both rows; `/en/login` 200; one FACES module page responds as before for the QA viewer; record in the spec's delivery note

## Dependencies

T001–T002 → T003 → T004 → (T005 ∥ T006) → T007 → T008 → T009 → T010 → T011 → T012 → (T013 ∥ T014 ∥ T015) → T016 → T017 → T018 → T019.

## Implementation strategy

Database first and proven (T003–T007), then the one predicate clause with its exhaustive equivalence test (T008–T009), then wiring (T010–T012). If the equivalence test fails for any combination, stop: that combination is a visible change.
