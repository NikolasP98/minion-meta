# Feature specification: Agent Builder schedules get one owner and stop losing schedules

**Feature branch** `NikolasP98/cordis-agent-builder-next` · **Created** 2026-12-12 · **Status** Draft for independent design and scope review · **Follows** [spec 162](../162-cordis-gateway-pilot/spec.md) (data methods, minion-ai #401/#402, switched on in production by #410) and [spec 169](../169-cron-settings-in-place/spec.md) (minion-ai #417)

All gateway citations are pinned to minion-ai `DEV` [`775811576a4`](https://github.com/NikolasP98/minion-ai/tree/775811576a46df3d946cde00bcd71e129c8dd086), the merge of #417. Paths are relative to that repository and use `file:line` or `file:first-last`. `scheduler.ts` means `extensions/flows/src/scheduler.ts`; `relay/index.ts` means `extensions/flows/src/relay/index.ts`. Hub citations are pinned to minion_hub `master` [`4c940acffc7`](https://github.com/NikolasP98/minion_hub/tree/4c940acffc7a12b50e117d4a478b587dee076df8).

## What a person sees

An admin activates a flow whose entry is a **Schedule** node in Hub's flow editor. Hub calls `flows.schedule.register` and the gateway fires that flow on its interval.

**Today.** The gateway keeps every activated schedule in one file, `schedules.json`. If that file cannot be read (cut short by a crash during a save, or edited by hand), the gateway starts with no schedules and says nothing. The next activation then saves a file that holds only the new flow. Every other activated scheduled flow on that gateway stops firing for good, while Hub still shows those flows as active. A save that fails for any other reason is also silent: Hub reports the activation as done, and the schedule disappears at the next restart.

**After slice 1** (with the new startup switch on):

- A save can no longer leave a file cut short. Each save writes a new file and then swaps it in.
- If the file cannot be read at boot, the gateway leaves it untouched and fires no schedule. Activating or deactivating a scheduled flow fails in Hub with *"Agent Builder schedules are unavailable. Repair the schedule file and restart the gateway."* The admin status for Agent Builder (`plugins.config.get`) shows the same state.
- A save that fails makes the Hub activation fail, and the gateway does not change the schedule it holds. Hub already rolls the activation back when the gateway refuses (see [AS-IS](#hub-callers)).
- A schedule fires at most once for each due time, including across a gateway restart and a failed save. If the gateway cannot record a due time, it skips that fire and tries again on the next check a minute later. It never fires the flow first and records afterwards.

Nothing else a person uses changes: the flow editor, the three `flows.schedule.*` methods and their permissions, the file format, the interval rules and the request that starts a scheduled run.

**Internal benefit.** Schedules get one owner for each gateway process, with the same Cordis generation slot that owns the data methods (`src/plugins/lifecycle/adapter.ts`). The owner holds the timer, the in-memory schedules and the three method targets. Shutdown and in-process restart close exactly that owner. Later slices can then hand schedules from one generation to the next, and add per-organisation schedules, without a second timer or a second writer.

## Terms

The **gateway** is the minion-ai Node process that serves RPC and sockets. **Hub** is its management app. **Agent Builder** is the bundled `flows` extension (`extensions/flows/index.ts:7-28`). A **schedule** is one entry `{ flowId, every, unit, atTime?, lastFired }` (`scheduler.ts:18-26`). The **schedule file** is `<stateDir>/plugins/flows/schedules.json` (`scheduler.ts:53-55`, `:176`). A **check** is one run of `tick` (`scheduler.ts:111-124`), every 60 s (`scheduler.ts:30`). **Firing** posts `{ flowId, prompt: "", eventPayload: { scheduled: true } }` to `${FLOWS_RUNNER_URL ?? "http://localhost:2025"}/flows/run-triggered` (`scheduler.ts:95-109`). A **claim** is the write of `lastFired = now` that marks a due time as taken. **Message checking** is the relay: the `message_intercept` hook, its 60 s sweep and re-pings (`relay/index.ts:215-269`, `:533-603`). A **generation** is one published value in a Cordis generation slot, with the synchronous disposers that release its resources (`adapter.ts:3-12`). An **in-process restart** is a gateway restart that shuts the server down and boots a new one in the same Node process (`src/cli/gateway-cli/run-loop.ts:163-191`).

## Decisions already made

- **9 December, owner.** Upstream `cordis@4.0.0-rc.15`, Agent Builder as the pilot, data methods first, the relay and schedules later ([spec 162, Alternatives](../162-cordis-gateway-pilot/spec.md#alternatives-considered)).
- **11 December, owner ("yes to all your picks").** Cron stays out of Cordis until cron moves into a plugin. The next Cordis work is Agent Builder: message checking and its own schedules ([spec 169, Decisions](../169-cron-settings-in-place/spec.md#decisions-already-made)). Spec 169's core cron scheduler is not part of this spec.
- **12 December, owner (this task).** Finish Agent Builder (message checking and schedules) after the gateway scheduler fix (#417, merged). Cordis stays behind the existing gateway-facing plugin API (`register(api)`, `registerGatewayMethod`, `registerService`). Crash handling and a minimal core are first-class requirements.
- **[Spec 162 direction](../162-cordis-gateway-pilot/plugin-direction.md#later-agent-builder-work).** Before any scheduler replacement: save the file atomically with writes in order, tell a missing file apart from an unreadable one, and never erase a bad file by treating it as new. The gateway scheduler is the one authority for due starts.

## Why schedules first, not message checking

The existing generation slot accepts only synchronous disposers and refuses an async one (`adapter.ts:3-6`, `:51-57`). The scheduler fits that slot unchanged. Its timer is cleared synchronously. Its RPC handlers answer within one event-loop turn (`scheduler.ts:128-169`). A check claims due times synchronously and then lets each fire run detached (`scheduler.ts:111-124`).

Message checking does not fit. Its hook awaits sends and polls for up to `screenWindowMs` (6 s by default) for a handoff to open before the AI may answer (`relay/index.ts:259-265`, `relay/types.ts:80-86`). It also starts detached re-pings and suggestion writes that keep using the database handle they captured (`relay/index.ts:418-467`, `:584-596`). Moving it needs call leases and a bounded drain that the adapter does not have, plus a rule for chats whose handoff state cannot be read ([direction](../162-cordis-gateway-pilot/plugin-direction.md#later-agent-builder-work)). That is new adapter capability, so it is not additive. It is slice 2 in [Direction](#direction-after-slice-1).

## AS-IS

### Startup

1. `startGatewayServer` reads `MINION_FLOWS_LIFECYCLE_PILOT` (`src/gateway/server.impl.ts:490-491`). When the switch is on, it starts the process owner of the data methods before loading plugins (`server.impl.ts:498-503`). It registers the owner's close as resource `flows-data-methods` in shutdown phase `durability` (`server.impl.ts:504-512`). After loading, it checks that the registry holds the owner's own three handlers (`server.impl.ts:524-526`, `src/plugins/lifecycle/flows-data-runtime.ts:205-214`). Production gateways run with that switch on (`deploy/swarm/stack.yml:14`, `:111`).
2. `loadGatewayPlugins` runs `flows.register(api)`: relay, reactions, data methods, then schedules (`extensions/flows/index.ts:16-26`). `installScheduler` registers `flows.schedule.register`, `.unregister` and `.list`, and a service `flows-scheduler` (`scheduler.ts:127-188`). The gateway copies the method table at boot (spec 162 AS-IS).
3. After the listener is up, the sidecars call `startPluginServices` (`src/gateway/server-core/server-startup.ts:387-401`). It starts each registered service in order. If one throws, it logs the error and leaves that service out of the stop list (`src/plugins/services.ts:49-60`). `flows-scheduler.start` points the store at `ctx.stateDir` (= `STATE_DIR`, `services.ts:26`), drops its in-memory copy, re-reads the file and arms a 60 s `setInterval` (`scheduler.ts:173-181`).

### Schedule state is a process global

`installScheduler` keeps `{ schedules, timer, loaded, storePath }` on `globalThis["__minion_flows_scheduler_state__"]` (`scheduler.ts:32-48`), so every bundled copy of the module shares one map and one timer. Before the service starts, the RPC handlers use `storePathDefault()`, which reads only `MINION_STATE_DIR` or `~/.minion` (`scheduler.ts:50-55`). The service later uses `STATE_DIR`, which also honours `OPENCLAW_STATE_DIR`, `CLAWDBOT_STATE_DIR` and legacy directories (`src/config/paths.ts:67-118`). When these differ, a registration accepted before the service starts goes to the other file. In production they match: `MINION_STATE_DIR` is not set and `/home/node/.minion` is mounted (`stack.yml:42-46`).

### Faults in the store

- **An unreadable file becomes "no schedules".** `load` catches every read or parse error and sets an empty map (`scheduler.ts:57-67`). The next `persist` overwrites the file (`scheduler.ts:69-76`). Registration persists on every call (`scheduler.ts:151`), and so does unregistering a schedule that exists (`scheduler.ts:160`).
- **A save is not atomic and its failure is hidden.** `persist` calls `writeFileSync` straight onto the file and ignores any error (`scheduler.ts:71-75`). `flows.schedule.register` still answers `{ ok: true }` (`scheduler.ts:152`).
- **A fire does not depend on its claim being saved.** `tick` sets `lastFired = now` in memory, starts `fire`, and saves after the loop (`scheduler.ts:116-123`). The request leaves the process only after the current turn, so a save that works is on disk first. A save that fails is ignored and the flow still fires. After a restart the old `lastFired` is read back and the same due time fires again.
- **There is no file shape check.** Any parsed JSON becomes a `Map` (`scheduler.ts:61-62`). A non-array file throws inside `parsed.map` and so also becomes "no schedules".

### Reload, shutdown and restart

- **Hot reload** never touches plugin services. `applyHotReload` handles hooks, heartbeat, cron, browser, Gmail and channels, then moves the live config pointer (`src/gateway/server-core/server-reload-handlers.ts:94-198`). The flows pilot applies only `fileWriteDir` and relay keys (`server-reload-handlers.ts:42-70`, `src/gateway/config-reload.ts:326-344`). Schedules have no config.
- **A loader cache miss** (for example `plugins.config.get` or `flows.nodes.list` after a config change) runs `register(api)` again on a new registry. `installScheduler` registers a second service object and new handler closures there. That service is never started, because only the boot registry's services start, and the boot method table keeps serving. The loader reuses a cached registry only when the process owner of the data methods is the same (`src/plugins/loader.ts:203-221`, `:618`).
- **Shutdown** runs phases `stopping-admission` → `draining` → `producers` → `durability` → `transports` (`src/gateway/server-core/server-owned-resources.ts:12-18`). `plugin-services` stops in `producers` with a 1 s budget (`src/gateway/server-core/server-close.ts:219-237`). A timeout there marks the shutdown unsafe for in-process restart (`server-owned-resources.ts:431`, `:821`). `flows-scheduler.stop` clears the timer (`scheduler.ts:183-187`).
- **In-process restart** happens only after a clean shutdown and when a fresh process cannot be spawned (`run-loop.ts:163-191`). `globalThis` survives it, so the old map, `loaded` flag and store path carry over until the new `start` re-reads the file.
- **Deploy and rollback** use Docker Swarm with `order: stop-first` for both update and rollback (`stack.yml:85-93`). The old container exits before the new one starts, so two gateway processes never share a state volume.
- **Crash.** No drain runs. `recordFatalCrash` now records `uncaughtException` and fatal rejections (`src/index.ts:91`, `src/cli/run-main.ts:94`, `src/infra/unhandled-rejections.ts:207`, `:216`). Swarm restarts after 10 s (`stack.yml:80-84`). On boot the scheduler reads the file again. Its first check is 60 s after the sidecars start, and an overdue schedule fires once, not once per missed interval (`scheduler.ts:84-93`).

### Ownership map

| Resource | Where | Scope | Owner today | Released by |
| --- | --- | --- | --- | --- |
| Schedule map, `loaded`, store path | `globalThis` key, `scheduler.ts:32-48` | per gateway process, keyed by `flowId`, no organisation | the module | never; survives in-process restart |
| 60 s check timer | `scheduler.ts:179-180` | per process | `flows-scheduler` service | `stop` (`scheduler.ts:183-187`) |
| Schedule file | `scheduler.ts:53-55`, `:69-76` | per state directory (one per gateway) | whichever handler or check saves last | no handle; synchronous writes |
| Fires in flight | detached `fetch`, `scheduler.ts:95-109`, `:120` | per due time | nobody | finish on their own |
| `flows.schedule.*` handlers | `scheduler.ts:128-169` | per registry; boot copy dispatched | registry | registry disposal |
| Relay state `{ db, droneHost, sweep }` | `globalThis` key, `relay/index.ts:48-66` | per process | the module | `stop` clears the sweep and drops `db` without closing it (`relay/index.ts:606-610`) |
| `relay.db` handle | opened in `start`, `relay/index.ts:524-528` | per state directory | `flows-relay` service | not closed |
| Relay sweep and re-pings | `relay/index.ts:533-603` | per process | `flows-relay` service | sweep cleared; detached sends keep running |
| `message_intercept` hook, screening wait | `relay/index.ts:215-269` | per inbound message, up to 6 s | registry and hook runner | hook-runner disposal (`server.impl.ts:529-536`) |
| Data methods, relay settings | `src/plugins/lifecycle/flows-data*.ts` | per process | Cordis slot owner (spec 162) | `flows-data-methods` close |
| Event trigger registry | `globalThis`, `src/flows/trigger-manager.ts:107-118` | per process | core, not Agent Builder | out of scope |

No Agent Builder schedule or relay state is owned per organisation. Every gateway (default and FACES in `stack.yml`) has its own state volume and so its own schedule file.

### Gates that already exist

- The slot's state machine refuses a second `replace` or `close` while one runs, and fences itself after uncertain cleanup (`adapter.ts:14-118`).
- `startFlowsDataOwner` refuses a second owner in one process and keeps an uncertain fence through in-process restart (`flows-data-runtime.ts:169-203`).
- The registry refuses the three data-method names from any other owner (`src/plugins/registry.ts:295-320`).
- The loader cache refuses a registry captured behind a different owner (`loader.ts:203-221`).
- A shutdown timeout forbids in-process restart (`server-close.ts:219-237`, `run-loop.ts:177-182`).

### Permission and execution identity

`flows.schedule.*` methods are in neither the read nor the write list, so `authorizeGatewayMethod` requires `operator.admin` (`src/gateway/server-core/server-methods.ts:279-393`). The `flows.` base-plan prefix keeps them open to organisations without the AI plan (`server-methods.ts:226-243`). A fire carries no organisation, user or token. The runner looks up the flow by `flowId` (`scheduler.ts:96-102`). The core trigger manager uses the same endpoint (`src/flows/trigger-manager.ts:282`).

### Hub callers

The flow editor's Activate calls `flows.schedule.register` with `{ flowId, every, unit, atTime }` and deactivate calls `flows.schedule.unregister` with `{ flowId }` (`src/routes/(app)/flow-editor/[id]/+page.svelte:74-112`). Hub sends the gateway call first and saves `active` only if that call succeeds. If the save fails, Hub reverts the gateway call (`src/lib/flows/flow-activation.ts:25-42`). The request rejects on a failed RPC response (`src/lib/services/gateway-rpc.ts:92-100`). A `{ ok: false }` payload inside a successful response counts as success. Hub lists the two methods as platform-admin methods (`src/lib/services/gateway/platform-admin-methods.ts:59-61`).

### Tests that pin today's behaviour

- `extensions/flows/src/scheduler.test.ts` covers only `isDue`.
- `src/gateway/server.flows-lifecycle.e2e.test.ts` boots a real gateway in a child process with a fake WhatsApp channel. It counts `flows-relay` and `flows-scheduler` starts through a `registerService` proxy (`server.flows-lifecycle.e2e.test.ts:58-86`, `:247-256`, child `src/gateway/test-support/flows-lifecycle-child.ts:13-20`). Spec 169 records that PR CI does not run `*.e2e.test.ts`.
- `src/plugins/lifecycle/{adapter,cordis-packed,flows-data,flows-config}.test.ts` cover the slot and the data owner.

## Requirements

### Slice 1 · One owner for schedules

**FR-01 · Switch and scope.** Add the startup switch `MINION_FLOWS_SCHEDULE_PILOT` (default off, read once at boot, ignored in the minimal test gateway, like `server.impl.ts:490-491`). It is separate from `MINION_FLOWS_LIFECYCLE_PILOT`, so schedules can be rolled back on their own. With the switch off, `installScheduler` and the file behave exactly as at `775811576a4`. The slice covers only the three `flows.schedule.*` methods, the check timer and the schedule file. The relay, reactions, data methods, event triggers and core cron do not change.

**FR-02 · Process owner at boot.** With the switch on, start one schedule owner before plugins load, next to the data owner. It resolves the store path once from `STATE_DIR` and reads the file before any request is served. It keeps its state under a `Symbol.for` key on `globalThis`, like `flows-data.ts:30-37`. A second owner in the same process is refused. Register its close as a shutdown resource in phase `durability` after `ws-requests`. After plugins load, check that the registry holds the owner's own three handlers. The registry refuses those three names from any other owner. The loader does not reuse a cached registry captured behind a different schedule owner.

**FR-03 · Read the file.**

| File state at boot | Owner state | Timer | Methods |
| --- | --- | --- | --- |
| missing (`ENOENT`) | serving, no schedules | armed by the service | as today |
| JSON array whose entries all have a non-empty string `flowId`, a finite number `every`, `unit` in `minutes`/`hours`/`days`, a finite number `lastFired`, an optional string `atTime`, and no repeated `flowId` | serving | armed by the service | as today |
| anything else: read error other than `ENOENT`, bad JSON, wrong shape, a bad entry | unavailable | never armed | `UNAVAILABLE` |

The owner never writes, renames, moves or deletes a file it could not read. Its reason text names the problem class only, never a path.

**FR-04 · Save atomically, then commit.** Every save writes the whole list in the current format (a JSON array of schedules, same fields) to a new temporary file in the same directory. It flushes that file and renames it over the schedule file, all synchronously in one event-loop turn. Synchronous writes keep saves in order on the gateway's single thread. They also keep every owner step synchronous, as the slot requires. If any step fails, the owner removes the temporary file (best effort) and leaves its in-memory map unchanged. Only a save that succeeds updates memory.

**FR-05 · The three methods.** Each method keeps its name, its parameters and its successful payload.

- `flows.schedule.register`: missing `flowId`, `every` or `unit` keeps today's `respond(true, { ok: false, reply: "schedule.register: missing flowId/every/unit" })` (`scheduler.ts:135-138`). Otherwise build the next map with today's `lastFired` rule (`scheduler.ts:147-149`), save it (FR-04) and answer `{ ok: true }`. If the save fails, answer with a failed RPC response, code `UNAVAILABLE`, *"Agent Builder could not save the schedule."*
- `flows.schedule.unregister`: no `flowId`, or an unknown one, answers `{ ok: true }` with no save, as today. A known one is saved without that entry; a failed save is `UNAVAILABLE` and the entry stays.
- `flows.schedule.list`: `{ schedules }` from memory, as today.
- While the owner is unavailable or closed, all three answer `UNAVAILABLE` with the owner's reason (*"Agent Builder schedules are unavailable. Repair the schedule file and restart the gateway."*, or *"Agent Builder schedules are stopped."* during shutdown).

**FR-06 · Claim before fire.** A check finds the due schedules with today's `isDue` (`scheduler.ts:84-93`). It builds the next map with `lastFired = now` for each one and saves it (FR-04). Only after the save succeeds does it commit the map and start each fire, with today's `fire` unchanged. If the save fails, the check commits nothing, fires nothing and marks the owner *degraded*. The next check tries again. A later check that saves clears the degraded state. A failed fire is logged as today and is not retried: delivery stays at most once for each due time.

**FR-07 · Timer in the generation.** The owner publishes generations in the existing slot (`adapter.ts`), unchanged. Each generation holds the three method targets, and an armed generation also owns the check interval, whose disposer is `clearInterval`. The `flows-scheduler` service stays registered under the same id. Its `start` asks the current owner to arm, and its `stop` asks the owner to disarm. The service looks the owner up at call time and never captures it, so a cached or rebuilt registry reaches the current owner. Arming twice is a no-op. Disarming replaces the armed generation with one that has no timer. Close retires the active generation and leaves the methods `UNAVAILABLE`. The first check happens 60 s after arming, as today. The legacy `globalThis` scheduler state is never created while the switch is on.

**FR-08 · Status.** Extend the admin-only `plugins.config.get` answer for `flows` (`src/gateway/server-methods/plugins.ts:117-135`) with `schedules: { state: "serving" | "degraded" | "unavailable" | "stopped", count?: number, reason?: string }`. The reason never includes a path. `PluginRecord.status` does not change.

**FR-09 · Identity and permission unchanged.** Firing keeps today's URL, environment lookup and body, and adds no organisation, user or credential. Method permission stays with `authorizeGatewayMethod` at dispatch: `operator.admin` plus the base-plan prefix. The owner adds no permission check of its own and removes none.

**FR-10 · Old path for callers outside the slice.**

| Caller | Switch off | Switch on |
| --- | --- | --- |
| Hub Activate / deactivate | unchanged | same names and payloads; a failed save or unavailable owner now rejects, and Hub rolls the activation back |
| Hub or tools calling `flows.schedule.list` | unchanged | unchanged while serving |
| Runner `/flows/run-triggered` | unchanged | same request; never sent for a due time whose claim was not saved |
| Event triggers (`flows.trigger.*`, `src/flows/trigger-manager.ts`) | unchanged | unchanged |
| Relay, reactions, data methods | unchanged | unchanged |
| A loader cache miss | registers unused copies, as today | attaches the owner's targets again; no second timer, no new owner |
| Schedule file written by the other mode | read as today | same format, read in both directions |

### Ownership transition: no duplicate, no loss

The gateway runs JavaScript on one thread. A check, a method call, `arm`, `disarm` and `close` are each synchronous from start to finish (FR-04, FR-06, FR-07), so none can interleave with another. Every handoff point is one of:

1. **Deploy, rollback or switch flip.** Swarm stops the old container before it starts the new one (`stack.yml:85-93`). One process writes the file at a time. A legacy save cut short by a crash makes a file the new owner refuses (FR-03) instead of reading as "no schedules".
2. **Shutdown and in-process restart.** Request admission stops before `producers`. The service `stop` disarms in `producers`, and the owner closes in `durability`. When a check ran before the close, its claims are on disk. When it did not run, nothing was claimed, and the next boot's first check fires every schedule that is still due, once. The next owner starts only after the previous one is closed (FR-02). A shutdown timeout already forbids in-process restart.
3. **Fires in flight across a handoff.** Each one started after its claim was saved (FR-06). No later generation finds that due time due again, so it cannot fire twice. The request has already been handed to the runtime, so a handoff does not cancel or drop it. Whether the runner accepted it is unknown, as today.
4. **Crash.** A crash before a claim is saved fires nothing. The due time stays due and fires once after the restart. A crash after the save and before the request leaves the process loses that one due time. This at-most-once window exists today. Closing it needs a durable admission receipt from the runner (Direction).
5. **A save that fails.** It changes neither memory nor the file and fires nothing. The due time fires on a later check that saves, so it is late but not lost. A registration whose save fails is rejected, so Hub never shows a schedule the gateway does not hold.

### Failure, restart and rollback

| Event | Behaviour | Recovery |
| --- | --- | --- |
| File unreadable at boot | owner unavailable; file untouched; methods `UNAVAILABLE`; status reason | operator repairs or removes the file, then restarts the gateway; no automatic re-read |
| Save fails on a method call | call rejected `UNAVAILABLE`; memory and file unchanged | caller retries |
| Save fails during a check | no fire; state `degraded` | next check that saves |
| Service `start` throws | `startPluginServices` logs it; timer not armed; status stays serving with no timer | restart; same as any plugin service failure today |
| Shutdown | disarm, then close; methods `UNAVAILABLE` | next boot |
| Process crash | no drain; fatal record written | Swarm restart; boot reads the file |
| Switch turned off | legacy path at next restart, same file | none; if the owner had refused the file, repair the file before switching off, because the legacy path would erase it on its next save |

### Success criteria

- **SC-1.** With an unreadable schedule file, Activate fails in Hub and the file is byte-for-byte unchanged after any number of method calls and checks.
- **SC-2.** For each due time, the fake runner receives at most one request, across 100 arm/disarm cycles, a shutdown and restart at the due minute, and injected save failures. A due time missed only because of a save failure arrives on the next check that saves.
- **SC-3.** With the switch on, the process has exactly one check interval while armed and none after shutdown. The legacy scheduler state never appears.
- **SC-4.** With the switch off, every existing test passes unchanged and the file is written exactly as at `775811576a4`.
- **SC-5.** A caller without `operator.admin` is refused the three methods with the same error as today, in both modes.

## DELTA and verification

All tests use temporary state directories, made-up flow ids (`flow-a`, `flow-b`), a fake runner on loopback (`FLOWS_RUNNER_URL`) and no production host, Hub database or real channel. **Fails first** means the test is committed and observed failing on `775811576a4` before any fix. **New** means the test covers a new module, which has no `DEV` behaviour to fail against.

| Test | Proves | Entry point and fixture | On `775811576a4` |
| --- | --- | --- | --- |
| T-1 | FR-03, SC-1 | e2e child gateway with `MINION_FLOWS_SCHEDULE_PILOT=1` and a schedule file holding `[{` ; call `flows.schedule.register` for `flow-b` as admin | **Fails first:** the switch is ignored, the call answers `{ ok: true }` and the file is overwritten |
| T-2 | FR-04, FR-05 | e2e child gateway with an injected save failure through a new `flowsScheduleLifecycle.writeFile` start option (pattern of `flowsDataLifecycle`, `server.impl.ts:220`); register `flow-a`, then `flows.schedule.list` | **Fails first:** answers `{ ok: true }` even though the save failed |
| T-3 | FR-07, SC-3 | e2e child gateway, switch on: `state` reports the legacy `__minion_flows_scheduler_state__` as absent, one owner, `flows-scheduler` started once; after `stop`, owner `stopped` | **Fails first:** legacy state present, no owner |
| T-4 | FR-06, SC-2 | unit, `src/plugins/lifecycle/flows-schedules.test.ts`, fake timers and a counting fake `fire`: due at minute 1; save fails at minute 1, succeeds at minute 2; then 100 arm/disarm cycles | **New**; the same steps on the legacy path fire at minute 1 despite the failed save |
| T-5 | transition 2, SC-2 | unit: owner A arms and fires at the due minute; close; owner B starts from the same file and arms; advance to B's first check | **New**; B does not refire that due time and fires the next one once |
| T-6 | FR-02 | unit: second owner refused; after close a new owner starts; registry refuses `flows.schedule.register` from another plugin; loader cache miss reuses no registry from a different owner | **New** |
| T-7 | FR-03, FR-04 | extensions lane, `extensions/flows/src/scheduler.test.ts`: missing vs unreadable vs bad-shape vs duplicate file; atomic save leaves the old file intact when the rename is made to fail; the owner's output parses through the legacy `load` | **New** (store functions) |
| T-8 | FR-08 | `src/gateway/server-methods/plugins.test.ts`: `schedules` state and redacted reason for admin | **New** |
| T-9 | FR-09, SC-5 | e2e: an `operator.read` caller is refused `flows.schedule.register` with `missing scope: operator.admin`, switch on and off; fake runner sees today's exact body | passes before and after (guard) |
| T-10 | FR-01, FR-10, SC-4 | existing suites unchanged: `scheduler.test.ts`, `server.flows-lifecycle.e2e.test.ts` with the switch off, `src/plugins/lifecycle/*.test.ts` | passes before and after (guard) |

Slice 1 is accepted on T-1 to T-10, both review axes (standards and spec), and the gateway gates in the [plan](plan.md). The tag is `data`, because the slice changes how the schedule file is written. The owner approves this spec before code and merges it.

## Direction after slice 1

Each item gets its own spec or revision. None is a gate for slice 1.

- **Slice 2 · Message checking.** Give the relay one owner. Close `relay.db` at stop and join the detached re-pings and suggestion writes before closing it. Add call leases and a bounded drain (at most the current 6 s screening window) to the adapter, or keep the relay outside the slot. Never let an active human chat fall through to AI during a handoff ([direction](../162-cordis-gateway-pilot/plugin-direction.md#later-agent-builder-work)).
- **Schedule handoff without restart.** Replace the armed schedule generation in place once there is a reason to (an artifact or config change). Slice 1 already makes that a synchronous replace.
- **Durable due occurrences and per-organisation schedules.** Store schedules with the Hub flow's `tenant_id`, reserve each `(org, flow, schedule, dueOccurrence)` once, and add a runner admission receipt that can be looked up after an uncertain answer. That closes transition 4 and lets one organisation reload alone.
- **Legacy removal.** Delete the switch and the `globalThis` scheduler after a separately approved rollout with verified recovery.

## Assumptions

- Production schedule files were written by the legacy code, so they already pass FR-03. This is unverified, because this spec uses no production access. The rollout plan must include a read-only check of each gateway's file before the switch is turned on.
- One gateway process owns each state volume (`stop-first`). A deployment that ran two processes on one volume would need the occurrence reservation from Direction.

## Owner decisions, with recommended defaults

| # | Decision | Recommended default |
| --- | --- | --- |
| D-1 | Start with schedules (this spec) or with message checking | **Schedules.** They fit the existing synchronous slot. Message checking needs leases and a drain first |
| D-2 | A separate switch `MINION_FLOWS_SCHEDULE_PILOT`, or reuse `MINION_FLOWS_LIFECYCLE_PILOT` (already on in production) | **Separate switch, default off.** Schedules can then be rolled back alone |
| D-3 | Fix the legacy path's store too, as the spec 162 direction asked, or leave legacy unchanged | **Leave legacy unchanged** while it is the rollback path, and delete it with the switch. Changing it would leave no known-good path to return to |
| D-4 | After a file is refused, recover by restart only, or also by an admin "re-read" method | **Restart only.** No new method or permission surface in slice 1 |
| D-5 | A file with one bad or repeated entry: refuse the whole file, or skip the bad entries | **Refuse the whole file.** Skipping would drop schedules on the next save |
