# Implementation Plan: Which apps an org has added (Apps program P1)

**Branch**: hub `feat/156-org-apps` (PR base `master`) · meta `spec/156-org-apps-install-state` | **Date**: 2026-11-28 | **Spec**: [spec.md](spec.md) | **Proposal**: `proposals/2026-11-26-hub-apps-clinic-package.md` (P1)

**Input**: spec.md pass 2 + EGM review (`.local/egm/2026-11-28-org-apps-p1/critic_report.md`). Anchors: hub master `9eca9db2`.

## Summary

One new table (`org_apps`), filled for every org and kept filled by a database trigger on org creation. One new optional input (`apps`) to the single availability predicate, which reaches the page guard and the navigation check and nothing else. Reads fail open. No visible change.

## Technical Context

**Language/Version**: TypeScript strict, SvelteKit 2 / Svelte 5, Postgres (Supabase) · **Primary Dependencies**: drizzle (`sql`, pg schema), `@minion-stack/cache` (`cached`, tags) · **Storage**: new table `public.org_apps` (one SQL migration applied by `scripts/db-migrate.ts` during the production build) · **Testing**: vitest unit, Postgres-lane `*.sql.integration.test.ts` (CI throwaway Postgres), existing route-guard/availability suites · **Target Platform**: hub on Vercel · **Project Type**: web app · **Performance Goals**: +1 primary-key read per app page request, inside the existing `Promise.all` (`hooks.server.ts:467`), cached 5 min; < 5 ms median added (SC-005) · **Constraints**: no behavior change; migration runs while the previous version serves; forced RLS · **Scale/Scope**: a handful of orgs, 2 rows each.

## Constitution Check

| Principle | Status |
|---|---|
| I. Spec before code | ✅ spec pass 2, this plan, tasks.md; EGM reviewed |
| II. AS-IS → TO-BE → DELTA with evidence | ✅ spec §AS-IS anchored; proposal P1 row |
| III. Slice-scoped delivery | ✅ one hub PR from an isolated worktree; gates in the foreground |
| IV. Required build steps | ✅ no UI, no strings, no new route/API/nav; RBAC unchanged; route contract unchanged. New DB reader ⇒ `rls-bypass-inventory.json` entry; new table ⇒ migration + QA seed pairing check (`check-migration-seed-pairing`) |
| V. Security/data human gates | ⚠ **data-tagged**: owner approves the spec before code and merges the PR. Pre-flight per `hub-db-migration-pipeline`: dry-run the migration against production inside `begin … rollback` with the owner's OK before the PR is marked ready |

## Project Structure

### Documentation

```text
specs/156-org-apps-install-state/  spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md · contracts/apps.md · checklists/requirements.md
```

### Source Code (hub)

```text
supabase/migrations/<ts>_org_apps.sql            # NEW: table, RLS, grant, trigger on organizations, backfill
src/server/db/pg-schema/org-apps.ts              # NEW: drizzle table (follow pg-schema/entitlements.ts)
src/lib/modules/apps.ts                          # NEW pure: APPS, MODULE_APP, NO_APP_MODULES, appOfModule()
src/lib/modules/availability.ts                  # teamSettings entry; `apps?` on ModuleAvailabilityContext; one clause in isModuleAvailable
src/lib/modules/route-guard.ts                   # RouteGuardContext passes `apps?` through (already structural)
src/server/services/org-apps.service.ts          # NEW: listOrgApps (cached, own key+tag, fail-open), setOrgApp (internal, invalidates)
src/hooks.server.ts                              # read apps in the existing Promise.all; locals.orgApps; pass to isAppRouteBlocked
src/app.d.ts                                     # locals.orgApps?: readonly string[]
src/routes/(app)/+layout.server.ts               # layout data `orgApps` (undefined when unknown, never [])
src/lib/access/can.svelte.ts                     # pass accessData().orgApps to isModuleAvailable (2 call sites)
src/server/db/rls-bypass-inventory.json          # entry for org-apps.service.ts
scripts/qa/seed/*                                # nothing to seed: the trigger fills QA orgs; pairing check satisfied by a seed assertion
```

**Structure Decision**: existing hub layout; one pure module for the app definitions, one small service mirroring `entitlements.service.ts`.

## Design

### Data — [data-model.md](data-model.md)
`public.org_apps(org_id uuid references organizations(id) on delete cascade, app text not null, added_by uuid null, added_at timestamptz default now(), primary key (org_id, app))`; RLS enabled and forced; `revoke all … from public, anon, authenticated`; select policy `org_id::text = current_setting('app.current_org_id', true)`; `grant select, insert, delete on public.org_apps to app_ledger`; insert/delete policies with the same org predicate (the internal writer runs under `withOrgCore`). No CHECK on `app` (a new app needs no migration); unknown names are ignored by the reader.

### Fill and creation — one migration, in this order
1. create table + RLS + grants;
2. `create function public.org_apps_seed() returns trigger security definer set search_path = public` → `insert into org_apps(org_id, app) values (new.id,'clinic'),(new.id,'extras') on conflict do nothing`; `create trigger organizations_seed_apps after insert on public.organizations for each row execute function org_apps_seed()`;
3. backfill: `insert into org_apps(org_id, app) select o.id, a.app from organizations o cross join (values ('clinic'),('extras')) a(app) on conflict do nothing`.
The migration runner applies a file in one transaction, so no org can be created between 2 and 3 without the trigger. Old code serving during the release, rollbacks and every creation path (`organization-bootstrap.service.ts:82`, provisioning, QA seeds) are covered by the trigger. P3 drops the trigger. Rollback statement (documented, not shipped): `drop trigger …; drop function …; drop table org_apps;` after removing the availability clause.

### App definitions (`src/lib/modules/apps.ts`, pure)
`APPS = { clinic: ['finances','stock','pos','sales','scheduling','team','crm','ads'], extras: ['memberships','support'] } as const satisfies Record<string, readonly ModuleId[]>`; `NO_APP_MODULES = ['workforce','pulse','teamSettings','posAppointments']` (`posAppointments` follows POS and scheduling through `requires`). `MODULE_APP` is derived. A unit test asserts every `MODULE_MANIFEST` id is in exactly one of them (FR-013).

### Availability
- `MODULE_MANIFEST.team.appPrefixes` → `['/team']`; new `teamSettings: { appPrefixes: ['/settings/team'], kinds: ['business'] }` (keeps the personal-org rule; test `route-guard.test.ts:91` stays green; `availability.test.ts:56-57` updated).
- `ModuleAvailabilityContext` gains `apps?: readonly string[]` — **absent = not checked**, exactly like `features?` (`route-guard.ts:65-66`).
- `isModuleAvailable`: after the kind check, `const app = MODULE_APP[moduleId]; if (app && ctx.apps && !ctx.apps.includes(app)) return false;` — nothing else changes. `effectiveModuleEnabled`, `listModuleStates`, `isModuleEnabled`, `bothEnabled`, the system-agents registry, `schedulingEnabled`/`stockEnabled` and Settings → Modules are **not** touched (FR-007, FR-011).

### Reading (`org-apps.service.ts`)
`listOrgApps(ctx): Promise<readonly string[] | undefined>` — `cached(keys.hub('org-apps', {t}), { ttl: '5m', swr: '1m', tags: tenantDomain(org,'apps') })` over a `withOrgCore` select. Returns `undefined` (not checked) and logs `[org-apps] unreadable` / `[org-apps] empty` with the org id when the read throws or returns zero rows (FR-008; the empty rule is marked `TODO(handoff)` for removal in P3). `setOrgApp(ctx, app, present, addedBy?)` inserts/deletes under `withOrgCore` and invalidates the tag (used by tests now, by P2 later).

### Wiring
- `hooks.server.ts:467` `Promise.all([listModuleStates(…), resolveEntitlements(…), listOrgApps(…)])`; `event.locals.orgApps = apps`; `isAppRouteBlocked(path, { kind, moduleStates, features, apps })`.
- `+layout.server.ts` returns `orgApps: locals.orgApps` in both branches (role simulation too); undefined stays undefined.
- `can.svelte.ts:106,115` pass `apps: accessData().orgApps`.

## Complexity Tracking

| Addition | Why needed | Simpler alternative rejected because |
|---|---|---|
| DB trigger on `organizations` | Every creation path and the mixed-version release window | Provisioning-code write misses paths and old code |
| "empty = not checked" in P1 | Forced RLS returns zero rows on misconfiguration | Treating empty as "no apps" could blank a live clinic silently |
| Separate cache key | Old and new deployments share the cache during rollout | Extending the module-states value changes its shape under old code |
