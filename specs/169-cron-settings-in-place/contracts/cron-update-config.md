# Contract: `CronService.updateConfig`

This is a new method on `CronService` (`src/platform/cron/service.ts`). It is the only way a settings change reaches the scheduler after boot. Citations are to minion-ai `DEV` `0b263bff9e34`.

## Signature

```ts
updateConfig(next: { cronEnabled: boolean; cronConfig?: CronConfig }): Promise<void>
```

The caller computes `cronEnabled` exactly as `buildGatewayCronService` does today: `process.env.MINION_SKIP_CRON !== "1" && cfg.cron?.enabled !== false` (`src/gateway/server-core/server-cron.ts:73`).

## Guarantees

1. **One instance.** The method changes the instance it is called on. It never builds, starts or stops another `CronService`.
2. **Ordered.** The method runs inside `locked(state, …)` (`src/platform/cron/service/locked.ts:11-22`). It waits behind any tick lock section, mutation or manual run already queued. Calls apply in the order they were made, so the last call wins.
3. **File path fixed.** The method never changes `state.deps.storePath`. A `cron.store` change is not passed to it (see FR-07 in the spec).
4. **After stop.** Once `stop()` has been called, the method returns without arming a timer, reading the file or writing it.
5. **Turning off** (`cronEnabled` goes from `true` to `false`):
   - Clear the timer.
   - Start no new scheduled run from then on. A run already started finishes and records its result.
   - A job claimed in the current tick but not yet started has its running marker cleared when the tick records results, and keeps its next run time.
6. **Turning on** (`cronEnabled` goes from `false` to `true`):
   - If boot recovery has not run in this process, run it once (today's `start()` body after its enabled check, `src/platform/cron/service/ops.ts:38-62`) and record that it ran.
   - Otherwise, re-read the file with `forceReload`, recompute next run times with the maintenance recompute, and arm the timer. Clear no markers.
7. **No change to `cronEnabled`.** Store `cronConfig`. Do not touch the timer or the file.
8. **Errors.** If re-reading the file fails while turning on, the method rejects. The enabled flag and `cronConfig` are already updated when that happens, but no timer is armed. Schedules stay off until the next settings change or a gateway restart, and the reload logs the rejection. Arming from the copy in memory instead would feed the unreadable-file retry loop the spec lists under "Not covered".

## Scheduler behaviour this depends on

- `onTimer` returns at entry when `state.deps.cronEnabled` is `false`. This covers the timer set without `armTimer` at `timer.ts:201-208`.
- The run loop in `onTimer` (`timer.ts:243`) checks `state.deps.cronEnabled` before it starts each claimed job.
- `armTimer` keeps its existing check at `timer.ts:153-156`.
- `start()` records that boot recovery ran whenever it gets past its enabled check.

## Gateway caller

The cron branch of `applyHotReload` (`src/gateway/server-core/server-reload-handlers.ts:117-131`) does this:

```ts
if (plan.restartCron) {
  void state.cronState.cron
    .updateConfig(resolveCronLiveSettings(nextConfig))
    .catch((err) => params.logCron.error(`settings update failed: ${String(err)}`));
}
```

`resolveCronLiveSettings` is a small exported helper in `server-cron.ts`. It returns `{ cronEnabled, cronConfig }` by the same rule that boot uses. `nextState.cronState` stays the same object.

## Out of contract

The method does not change the webhook URL and token, the default agent or the session-store path. Those are read from the current config when they are used (FR-06). Isolated agent runs already work that way (`server-cron.ts:75-79`).
