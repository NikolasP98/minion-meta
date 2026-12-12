# Contract: `CronService.updateConfig` and the code changes of slice 1

This file is the one place that lists the line-level changes. `updateConfig` is a new method on `CronService` (`src/platform/cron/service.ts`) and the only way a settings change reaches the scheduler after boot. It follows heartbeat's `updateConfig` (`src/infra/heartbeat-runner.ts:1419-1422`). Citations are to minion-ai `DEV` `0b263bff9e34`.

## Signature

```ts
updateConfig(next: { cronEnabled: boolean }): Promise<void>
```

The caller computes `cronEnabled` with `resolveCronEnabled(cfg)`, exported from `src/gateway/server-core/server-cron.ts`. It is the boot expression at `server-cron.ts:73`, `process.env.MINION_SKIP_CRON !== "1" && cfg.cron?.enabled !== false`, moved into a function that boot and the reload both call.

## Guarantees

1. **One instance.** The method changes the instance it is called on. It never builds, starts or stops another `CronService`.
2. **Synchronous flag.** Before the method returns, `state.deps.cronEnabled` holds the new value, and the "off" steps are done. The returned promise is `start()`'s promise in the one case where "on" calls `start()`; it is resolved in every other case.
3. **After stop.** Once `stop()` has been called, the method returns a resolved promise and changes nothing: no flag, timer, read or write.
4. **No change.** When the new value equals the current one, the method does nothing.
5. **Turning off** (`true` to `false`), with no lock: `stopTimer` (`src/platform/cron/service/timer.ts:668`), then reset `warnedDisabled` (`src/platform/cron/service/store.ts:479-482`).
6. **Turning on** (`false` to `true`), with no lock of its own:
   - `start()` not yet called: record the flag only.
   - `start()` called, boot recovery not yet run: call `start()` and return its promise.
   - Boot recovery already run: call `armTimer(state)`. Read nothing and clear no marker.
7. **File path fixed.** The method never changes `state.deps.storePath` or any other dependency.

## Scheduler changes (`src/platform/cron/`)

- **`service/state.ts`**: add optional `stopped?`, `startCalled?` and `bootRecoveryDone?` to `CronServiceState` (`:91-100`), read as `false` when absent, so the hand-built states in `service.issue-13992-regression.test.ts:7-30` and `service.issue-17852-daily-skip.test.ts:22-45` type-check unchanged. Add optional `appliedCronConfig?: () => CronConfig | undefined` to `CronServiceDeps` (`:34`).
- **`service/ops.ts` `start()`** (`:32-64`): set `startCalled` before taking the lock. Inside the lock, return at once when `bootRecoveryDone` or `stopped` is set. Keep the "disabled" return (`:34-37`). After the catch-up, skip `recomputeNextRuns` (`:52`) when `stopped` is set, but still `persist` (`:53`); then `armTimer` and set `bootRecoveryDone`, also when the catch-up stopped early.
- **`service/ops.ts` `stop()`** (`:66-68`): set `stopped`, then clear the timer.
- **`service/ops.ts`**: add `updateConfig` per the guarantees; expose it on `CronService` in `service.ts`.
- **`service/timer.ts` `armTimer`** (`:148-187`): also return when `stopped` is set (beside the check at `:153`).
- **Claim** (`timer.ts:213-239`): after `await ensureLoaded(...)` (`:214`) and before `findDueJobs`, return `[]` when schedules are off or `stopped` is set. No `await` between this check and the marking loop (`:228-232`).
- **Catch-up** (`runMissedJobs`, `timer.ts:424-444`): before each `executeJob` in the loop at `:440-442`, stop when schedules are off or `stopped` is set.
- **Retention** (`timer.ts:353`): `state.deps.appliedCronConfig ? state.deps.appliedCronConfig() : state.deps.cronConfig`.
- **Unchanged:** `onTimer`'s entry and running branch (`:189-209`), the run loop (`:243-295`) and the result step (`:297-330`). Every claimed job yields one result, and the result step records them. With the claim check, this is rule R-1.

## Gateway changes (`src/gateway/`)

**`server-core/server-cron.ts`**
- Export `resolveCronEnabled(cfg)` and use it at `:73`.
- Keep `let appliedCron = params.cfg.cron`. Pass `appliedCronConfig: () => appliedCron` to `CronService` (`:128-133`). Read `appliedCron?.webhook` and `appliedCron?.webhookToken` in the finished-event handler (`:226-227`).
- In `GatewayCronState` (`:23-27`) and the return value (`:327`), replace the unread `cronEnabled` with `applyCronConfig: (next) => { appliedCron = next; }`.

**`server-core/server-reload-handlers.ts`**: the cron branch (`:117-131`) becomes:

```ts
if (plan.restartCron) {
  if (resolveCronStorePath(nextConfig.cron?.store) !== state.cronState.storePath) {
    params.logReload.warn("cron.store changed; the schedule file path changes at the next gateway restart");
  }
  state.cronState.applyCronConfig(nextConfig.cron);
  void state.cronState.cron
    .updateConfig({ cronEnabled: resolveCronEnabled(nextConfig) })
    .catch((err) => params.logCron.error(`settings update failed: ${String(err)}`));
}
```

Import `resolveCronStorePath` from `../../platform/cron/store.js` and `resolveCronEnabled` beside the `GatewayCronState` type import. Delete the `stopCron` and `startCron` parameters (`:88-89`) and the `buildGatewayCronService` import (`:31`). `nextState.cronState` stays the same object.

**`server.impl.ts`**
- Make the scheduler bindings `const`: `cronState` (`:1199`) and `{ cron, storePath: cronStorePath }` (`:1204`).
- Right after them, register the stop unconditionally:
  ```ts
  resources.register({ component: "cron", phase: "stopping-admission", run: () => cron.stop() });
  ```
- Reduce `startOwnedCron` (`:1211-1244`) to an initializer that waits for admission and calls `cron.start()`, with `finalize: () => {}`.
- Delete: the `OwnedCron` type and `cronOwners` (`:1205-1209`, `:1231`); `cronOwnershipSequence` (`:1210`); the `started`/`stopRequested`/`stopped` bookkeeping (`:1212-1230`); `stopOwnedCron` (`:1245-1252`); the `stopCron`/`startCron` reload arguments (`:1860-1862`); and the three cron assignments in `setState` (`:1847-1849`), which would only reassign the same object.
- Change the comment on the request getters (`:1531`) to say the scheduler and path are fixed for the process.

## Out of contract

The method does not change the webhook URL and token or retention; they are read from the last applied cron settings when used (FR-06). It does not change the default agent or the session-store path; those stay boot values. Isolated agent runs already read the current config (`server-cron.ts:75-79`).
