# Quickstart — validate spec 156

1. Unit: `bunx vitest run src/lib/modules src/lib/access src/server/services/org-apps.service.test.ts` — equivalence (every manifest id × kind × switch: apps={clinic,extras} ≡ apps absent), completeness of the app list, `teamSettings`, Clinic removed ⇒ only Clinic pages blocked, unknown app ignored, fail-open on throw and on empty.
2. Postgres lane (`*.sql.integration.test.ts`, CI throwaway Postgres): apply the migration; an inserted org gets both rows from the trigger; the fill is repeatable; read as `app_ledger` inside `withOrgCore` returns both rows; without the org GUC returns none.
3. Non-page readers: with Clinic removed, `listModuleStates`, `bothEnabled`, the system-agents registry and the layout flags return what they returned before.
4. Gates: `bun run check`, targeted vitest, `bun scripts/rls-bypass-inventory.ts --check`, migration–seed pairing, prettier, `bun run build`.
5. Pre-flight (owner OK needed): dry-run the migration on production inside `begin … rollback`; count orgs × 2 = rows.
6. After deploy: read-only check that every org has both rows and the hub pages of FACES respond as before.
