# Implementation plan: Agent Builder schedules, slice 1 (fail-closed store, claim before dispatch)

**Branch** `NikolasP98/cordis-agent-builder-next` (minion-meta, spec only) · **Date** 2026-12-12 (pass 3) · **Spec** [spec.md](spec.md) · **Gateway pin** minion-ai `DEV` `775811576a4`

## Summary

Harden Agent Builder's schedule store on the path that runs today, with no switch. One validator and one truth table serve `register` and boot. The store reads a regular file only and refuses anything else without changing it. Every save is a synchronous exclusive-temp write with `fchmod`, a complete write, file `fsync`, rename and directory `fsync`, with every descriptor closed, and memory changes only after the rename. Start publishes readiness only after the read and the arm both succeed. An uncertain save fences the store until the next boot. A check saves its claims before it dispatches, and a dispatch does not follow redirects. An installed preflight runs from source. Slice 1 is one minion-ai PR to `DEV`; its rollout also needs the separate R-1 release receipt. Slice 2 is planned after slice 1 ships.

## Technical context

- **Language and runtime:** TypeScript, Node 22+ (minion-ai gateway, pnpm workspace; image `node:22-bookworm`).
- **Extension source**
  - New `extensions/flows/src/schedule-store.ts` uses erasable TypeScript and `node:` built-ins. `readScheduleFile(path, fs?)` performs the `lstat` classification and shared entry validation. `classifyRegister(params)` uses the same field rules. `writeScheduleFile(path, list, fs?)` returns `saved | refused | uncertain`. A narrow test seam wraps only the file operations used by the store.
  - `extensions/flows/src/scheduler.ts` gives `installScheduler(api, deps?)` an optional `{ fs, setInterval, clearInterval }` test seam. Keep boot identity in the existing shared state using the actual service context passed to `start` and `stop`. `tick` saves before it calls `fire`. `fire(deps: { logger, runnerUrl }, flowId)` makes one fetch invocation with `redirect: "manual"`. Remove the fallback path from schedule reads and writes.
  - New `extensions/flows/scripts/check-schedule-file.ts` imports `readScheduleFile` from `../src/schedule-store.ts`. Use the exact candidate-image command in [S1-FR-09](spec.md#s1-fr-09--installed-preflight) and the extracted archive command in the exact-head gates. It exits `0` (missing or valid), `2` (refused), `64` (usage) or `1` (internal).
- **Test support touched:** `src/gateway/test-support/flows-lifecycle-child.ts` and `src/gateway/server.flows-lifecycle.e2e.test.ts` (the spec's fixture), new `src/gateway/test-support/legacy-schedule-reader.ts` (frozen logic from `scheduler.ts:57-67` at `775811576a4`), and a focused case in `src/gateway/server-core/server-methods.test.ts`.
- **Not touched:** core `src/` outside test support, `adapter.ts`, `flows-data*.ts`, `src/infra/json-files.ts`, the relay, reactions, data nodes, `src/flows/trigger-manager.ts`, `src/platform/cron/`, `deploy/` (R-1 is a separate release task), Hub, the runner.
- **Storage:** same file, same format, no migration. The mode is applied exactly; ownership is the effective UID.
- **Testing lanes** (the spec's [exact-head gates](spec.md#exact-head-gates-slice-1-implementation-pr) list the commands):
  - Ext: `extensions/flows/src/schedule-store.test.ts`, `extensions/flows/src/scheduler.test.ts`;
  - GW: `src/gateway/server-core/server-methods.test.ts`;
  - Unit guard: `src/plugins/lifecycle/`;
  - E2E (not run by PR CI): `src/gateway/server.flows-lifecycle.e2e.test.ts`;
  - packed preflight from a `pnpm pack` tarball.
  Never run root `pnpm test` on the development machine.
- **Scale:** schedules per gateway are few; production counts are unmeasured.

## Constitution check

| Principle | Status |
| --- | --- |
| I. Spec before code | Spec, plan and tasks first. This PR contains no code |
| II. AS-IS, TO-BE, DELTA with evidence | AS-IS pinned to `775811576a4`. The DELTA lists the failing baseline cases, guards and implementation-only tests |
| III. Slice-scoped delivery | Slice 1 is one minion-ai PR to `DEV`. R-1 is a separate release task; slice 2 is a later PR with its own plan |
| IV. Required build steps | No UI, route or Hub string. The new texts are gateway RPC messages like `flows-data-runtime.ts:51-53`. RBAC unchanged |
| V. Security and data gates | Tagged `data`. Item 130 approves starting after spec merge. The implementation PR requires owner merge. Rollout requires the preflight and separate R-1 receipt |

No violations.

## Design

### Store states

```text
starting     before a successful start, and after stop (a fence survives stop)
serving      read and arm both succeeded; last save (if any) saved
degraded     last check's claim save was refused; methods still serve
unavailable  refused file at start, or an uncertain save (fence, held for this boot)
```

### Save

```text
writeScheduleFile(path, list):
  before rename:
    create missing containing directories
    lstat destination and check type and UID, or classify missing
    open temp with "wx" and mode 0600; mark as created only after open succeeds
    try:
      write until the full buffer is written or there is no progress
      fchmod to destination permission bits or 0600
      fsync file
    finally:
      attempt to close the acquired file descriptor once
    rename temp to destination
  on pre-rename error:
    unlink only a temp this transaction created
    surface cleanup failure without replacing the primary outcome
    return refused
  after rename:
    open containing directory
    try: fsync directory
    finally: attempt to close the acquired directory descriptor once
    any open, sync or close failure → uncertain
  return saved
```

### Method

```text
if phase not in (serving, degraded): UNAVAILABLE(reason)
register: apply S1-FR-01 in order and clone the changed entry in a copied map
unregister: return success for absent, non-string or unknown flowId
            otherwise remove the entry in a copied map
list: return committed entries
w = writeScheduleFile(path, values(next))
  saved     → map = next; respond ok
  refused   → UNAVAILABLE "could not save"            (map unchanged)
  uncertain → map = next; fence current context; UNAVAILABLE "outcome unknown"
```

### Check

```text
if phase not in (serving, degraded): return
now = Date.now(); due = [s in map if isDue(s, now)]
if due is empty: return
next = copy(map) with cloned due entries, lastFired = now
w = writeScheduleFile(path, values(next))
  saved     → map = next; phase = serving; for s in due: void fire(deps, s.flowId)
  refused   → phase = degraded
  uncertain → map = next; fence current context
```

### Service

```text
start(ctx):
  if ctx was attempted: return
  remember ctx in a WeakSet, including through stop or failed start
  resolve path and read into a local result
  refused → publish unavailable(reason) without arming
  obtain a provisional interval handle and log startup
  setup throws → clear the provisional handle if acquired; rethrow
  publish { map, path, phase: serving, interval: handle, context: ctx, fence: none } together
stop(ctx):
  if context != ctx or interval is absent: return
  clear the interval and drop its handle
  phase = fence ? unavailable : starting
```

No data model change, so no `data-model.md`. The [spec's DELTA](spec.md#delta-and-verification) is the verification, so there is no separate quickstart.

## Slices

- **Slice 1 (this plan):** S1-FR-01 to S1-FR-09, T-1 to T-14.
- **R-1:** a separately authorized release task (controller, slot and Swarm floor, rehearsal). Not in this plan.
- **Slice 2:** [requirements](spec.md#slice-2--one-owner-in-the-generation-slot-requirements-only) only. Its plan and tasks come after slice 1 is merged and running.
- **Later:** [Direction](spec.md#direction-after-slice-2). Message checking is slice 3.
