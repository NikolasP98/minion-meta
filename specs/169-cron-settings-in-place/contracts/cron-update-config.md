# Contract: `CronService.updateConfig`

This is a new method on `CronService` (`src/platform/cron/service.ts`). It is the only way a settings change reaches the scheduler after boot. It follows heartbeat's `updateConfig` (`src/infra/heartbeat-runner.ts:1419-1422`). Citations are to minion-ai `DEV` `0b263bff9e34`.

## Signature

```ts
updateConfig(next: { cronEnabled: boolean }): Promise<void>
```

The caller computes `cronEnabled` exactly as `buildGatewayCronService` does today: `process.env.MINION_SKIP_CRON !== "1" && cfg.cron?.enabled !== false` (`src/gateway/server-core/server-cron.ts:73`). Retention and the webhook are read at use (FR-06), so they are not passed in.

## Guarantees

1. **One instance.** The method changes the instance it is called on. It never builds, starts or stops another `CronService`.
2. **Synchronous flag.** Before the method returns, `state.deps.cronEnabled` holds the new value, and the "off" steps below are done. The returned promise settles when the "on" steps finish; it resolves at once in every other case.
3. **After stop.** Once `stop()` has been called, the method returns a resolved promise and changes nothing: no flag, timer, read or write.
4. **No change.** When the new value equals the current one, the method does nothing.
5. **Turning off** (`true` to `false`), with no lock:
   - Clear the timer (`stopTimer`).
   - Reset `warnedDisabled` (`src/platform/cron/service/store.ts:479-482`).
6. **Turning on** (`false` to `true`):
   - `start()` not yet called: record the flag only. Boot's `start()` runs after admission and sees it.
   - `start()` called, boot recovery not yet run: call `start()`, which runs boot recovery once under the lock (`src/platform/cron/service/ops.ts:38-54`).
   - Boot recovery already run: inside `locked(state, …)` (`src/platform/cron/service/locked.ts`), call `armTimer`. Read nothing and clear no marker. The first tick re-reads the file (`timer.ts:214`).
7. **File path fixed.** The method never changes `state.deps.storePath` or any other dependency.

## Scheduler changes this depends on

- **State** (`state.ts:91-100`): add `stopped`, `startCalled` and `bootRecoveryDone`, all `false` at creation.
- **`start()`** (`ops.ts:32-64`): set `startCalled` before taking the lock. Inside the lock, return at once when `bootRecoveryDone` or `stopped` is set. After recovery, set `bootRecoveryDone`.
- **`stop()`** (`ops.ts:66-68`): set `stopped`, then clear the timer.
- **`armTimer`** (`timer.ts:153-156`): also return when `stopped` is set.
- **`onTimer` entry** (`timer.ts:189`): return when schedules are off or `stopped` is set, before the "already running" re-arm at `timer.ts:201-208`.
- **Claim** (`timer.ts:213`): the first step inside the lock returns `[]` when schedules are off or `stopped` is set, before the file read and before any marker is written.
- **Run loop and result step:** unchanged. Every claimed job yields one result (`timer.ts:259-294`), and the result step records them (`timer.ts:297-330`). Together with the claim check, this is rule R-1: no job is left with a running marker and no result.

## Gateway caller

The cron branch of `applyHotReload` (`src/gateway/server-core/server-reload-handlers.ts:117-131`) becomes:

```ts
if (plan.restartCron) {
  const nextStorePath = resolveCronStorePath(nextConfig.cron?.store);
  if (nextStorePath !== state.cronState.storePath) {
    params.logReload.warn("cron.store changed; the schedule file path changes at the next gateway restart");
  }
  const cronEnabled = process.env.MINION_SKIP_CRON !== "1" && nextConfig.cron?.enabled !== false;
  void state.cronState.cron
    .updateConfig({ cronEnabled })
    .catch((err) => params.logCron.error(`settings update failed: ${String(err)}`));
}
```

`nextState.cronState` stays the same object. If boot and the reload should share the `cronEnabled` expression, export it from `server-cron.ts` as a one-line helper; otherwise inline it as above.

## Out of contract

The method does not change the webhook URL and token or retention; they are read from the current config when used (FR-06). It does not change the default agent or the session-store path; those stay boot values (spec, Out of scope). Isolated agent runs already read the current config (`server-cron.ts:75-79`).
