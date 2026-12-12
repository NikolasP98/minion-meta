# Tasks: Agent Builder schedules, slice 1 (fail-closed store, claim before dispatch)

**Input:** [spec.md](spec.md), [plan.md](plan.md)
**Repository:** minion-ai. Branch from fetched `origin/DEV` in an isolated worktree, one draft PR to `DEV`. Paths are relative to that repository.
**Format:** `[ID] [P?] description`. `[P]` means the task can run in parallel with the other `[P]` tasks in its phase. One task is one reviewable commit, including its test.

Start after the spec PR merges, per the [owner's item 130 decisions](spec.md#approved-on-item-130).

Use temporary state directories, made-up flow ids and a loopback receiver only: no production host, no Hub database, no real number. Never run root `pnpm test` on the development machine. R-1 (the release floor) and slice 2 have no tasks here.

## Phase 0: Confirm the baseline

- [ ] A001 On fetched `origin/DEV`, confirm the AS-IS anchors: `scheduler.ts:32-48`, `:57-124`, `:127-188`; `services.ts:49-75`; `server-post-listen-lifecycle.ts:132-189`; `server-owned-resources.ts:695-705`, `:728-775`, `:813-821`; `server-methods.ts:279-393`; `flows-lifecycle-child.ts:118-132`; `server.flows-lifecycle.e2e.test.ts:58-86`, `:247-257`; `gateway-entrypoint.sh:38-43`; `langgraph-server/src/flow/server.ts:142-185` in minion-meta. If `DEV` has moved past `775811576a4` and an anchor differs, stop and report it. No code.

## Phase 1: Fixture and tests that fail on `DEV`

Commit these on a branch at `775811576a4` with no implementation. Nothing here may import a module `DEV` lacks.

- [ ] A002 Add the spec's [child fixture](spec.md#fixture-test-only-valid-on-dev) to `src/gateway/test-support/flows-lifecycle-child.ts` and `src/gateway/server.flows-lifecycle.e2e.test.ts`. Cover the state-dir override, admission-only and start-settled paths, the start gate and throw option, both timer interception scopes, per-lifetime counters, scoped clock and fetch settlement, both restart modes, and the loopback receiver with teardown. Add `src/gateway/test-support/legacy-schedule-reader.ts` with the frozen reader logic from `scheduler.ts:57-67` at `775811576a4`.
- [ ] A003 [P] T-1, T-2, T-9 (E2E) and T-12 (E2E refused case) in `src/gateway/server.flows-lifecycle.e2e.test.ts`.
- [ ] A004 [P] T-4, T-5 and T-7 in the same file.
- [ ] A005 [P] T-6, T-8 and T-10 (E2E) in the same file. Give each T-8 subcase its own runnable test and seed T-8(e) using the pinned legacy serialization.
- [ ] A006 Red receipt: run `pnpm exec vitest run --config vitest.e2e.config.ts src/gateway/server.flows-lifecycle.e2e.test.ts` on this commit. Record the SHA and, per test, pass or the failing assertion and its cause. T-1, T-2, T-4, T-5, T-6, T-8 (a, b, d), T-9 (E2E) and T-12 (E2E refused) must fail for the cause the spec states; T-7, T-8 (c, e), T-10 (E2E) and the existing tests must pass. A test that fails for another reason is fixed before going on.

## Phase 2: Store and preflight

- [ ] A007 Add `extensions/flows/src/schedule-store.ts` using only `node:` built-ins and erasable TypeScript. Add T-3 to `extensions/flows/src/schedule-store.test.ts` for read classification, complete writes, mode, cleanup and every specified failure outcome. Include the validator's legacy edge values (`every: 0`, negative and fractional, plus `atTime: null` and an unrecognized text anchor). Run `pnpm exec vitest run --config vitest.extensions.config.ts extensions/flows/src/schedule-store.test.ts`.
- [ ] A008 Add `extensions/flows/scripts/check-schedule-file.ts` (S1-FR-09). Add T-13's worktree cases to `schedule-store.test.ts`. Spawn `process.execPath --experimental-strip-types <script> <file>` for each path and once without a path. Assert the exit status and refusal class where applicable. Check fixture bytes and metadata, allowing read-access time to change. Run the same extensions command.

## Phase 3: Scheduler

- [ ] A009 Rewire `extensions/flows/src/scheduler.ts` for S1-FR-04 to S1-FR-07. Apply the truth table, publish readiness after arm, match stop and uncertainty to the service context, clone changed entries, and save claims before a single scheduler dispatch using `redirect: "manual"`. Remove the fallback store path. Add T-9 (Ext) and T-11 to `extensions/flows/src/scheduler.test.ts` using the real handlers and service with injected boundaries. Run both extensions files and the E2E file with gate 2's commands. Every Phase 1 test must pass.
- [ ] A010 [P] T-10 (GW): an `operator.admin` client with `features: []` is authorized by `authorizeGatewayMethod` for the three `flows.schedule.*` names, in `src/gateway/server-core/server-methods.test.ts`. Run `pnpm exec vitest run --config vitest.gateway.config.ts src/gateway/server-core/server-methods.test.ts`.

## Phase 4: Gates and PR

- [ ] A011 Run [exact-head gates](spec.md#exact-head-gates-slice-1-implementation-pr) 2 to 5 on the implementation SHA, including T-13 from the packed artifact. Open the draft PR to `DEV` with A006's red receipt, green exit statuses, both preflight command forms, and the dispatched full-partition receipt. Record open ends per the repo handoff contract, including the queued stop window and the pending R-1 receipt. Request independent standards and spec review. The owner merges the data-tagged PR. Any new implementation head repeats gates 2 to 5. Rollout waits for R-1.

## Dependencies

A001 → A002 → (A003, A004, A005) → A006 → A007 → A008 → (A009, A010) → A011.
