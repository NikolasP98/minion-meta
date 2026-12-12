# Implementation plan: Agent Builder schedules get one owner

**Branch** `NikolasP98/cordis-agent-builder-next` (minion-meta, spec only) · **Date** 2026-12-12 · **Spec** [spec.md](spec.md) · **Gateway pin** minion-ai `DEV` `775811576a4`

## Summary

With a new startup switch, start one process owner for Agent Builder schedules next to the data-method owner. Use the existing Cordis generation slot unchanged. The owner reads `schedules.json` once at boot and refuses an unreadable file instead of erasing it. Every save is an atomic, synchronous replace, and memory changes only after a save succeeds. A due time is claimed on disk before its flow fires. The `flows-scheduler` service keeps its id and starts and stops the owner's timer. The three methods keep their names, payloads and permissions, and fail visibly when a save fails. Slice 1 is one minion-ai PR to `DEV`.

## Technical context

- **Language and runtime:** TypeScript, Node 22+ (minion-ai gateway, pnpm workspace).
- **Code touched, gateway core** (kept small, mirroring the data owner):
  - new `src/plugins/lifecycle/flows-schedules.ts`: process state under `Symbol.for("minion.gateway.flows-schedule-lifecycle")`, method names, status type, `getFlowsScheduleOwner()`. No extension import, as in `flows-data.ts`;
  - new `src/plugins/lifecycle/flows-schedules-runtime.ts`: owner built on `createGenerationSlot`, plus `startFlowsScheduleOwner` and `assertFlowsScheduleRegistration`;
  - `src/gateway/server.impl.ts`: read the switch, start the owner, register its close and the registration assert, beside `:490-526`;
  - `src/plugins/registry.ts:295-320` (reserve the three names), `src/plugins/loader.ts:203-221`, `:618` (owner identity in the cache check);
  - `src/gateway/server-methods/plugins.ts:117-135` (`schedules` status).
- **Code touched, extension:** `extensions/flows/src/scheduler.ts`. Add the exported store functions `readScheduleFile` (returns missing, ok or unreadable) and `writeScheduleFile` (temporary file, `fsyncSync`, `renameSync`). Export `fire` unchanged. Branch `installScheduler` on `getFlowsScheduleOwner()`. The legacy code below that branch is unchanged.
- **Not touched:** `adapter.ts`, `flows-data*.ts`, relay, reactions, data nodes, `src/flows/trigger-manager.ts`, `src/platform/cron/`, Hub.
- **Storage:** same file and format. No migration.
- **Testing:** Vitest. Unit lane for `src/plugins/lifecycle/` and `src/gateway/server-methods/plugins.test.ts`, extensions lane for `extensions/flows/src/scheduler.test.ts`. The child-process e2e `src/gateway/server.flows-lifecycle.e2e.test.ts` runs locally with `pnpm exec vitest run --config vitest.e2e.config.ts <file>`, and its output goes in the PR body, because PR CI does not run `*.e2e.test.ts` (spec 169). Never run root `pnpm test` on this machine; run focused files only.
- **Gates:** `pnpm tsgo` (after `pnpm baml:generate` in a fresh worktree), oxlint and oxfmt on touched files, `pnpm build`, `pnpm release:check`, PR CI, and both full Linux Node shards (`gh workflow run ci.yml --ref <branch>`). Do not run builds in parallel; spec 169 saw false `release:check` failures from overlapping builds.
- **Scale:** one owner per gateway process. Schedules per gateway are few; the count in production is unmeasured.

## Constitution check

| Principle | Status |
| --- | --- |
| I. Spec before code | Spec, plan and tasks come first. This PR contains no code |
| II. AS-IS, TO-BE, DELTA with evidence | AS-IS is pinned to `775811576a4`. T-1, T-2 and T-3 must fail on it first; T-4 to T-8 cover new modules and say so |
| III. Slice-scoped delivery | One minion-ai PR to `DEV` from its own worktree, gates run first |
| IV. Required build steps | No UI, route, nav or user-facing Hub string. The three error texts are gateway RPC messages, like the existing `UNAVAILABLE` texts in `flows-data-runtime.ts:51-53`. RBAC is unchanged |
| V. Security and data gates | Tagged `data`: the slice changes how the schedule file is written. Owner approval before code, owner merge |

No violations.

## Design

### Owner shape

```text
owner (process global, one per gateway process)
  storePath        resolved once from STATE_DIR at boot
  schedules        Map<flowId, FlowSchedule>, committed only after a save succeeds
  status           serving | degraded | unavailable | stopped (+ redacted reason)
  slot             createGenerationSlot<Targets>()
    generation     { targets: three sync handlers }               unarmed
    generation     { targets, interval }  disposer = clearInterval armed
  arm() / disarm() slot.replace(armed | unarmed); no-op if already in that state
  close()          slot.close(); status = stopped
```

The targets close over the owner, not over a generation, so the map survives a replace without a re-read. Stable dispatch wrappers are registered once per registry, as `installDataNodes` does (`extensions/flows/src/data-nodes.ts:508-514`). They call `slot.target()` and answer `UNAVAILABLE` when there is no target.

### Check

```text
due  = [s for s in schedules if isDue(s, now)]
if due is empty: return
next = copy(schedules) with lastFired = now for each due entry
try writeScheduleFile(storePath, next)
  ok   -> schedules = next; status = serving; for s in due: void fire(s.flowId)
  fail -> status = degraded; fire nothing
```

### Boot order

1. Switch read → `startFlowsScheduleOwner()` → read the file → publish the unarmed generation. Register the close in phase `durability` after `ws-requests`.
2. `loadGatewayPlugins` → `installScheduler` attaches the wrappers and the service → `assertFlowsScheduleRegistration`.
3. Listener → sidecars → `flows-scheduler.start` → `owner.arm()`.

No data model change, so this plan has no `data-model.md`. The [spec's DELTA](spec.md#delta-and-verification) is the verification, so there is no separate quickstart.

## Slices

- **Slice 1 (this plan):** FR-01 to FR-10, T-1 to T-10.
- **Later:** see [Direction](spec.md#direction-after-slice-1). Message checking is slice 2 and gets its own spec.
