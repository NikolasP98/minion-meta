# Implementation plan: Agent Builder schedules, slice 1 (fail-closed store, claim before send)

**Branch** `NikolasP98/cordis-agent-builder-next` (minion-meta, spec only) · **Date** 2026-12-12 (pass 2) · **Spec** [spec.md](spec.md) · **Gateway pin** minion-ai `DEV` `775811576a4`

## Summary

Harden Agent Builder's schedule store on the path that runs today, with no switch. One validator serves `register` and boot. The store reads a regular file only and refuses anything else without touching it. Every save is a synchronous exclusive-temp write, file `fsync`, rename and directory `fsync`, and memory changes only after the rename. A check saves its claims before it sends, and a send does not follow redirects. Methods refuse until the service has read the store. The slice 1 image becomes the rollback floor. Slice 1 is one minion-ai PR to `DEV`. Slice 2 (ownership in the generation slot) is planned separately after slice 1 ships.

## Technical context

- **Language and runtime:** TypeScript, Node 22+ (minion-ai gateway, pnpm workspace).
- **Code touched** (extension only):
  - new `extensions/flows/src/schedule-store.ts`: `validateScheduleEntry`, `readScheduleFile(path, fs?)` (returns `missing | ok | refused(reason)` from `lstat` first), `writeScheduleFile(path, list, fs?)` (returns `saved | refused | uncertain`), and `classifyScheduleFile(path)` for the preflight. The `fs` argument is a narrow injected boundary (`lstatSync`, `readFileSync`, `openSync`, `writeSync`, `fsyncSync`, `closeSync`, `renameSync`, `unlinkSync`, `mkdirSync`) used only by tests;
  - `extensions/flows/src/scheduler.ts`: `installScheduler` uses the store; state gains `phase: "starting" | "serving" | "degraded" | "unavailable"` and `reason`; `tick` saves before it calls `fire`; `fire(deps: { logger, runnerUrl }, flowId)` with `redirect: "manual"`; `storePathDefault()` is removed from reads and writes;
  - new `extensions/flows/scripts/check-schedule-file.ts`: the read-only preflight, built with the extension; the PR records the command that runs it against a path.
- **Test support touched:** `src/gateway/test-support/flows-lifecycle-child.ts` and `src/gateway/server.flows-lifecycle.e2e.test.ts` (fixture in the spec), new `src/gateway/test-support/legacy-schedule-reader.ts` (verbatim copy of `scheduler.ts:57-67` at `775811576a4`, for T-8 (e)).
- **Not touched:** core `src/`, `adapter.ts`, `flows-data*.ts`, `src/infra/json-files.ts`, the relay, reactions, data nodes, `src/flows/trigger-manager.ts`, `src/platform/cron/`, Hub, the runner.
- **Storage:** same file, same format, no migration. Ownership after a save is the process user; mode is kept.
- **Testing lanes:**
  - extensions: `pnpm exec vitest run --config vitest.extensions.config.ts extensions/flows/src/scheduler.test.ts extensions/flows/src/schedule-store.test.ts`;
  - e2e (not run by PR CI): `pnpm exec vitest run --config vitest.e2e.config.ts src/gateway/server.flows-lifecycle.e2e.test.ts`;
  - unit guard: `pnpm exec vitest run --config vitest.unit.config.ts src/plugins/lifecycle/`.
  Never run root `pnpm test` on the development machine.
- **Gates:** the [exact-head gates](spec.md#exact-head-gates-slice-1-implementation-pr), in order.
- **Scale:** schedules per gateway are few; production counts are unmeasured.

## Constitution check

| Principle | Status |
| --- | --- |
| I. Spec before code | Spec, plan and tasks first. This PR contains no code |
| II. AS-IS, TO-BE, DELTA with evidence | AS-IS pinned to `775811576a4`. Seven tests must be recorded failing on it first; T-3 is new; T-7, T-10, T-11 are guards |
| III. Slice-scoped delivery | Slice 1 is one minion-ai PR to `DEV`; slice 2 is a later PR with its own plan |
| IV. Required build steps | No UI, route or Hub string. The new texts are gateway RPC messages like `flows-data-runtime.ts:51-53`. RBAC unchanged |
| V. Security and data gates | Tagged `data`: the slice changes how the schedule file is written and read. Owner approval before code, owner merge, preflight before rollout |

No violations.

## Design

### Store states

```text
starting     before flows-scheduler.start has read the store, and after stop
serving      store read; last save (if any) saved
degraded     last check's claim save was refused; methods still serve
unavailable  refused file at start, or an uncertain save; methods refuse until restart
```

### Save

```text
writeScheduleFile(path, list):
  mkdir -p dirname(path), 0700               ─┐
  fd = open(tmp, "wx", modeOf(path) ?? 0600)  │ any throw → unlink(tmp) best effort
  write(fd, JSON.stringify(list, null, 2))    │            → refused
  fsync(fd); close(fd)                        │
  rename(tmp, path)                          ─┘
  fsync(open(dirname(path)))  throw → uncertain
  → saved
```

### Method

```text
if phase in (starting, unavailable): UNAVAILABLE(reason)
validate → INVALID_REQUEST (missing-fields envelope kept)
next = copy(map) with change
r = writeScheduleFile(path, values(next))
  saved     → map = next; respond ok
  refused   → UNAVAILABLE "could not save"
  uncertain → map = next; phase = unavailable; UNAVAILABLE "outcome unknown"
```

### Check

```text
if phase not in (serving, degraded): return
now = Date.now(); due = [s in map if isDue(s, now)]
if due is empty: return
next = copy(map) with lastFired = now for due
r = writeScheduleFile(path, values(next))
  saved     → map = next; phase = serving; for s in due: void fire(deps, s.flowId)
  refused   → phase = degraded
  uncertain → map = next; phase = unavailable
```

### Service

```text
start(ctx): path = join(ctx.stateDir, "plugins/flows/schedules.json")
            clear old interval; r = readScheduleFile(path)
            missing|ok → map, phase = serving; arm interval
            refused    → phase = unavailable(reason); no interval
stop():     clear interval; phase = starting
```

No data model change, so no `data-model.md`. The [spec's DELTA](spec.md#delta-and-verification) is the verification, so there is no separate quickstart.

## Slices

- **Slice 1 (this plan):** S1-FR-01 to S1-FR-09, T-1 to T-11.
- **Slice 2:** [requirements](spec.md#slice-2--one-owner-in-the-generation-slot-requirements-only) only. Its plan and tasks come after slice 1 is merged and running.
- **Later:** [Direction](spec.md#direction-after-slice-2). Message checking is slice 3.
