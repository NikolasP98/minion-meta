# Tasks: Agent Builder schedules, slice 1 (fail-closed store, claim before send)

**Input:** [spec.md](spec.md), [plan.md](plan.md)
**Repository:** minion-ai. Branch from fetched `origin/DEV` in an isolated worktree, one draft PR to `DEV`. Paths are relative to that repository.
**Format:** `[ID] [P?] description`. `[P]` means the task can run in parallel with the other `[P]` tasks in its phase. One task is one reviewable commit, including its test.

Use temporary state directories, made-up flow ids and a loopback receiver only: no production host, no Hub database, no real number. Never run root `pnpm test` on the development machine. Slice 2 has no tasks here.

## Phase 0: Confirm the baseline

- [ ] A001 On fetched `origin/DEV`, confirm the AS-IS anchors: `scheduler.ts:32-48`, `:57-124`, `:127-188`; `services.ts:49-75`; `server-post-listen-lifecycle.ts:132-189`; `server-owned-resources.ts:695-705`, `:728-775`, `:813-821`; `stack.yml:85-93`, `:182-190`; `langgraph-server/src/flow/server.ts:142-185` in minion-meta. If `DEV` has moved past `775811576a4` and an anchor differs, stop and report it. No code.

## Phase 1: Fixture and tests that fail on `DEV`

Commit these on a branch at `775811576a4` with no implementation. Nothing here may import a module `DEV` lacks.

- [ ] A002 Fixture in `src/gateway/test-support/flows-lifecycle-child.ts` and the e2e helpers: captured `flows-scheduler` interval (swap `setInterval`/`clearInterval` only during the synchronous body of the proxied `start`), IPC `schedule-check { at }` with a scoped `Date.now`, IPC `stop` returning the shutdown summary, interval and clear counts and store state before exit, `restart: "fresh" | "same-pid"`, an `env` argument, and a parent loopback receiver with modes `ok`, `hold` and `redirect`. Add `src/gateway/test-support/legacy-schedule-reader.ts`, a verbatim copy of `scheduler.ts:57-67` at `775811576a4`.
- [ ] A003 [P] T-1, T-2 and T-9 in `src/gateway/server.flows-lifecycle.e2e.test.ts` (spec DELTA).
- [ ] A004 [P] T-4, T-5 and T-7 in the same file.
- [ ] A005 [P] T-6, T-8 and T-10 in the same file. The T-6 preflight step stays `todo` until A008 adds the preflight; record that in the red receipt.
- [ ] A006 Red receipt: run `pnpm exec vitest run --config vitest.e2e.config.ts src/gateway/server.flows-lifecycle.e2e.test.ts` on this commit. Record the SHA and, per test, pass or the failing assertion and its cause. T-1, T-2, T-4, T-5, T-6, T-8 (a, b, d) and T-9 must fail for the cause the spec states; T-7, T-10 and the existing tests must pass. A test that fails for another reason is fixed before going on.

## Phase 2: Store

- [ ] A007 Add `extensions/flows/src/schedule-store.ts` (plan: Save, Store states) and T-3 in `extensions/flows/src/schedule-store.test.ts` with the injected `fs` boundary: validator cases including legacy edge values (`every: 0`, negative, fractional; `atTime: null`; a non-`HH:MM` string), `lstat` classes (missing, regular, symlink, directory, owner mismatch through the boundary), and the four save failure points. Run the extensions lane.
- [ ] A008 Add `extensions/flows/scripts/check-schedule-file.ts`, the read-only preflight over `classifyScheduleFile`. Enable the T-6 preflight step. Record the exact command in the PR body.

## Phase 3: Scheduler

- [ ] A009 Rewire `extensions/flows/src/scheduler.ts` (plan: Method, Check, Service): shared validator, store states, claim before send, `fire(deps, flowId)` with `redirect: "manual"`, no `storePathDefault()` for reads or writes. Run the extensions lane, then the e2e file: every Phase 1 test must now pass.

## Phase 4: Gates and PR

- [ ] A010 Run the [exact-head gates](spec.md#exact-head-gates-slice-1-implementation-pr) in order on the implementation SHA. Open a draft PR to `DEV` with the A006 red receipt, the green runs with exit status, the preflight command, the dispatched full-shard run ids, and a `TODO(handoff)` plus meta proposal entry for every open end (at least: the shutdown stop still queued behind other services until slice 2). Request independent standards and spec review. Do not merge; the owner merges (tag `data`).

## Dependencies

A001 → A002 → (A003, A004, A005) → A006 → A007 → A008 → A009 → A010.
