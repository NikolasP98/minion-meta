# Contract: `CronService.updateConfig`

This is a new method on `CronService` (`src/platform/cron/service.ts`). It is the only way a settings change reaches the scheduler after boot. It follows heartbeat's `updateConfig` (`src/infra/heartbeat-runner.ts:1419-1422`). Citations are to minion-ai `DEV` `0b263bff9e34`.

## Signature

```ts
updateConfig(next: { cronEnabled: boolean }): Promise<void>
```

The caller computes `cronEnabled` with `resolveCronEnabled(cfg)`, exported from `src/gateway/server-core/server-cron.ts`. It is the boot expression at `server-cron.ts:73`, `process.env.MINION_SKIP_CRON !== "1" && cfg.cron?.enabled !== false`, moved into a function that boot and the reload both call. Retention and the webhook come from the last applied cron settings (FR-06), so they are not passed in.

## Guarantees

1. **One instance.** The method changes the instance it is called on. It never builds, starts or stops another `CronService`.
2. **Synchronous flag.** Before the method returns, `state.deps.cronEnabled` holds the new value, and the "off" steps below are done. The returned promise is `start()`'s promise in the one case where "on" calls `start()`; it is resolved in every other case.
3. **After stop.** Once `stop()` has been called, the method returns a resolved promise and changes nothing: no flag, timer, read or write.
4. **No change.** When the new value equals the current one, the method does nothing.
5. **Turning off** (`true` to `false`), with no lock:
   - Clear the timer (`stopTimer`, `src/platform/cron/service/timer.ts:668`).
   - Reset `warnedDisabled` (`src/platform/cron/service/store.ts:479-482`).
6. **Turning on** (`false` to `true`), with no lock of its own:
   - `start()` not yet called: record the flag only. Boot's `start()` runs after admission and sees it.
   - `start()` called, boot recovery not yet run: call `start()` and return its promise. `start()` runs boot recovery once under the lock (`src/platform/cron/service/ops.ts:38-54`).
   - Boot recovery already run: clear the timer and arm a 0 ms tick through the callback `armTimer` uses (`timer.ts:178-182`). Read nothing and clear no marker. The tick re-reads the file (`timer.ts:214`), even when the copy in memory has no job with a next run time.
7. **File path fixed.** The method never changes `state.deps.storePath` or any other dependency.

## Scheduler changes this depends on

- **State** (`src/platform/cron/service/state.ts:91-100`): add `stopped?`, `startCalled?` and `bootRecoveryDone?` as optional booleans, read as `false` when absent. Two tests build the state by hand (`service.issue-13992-regression.test.ts:7-30`, `service.issue-17852-daily-skip.test.ts:22-45`) and must type-check unchanged.
- **Deps** (`CronServiceDeps`, `state.ts:34`): add optional `appliedCronConfig?: () => CronConfig | undefined` (FR-06).
- **`start()`** (`ops.ts:32-64`): set `startCalled` before taking the lock. Inside the lock, return at once when `bootRecoveryDone` or `stopped` is set. After recovery, set `bootRecoveryDone`, also when the catch-up stopped early.
- **`stop()`** (`ops.ts:66-68`): set `stopped`, then clear the timer.
- **`armTimer`** (`timer.ts:148-187`): also return when `stopped` is set. Move the `setTimeout` block (`timer.ts:178-182`) into a small `scheduleTick(state, delayMs)` that `armTimer` and the "on" path both call.
- **`onTimer` entry** (`timer.ts:189`): return when schedules are off or `stopped` is set, before the "already running" re-arm at `timer.ts:190-209`. No current path reaches it in either state; it is a backstop.
- **Claim** (`timer.ts:213-239`): after `ensureLoaded` returns (`timer.ts:214`) and before `findDueJobs`, return `[]` when schedules are off or `stopped` is set. There is no `await` between this check and the marking loop (`timer.ts:228-232`).
- **Catch-up** (`runMissedJobs`, `timer.ts:424-444`): before each `executeJob` in the loop at `timer.ts:440-442`, stop when schedules are off or `stopped` is set. `executeJob` keeps its marker in memory (`timer.ts:597`), so nothing is left on disk.
- **Retention** (`timer.ts:353`): `state.deps.appliedCronConfig ? state.deps.appliedCronConfig() : state.deps.cronConfig`.
- **Run loop and result step:** unchanged. Every claimed job yields one result (`timer.ts:259-294`), and the result step records them (`timer.ts:297-330`). Together with the claim check, this is rule R-1: no job is left with a running marker and no result.

## Gateway caller

The cron branch of `applyHotReload` (`src/gateway/server-core/server-reload-handlers.ts:117-131`) becomes:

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

The reload handlers import `resolveCronStorePath` (`src/platform/cron/store.ts:11-20`) and `resolveCronEnabled` (`server-cron.ts`). `nextState.cronState` stays the same object.

`buildGatewayCronService` (`server-cron.ts:66-328`) keeps `let appliedCron = params.cfg.cron`, passes `appliedCronConfig: () => appliedCron` to the scheduler, reads `appliedCron?.webhook` and `appliedCron?.webhookToken` in the finished-event handler (`server-cron.ts:226-227`), and returns `applyCronConfig: (next) => { appliedCron = next; }` on `GatewayCronState` in place of the unread `cronEnabled` field (`server-cron.ts:26`, `:327`).

## Gateway boot and shutdown

In `src/gateway/server.impl.ts`, right after the scheduler is built (`:1199-1204`):

```ts
resources.register({ component: "cron", phase: "stopping-admission", run: () => cron.stop() });
```

This is registered unconditionally, so shutdown stops the scheduler even when boot `start()` throws. `startOwnedCron` (`:1211-1244`) becomes an initializer that waits for admission and calls `cron.start()`, with `finalize: () => {}`. `OwnedCron`, `cronOwners`, `cronOwnershipSequence` and `stopOwnedCron` are deleted (FR-02).

## Out of contract

The method does not change the webhook URL and token or retention; they are read from the last applied cron settings when used (FR-06). It does not change the default agent or the session-store path; those stay boot values (spec, Out of scope). Isolated agent runs already read the current config (`server-cron.ts:75-79`).
