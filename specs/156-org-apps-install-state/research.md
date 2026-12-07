# Research — spec 156 (P1)

| # | Decision | Rationale | Rejected |
|---|---|---|---|
| R1 | Separate `org_apps` record; one optional `apps` input to `isModuleAvailable` | One clause, one row per org and app; `app_modules` and its many readers untouched | Flipping "absent = enabled" |
| R2 | `apps` absent = not checked (fail-open); empty read = not checked in P1 | Apps gate pages only; forced RLS returns zero rows on misconfiguration; plans already resolve outages to "everything" for pages (`entitlements.service.ts:96-104`) | Error page on read failure; empty = no apps |
| R3 | Trigger on `organizations` insert + backfill in one migration | Several creation paths (`organization-bootstrap.service.ts:82`, provisioning, seeds); migrations run while old code serves (`db-migrate.ts:12-20`) | Writing from provisioning code |
| R4 | App→module list in one pure file + completeness test | `stock` comes through the SDK facts, the rest from the manifest literal; one list is checkable | An `app` field on each manifest entry |
| R5 | `teamSettings` manifest entry (business only, no app) | `/settings/team` must survive without Clinic and stay hidden for personal orgs | Dropping the prefix from `team` |
| R6 | Own cache key and tag | Mixed deployments share the cache during rollout | Extending the module-states cache value |
| R7 | Readers that do NOT get the condition: module switches, API gates, assistant registry, layout flags, Settings → Modules | Owner: "All orgs inherently have all modules, just unlocked via what UI they decide to pull" | Gating data or APIs |

**T003 result (2026-12-06, disposable PostgreSQL 15, networking disabled):** With `FORCE ROW LEVEL SECURITY` and a non-bypass trigger owner, the unscoped trigger rejected inserts from both `postgres` (bootstrap) and `service_role` (legacy provisioning). Scoping the trigger to `new.id` with transaction-local `set_config` let both inserts succeed, produced exactly one Clinic and one Extras row per org, and restored the caller's original org scope. The migration uses this form even if its definer can bypass RLS. T007 runs the exact migration and backfill in the PostgreSQL lane. This was not a production pre-flight.
