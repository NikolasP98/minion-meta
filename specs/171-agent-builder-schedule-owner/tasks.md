# Tasks: Agent Builder schedules get one owner, slice 1

**Input:** [spec.md](spec.md), [plan.md](plan.md)
**Repository:** minion-ai. Branch from fetched `origin/DEV` in an isolated worktree, one draft PR to `DEV`. Paths are relative to that repository.
**Format:** `[ID] [P?] description`. `[P]` means the task can run in parallel with the other `[P]` tasks in its phase. One task is one reviewable commit, including its test.

Use temporary state directories, made-up flow ids and a fake runner on loopback only: no production host, no Hub database, no real number. Never run root `pnpm test` on this machine.

## Phase 0: Confirm the baseline

- [ ] A001 On fetched `origin/DEV`, confirm the AS-IS anchors in the spec: `scheduler.ts:32-48`, `:57-76`, `:111-124`, `:171-188`; `server.impl.ts:490-526`; `services.ts:49-60`; `server-close.ts:219-237`; `stack.yml:85-93`. If `DEV` has moved past `775811576a4` and any anchor differs, stop and report the difference. No code in this task.

## Phase 1: Tests that fail on `DEV`

- [ ] A002 Extend the child fixture (`src/gateway/test-support/flows-lifecycle-child.ts`). `state` also reports whether `globalThis.__minion_flows_scheduler_state__` exists and the schedule owner's status. Add a loopback fake runner, started by the parent test and passed as `FLOWS_RUNNER_URL`, that records each POST body. Add an `env` argument to the e2e `start()` helper so a test can set `MINION_FLOWS_SCHEDULE_PILOT=1`.
- [ ] A003 [P] T-1 in `src/gateway/server.flows-lifecycle.e2e.test.ts`: write `[{` to `<state>/plugins/flows/schedules.json`, boot with the switch on, register `flow-b` as admin. Expect `UNAVAILABLE` and identical file bytes.
- [ ] A004 [P] T-2 in the same file: boot with the switch on and an injected failing `writeFile` (start option `flowsScheduleLifecycle`, passed through the child). Register `flow-a`. Expect `UNAVAILABLE`, then `flows.schedule.list` without `flow-a`. Until A008 adds the option, the child passes it and `DEV` ignores it.
- [ ] A005 [P] T-3 in the same file: switch on. Expect the legacy state absent, an owner present, `flows-scheduler` started once, and after `stop`, owner `stopped`.
- [ ] A006 Run A003 to A005 on `DEV` with `pnpm exec vitest run --config vitest.e2e.config.ts src/gateway/server.flows-lifecycle.e2e.test.ts` and save the failure output for the PR body.

## Phase 2: Store

- [ ] A007 In `extensions/flows/src/scheduler.ts`, add and export `readScheduleFile(path)` and `writeScheduleFile(path, list)` (spec FR-03, FR-04), and export `fire`. Do not change `installScheduler`'s legacy body. T-7 goes in `extensions/flows/src/scheduler.test.ts`: missing, unreadable, bad shape and duplicate files; a failing rename keeps the old bytes and removes the temporary file; the output parses through the legacy `load` shape. Run `pnpm exec vitest run extensions/flows/src/scheduler.test.ts`.

## Phase 3: Owner

- [ ] A008 Add `src/plugins/lifecycle/flows-schedules.ts` and `flows-schedules-runtime.ts` (plan, Owner shape and Check). Take test injection only through `startFlowsScheduleOwner(options: { writeFile?, fire?, now? })`. T-4, T-5 and the owner part of T-6 go in `src/plugins/lifecycle/flows-schedules.test.ts`, with fake timers. Run that file plus `adapter.test.ts` and `cordis-packed.test.ts`.
- [ ] A009 Wire the owner into `server.impl.ts` behind `MINION_FLOWS_SCHEDULE_PILOT`, the `flowsScheduleLifecycle` start option, the close resource and the registration assert. Reserve the three names in `registry.ts` and add owner identity to the loader cache check (`loader.ts`). Branch `installScheduler`: when there is an owner, register its wrappers and a `flows-scheduler` service whose `start`/`stop` call `getFlowsScheduleOwner()?.arm()`/`.disarm()` at call time, then return. Finish T-6 (registry and loader). Run the lifecycle tests, then A003 to A005, which must now pass.
- [ ] A010 [P] FR-08: add `schedules` to the `flows` answer in `src/gateway/server-methods/plugins.ts`. T-8 in `src/gateway/server-methods/plugins.test.ts`.
- [ ] A011 [P] T-9 and T-10 in the e2e file: an `operator.read` caller is refused in both modes; the fake runner sees `{ flowId, prompt: "", eventPayload: { scheduled: true } }`; the existing two tests pass with the switch off.

## Phase 4: Gates and PR

- [ ] A012 Run `pnpm tsgo`, oxlint and oxfmt on touched files, `pnpm build`, then `pnpm release:check`, one at a time. Open a draft PR to `DEV` with the A006 failure output, the local e2e run, and a `TODO(handoff)` plus meta proposal entry for every open end. Dispatch both full Linux Node shards on the exact head. Request independent standards and spec review. Do not merge; the owner merges (tag `data`).

## Dependencies

A001 → A002 → (A003, A004, A005) → A006 → A007 → A008 → A009 → (A010, A011) → A012.
