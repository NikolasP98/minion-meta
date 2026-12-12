# Feature specification: Agent Builder schedules get a fail-closed store, then one owner

**Feature branch** `NikolasP98/cordis-agent-builder-next` · **Created** 2026-12-12 · **Revised** 2026-12-12 (pass 2, after the independent review of `f85fd2f8`) · **Status** Draft for re-review · **Follows** [spec 162](../162-cordis-gateway-pilot/spec.md) (data methods, minion-ai #401/#402, switched on in production by #410) and [spec 169](../169-cron-settings-in-place/spec.md) (minion-ai #417)

All gateway citations are pinned to minion-ai `DEV` [`775811576a4`](https://github.com/NikolasP98/minion-ai/tree/775811576a46df3d946cde00bcd71e129c8dd086), the merge of #417. Paths are relative to that repository and use `file:line` or `file:first-last`. `scheduler.ts` means `extensions/flows/src/scheduler.ts`; `relay/index.ts` means `extensions/flows/src/relay/index.ts`. Hub citations are pinned to minion_hub `master` [`4c940acffc7`](https://github.com/NikolasP98/minion_hub/tree/4c940acffc7a12b50e117d4a478b587dee076df8). The runner is `langgraph-server/` in minion-meta at `f85fd2f8`.

The work is split in two. **Slice 1** hardens the schedule store and the check on the path that exists today, with no switch. Its image becomes the rollback floor. **Slice 2** moves ownership into the Cordis generation slot behind a switch that changes ownership only. Implementation detail in this spec is limited to slice 1. Slice 2 is stated as requirements and outcomes, and gets its own plan after slice 1 ships.

## What a person sees

An admin activates a flow whose entry is a **Schedule** node in Hub's flow editor. Hub calls `flows.schedule.register` and the gateway fires that flow on its interval.

**Today.** The gateway keeps every activated schedule in one file, `schedules.json`. If that file cannot be read (cut short by a crash during a save, or edited by hand), the gateway starts with no schedules and says nothing. The next activation saves a file that holds only the new flow, and every other scheduled flow on that gateway stops firing while Hub still shows it active. A save that fails for any other reason is also silent: Hub reports the activation as done, and the schedule disappears at the next restart. The gateway also saves values it cannot use, for example `unit: "weeks"`, and quietly treats them as days.

**After slice 1** (no switch; every gateway that runs the new image):

- If the file cannot be read at boot, or is not a plain file, the gateway leaves it untouched and fires no schedule. Activating, deactivating and listing fail with *"Agent Builder schedules are unavailable. Repair the schedule file and restart the gateway."*
- A save writes a new file and swaps it in, so a crash cannot leave a file cut short. A save that is refused leaves the file and the schedule the gateway holds as they were, and the Hub activation fails.
- A registration with a value the gateway cannot run (an unknown `unit`, a non-text `atTime`, a non-text `flowId`) is refused at once with `INVALID_REQUEST`. Nothing is saved.
- A due schedule is recorded on disk before its flow is sent. If the gateway cannot record it, that check sends nothing and the next check tries again a minute later.
- Each recorded due time gets at most one send from the gateway. The gateway does not follow a redirect from the runner, so one send is one request.

**After slice 2** (switch on, after its own approval): nothing visible changes. Schedules get one owner per gateway process, and shutdown, rollback and in-process restart retire exactly that owner. The admin status (`plugins.config.get`) shows the schedule state.

### Behaviour changes in slice 1

These are deliberate. Each is tested in the [DELTA](#delta-and-verification).

| # | Today | After slice 1 |
| --- | --- | --- |
| B-1 | An unreadable file is read as "no schedules" and overwritten by the next save | The file is kept; all three methods answer `UNAVAILABLE`; no check fires |
| B-2 | A failed save answers `{ ok: true }` and the schedule lives only in memory | The call answers `UNAVAILABLE`; memory and file are unchanged |
| B-3 | `register` accepts any truthy `flowId`, any `unit` and any `atTime` | Present but malformed fields answer `INVALID_REQUEST`; missing fields keep today's `{ ok: false, reply }` |
| B-4 | A check sends due flows even when it cannot save their claim | A check sends only after its claim is saved |
| B-5 | A send follows HTTP redirects and may POST the same body twice | A redirect is logged as a failed send and not followed |
| B-6 | Methods called before the `flows-scheduler` service starts use `MINION_STATE_DIR` or `~/.minion`, which can be a different file | Methods answer `UNAVAILABLE` (*"Agent Builder schedules are starting."*) until the service has started |
| B-7 | A symlink or other non-regular file at the schedule path is followed or replaced | It is refused at boot like an unreadable file |
| B-8 | A file the legacy code wrote with a malformed entry (B-3) boots as if valid | It is refused at boot; the [preflight](#s1-fr-09--legacy-file-preflight-and-rollback-floor) finds it before rollout |

## Terms

The **gateway** is the minion-ai Node process that serves RPC and sockets. **Hub** is its management app. **Agent Builder** is the bundled `flows` extension (`extensions/flows/index.ts:7-28`). A **schedule** is one entry `{ flowId, every, unit, atTime?, lastFired }` (`scheduler.ts:18-26`). The **schedule file** is `<STATE_DIR>/plugins/flows/schedules.json` (`scheduler.ts:176`). A **check** is one run of `tick` (`scheduler.ts:111-124`), every 60 s (`scheduler.ts:30`). A **send** posts `{ flowId, prompt: "", eventPayload: { scheduled: true } }` to `${FLOWS_RUNNER_URL ?? "http://localhost:2025"}/flows/run-triggered` (`scheduler.ts:95-109`). A **claim** is the saved write of `lastFired = now` that marks a due time as taken. **Armed** means the `flows-scheduler` service has started, the store has been read and the check interval exists. A **generation** is one published value in a Cordis generation slot, with the synchronous disposers that release it (`src/plugins/lifecycle/adapter.ts:3-12`). An **in-process restart** shuts the server down and boots a new one in the same Node process (`src/cli/gateway-cli/run-loop.ts:163-191`). The **rollback floor** is the oldest image an automatic rollback may return to.

## Decisions already made

- **9 December, owner.** Upstream `cordis@4.0.0-rc.15`, Agent Builder as the pilot, data methods first, the relay and schedules later ([spec 162, Alternatives](../162-cordis-gateway-pilot/spec.md#alternatives-considered)).
- **11 December, owner ("yes to all your picks").** Cron stays out of Cordis until cron moves into a plugin. The next Cordis work is Agent Builder: message checking and its own schedules ([spec 169, Decisions](../169-cron-settings-in-place/spec.md#decisions-already-made)). Spec 169's core cron scheduler is not part of this spec.
- **12 December, owner (dispatch).** Finish Agent Builder (message checking and schedules) after the gateway scheduler fix (#417, merged). Cordis stays behind the existing gateway-facing plugin API. Crash handling and a minimal core are first-class requirements.
- **[Spec 162 direction](../162-cordis-gateway-pilot/plugin-direction.md#later-agent-builder-work)** (`plugin-direction.md:79`, `:84`). Before any scheduler replacement, harden both paths: save atomically with writes in order, tell a missing file from an unreadable one, and never erase a bad file by treating it as new.
- **12 December, independent review of `f85fd2f8`.** Pass 1's D-3 (leave the legacy store unchanged) is rejected: Swarm rolls back automatically on failure (`deploy/swarm/stack.yml:85-93`, `:182-190`), so an operator cannot guarantee a repair before rollback to the erasing code. Pass 2 therefore stages the hardened store on the legacy path first (slice 1) and makes the slice 2 switch change ownership alone. D-1, D-2, D-4 and D-5 are accepted with conditions, recorded in [Owner decisions](#owner-decisions-with-recommended-defaults) for after re-review.

## Why schedules first, not message checking

The existing generation slot accepts only synchronous disposers and refuses an async one (`adapter.ts:3-6`, `:51-57`). The scheduler fits it. Its timer is cleared synchronously, its RPC handlers answer within one event-loop turn (`scheduler.ts:127-169`) and a check claims synchronously before it lets each send run detached (`scheduler.ts:111-124`).

Message checking does not fit. Its hook awaits sends and polls for up to `screenWindowMs` (6 s by default) for a handoff to open (`relay/index.ts:248-269`, `relay/types.ts:80-86`). It also starts detached re-pings and suggestion writes that keep the database handle they captured (`relay/index.ts:419-434`, `:584-609`). Moving it needs call leases and a bounded drain the adapter does not have. It is slice 3 in [Direction](#direction-after-slice-2).

## AS-IS

### Startup

1. `startGatewayServer` reads `MINION_FLOWS_LIFECYCLE_PILOT` (`src/gateway/server.impl.ts:490-491`). When it is on, it starts the data-method owner before plugins load (`server.impl.ts:498-503`), registers its close as `flows-data-methods` in phase `durability` with `dependsOn: ["ws-requests"]` (`server.impl.ts:504-512`), and after loading checks the registry holds the owner's handlers (`server.impl.ts:524-526`). Owner startup and its fence are `src/plugins/lifecycle/flows-data-runtime.ts:132-165`; the assertion is `:168-176`. Production runs with that switch on (`stack.yml:14`, `:111`).
2. `loadGatewayPlugins` runs `flows.register(api)`: relay, reactions, data methods, then schedules (`extensions/flows/index.ts:16-26`). `installScheduler` registers `flows.schedule.register`, `.unregister`, `.list` and the service `flows-scheduler` (`scheduler.ts:127-188`).
3. After admission is ready, the `gateway-sidecars` initializer runs `startGatewaySidecars` (`src/gateway/server-core/server-post-listen-lifecycle.ts:132-154`), which calls `startPluginServices` (`src/gateway/server-core/server-startup.ts:387-401`). Services start one after another; a throw is logged and that service is left out of the stop list (`src/plugins/services.ts:49-60`). `flows-scheduler.start` points the store at `ctx.stateDir`, drops its in-memory copy, re-reads the file and arms a 60 s `setInterval` (`scheduler.ts:171-181`).

### Schedule state is a process global

`installScheduler` keeps `{ schedules, timer, loaded, storePath }` on `globalThis["__minion_flows_scheduler_state__"]` (`scheduler.ts:32-48`). Before the service starts, handlers use `storePathDefault()`, which reads only `MINION_STATE_DIR` or `~/.minion` (`scheduler.ts:50-55`). The service uses `STATE_DIR`, which also honours `OPENCLAW_STATE_DIR`, `CLAWDBOT_STATE_DIR` and legacy directories (`src/config/paths.ts:67-118`). When they differ, an early registration goes to the other file. The stack mounts `/home/node/.minion` (`stack.yml:42-46`), but a mount does not prove which path the secret-fed runtime environment resolves.

### Faults in the store and the send

- **An unreadable file becomes "no schedules".** `load` catches every error and sets an empty map (`scheduler.ts:57-67`). The next `persist` overwrites the file (`scheduler.ts:69-76`).
- **A save is not atomic and its failure is hidden.** `persist` calls `writeFileSync` straight onto the path, following a symlink, and ignores any error (`scheduler.ts:69-76`). `register` still answers `{ ok: true }` (`scheduler.ts:151-152`). The review reproduced an `EISDIR` save reported as success while the schedule stayed in memory.
- **Register and boot validate differently.** `register` checks only `!flowId || typeof every !== "number" || !unit` (`scheduler.ts:135-138`) and saves anything else. `intervalMs` treats any unknown `unit` as days and clamps `every` below 1 to 1 (`scheduler.ts:78-81`); `isDue` ignores an `atTime` that does not match `^\d{1,2}:\d{2}$` (`scheduler.ts:84-93`). Hub casts loaded node data (`src/routes/(app)/flow-editor/[id]/+page.svelte:99-109`) and its API stores opaque node arrays (`src/routes/api/flows/[id]/+server.ts:64-70`, `:90-98`), so a malformed value can reach `register`.
- **A send does not depend on its claim being saved.** `tick` sets `lastFired` in memory, calls `void fire`, then saves (`scheduler.ts:111-124`). A failed save is ignored, and after a restart the same due time is sent again.
- **One send can be two requests.** `fire` calls `fetch` with default redirect handling (`scheduler.ts:97-101`), which follows 307/308 with the same body. The review reproduced two POSTs from one send.
- **The receiver gives no admission evidence.** `/flows/run-triggered` looks the flow up in Hub, runs it to completion and only then replies (`langgraph-server/src/flow/server.ts:142-185`). It has no admission key. A slow or lost reply can mean zero or one run, and the run can overlap the next interval. Hub's internal flow lookup reads by id and does not check `active` (`src/routes/api/internal/flows/[id]/+server.ts:15-44`).

### Reload, shutdown and restart

- **Hot reload** never touches plugin services (`src/gateway/server-core/server-reload-handlers.ts:42-70`, `:94-198`). Schedules have no config.
- **A loader cache miss** runs `register(api)` again on a new registry. The new service object is never started and the boot method table keeps serving. The cache key checks the data owner, and `validateOnly` only when there is a data owner (`src/plugins/loader.ts:197-221`). A validate-only load stops before `register` (`loader.ts:477-482`).
- **Shutdown** runs phases `stopping-admission` → `draining` → `producers` → `durability` → `transports` (`src/gateway/server-core/server-owned-resources.ts:12-18`). The `plugin-services` close task gets `null` (`server.impl.ts:1867-1876`). Services actually stop in the `gateway-sidecars` finalizer, phase `producers`, 2.5 s budget (`server-post-listen-lifecycle.ts:167-189`), one after another in reverse, each error caught (`services.ts:62-75`). A slow service ahead of `flows-scheduler` delays its stop. A `durability` task that depends on a producer which timed out unfenced is skipped as uncertain (`server-owned-resources.ts:695-705`), and the WS drain (`ws-requests`, 2 s) is such a producer (`src/gateway/server-core/server-ws-runtime.ts:28-47`). A task that resolves, including one that returns `false`, counts as success (`server-owned-resources.ts:728-775`). Any failure, timeout or uncertain task makes the shutdown dirty and forbids in-process restart (`server-owned-resources.ts:813-821`, `run-loop.ts:177-182`). Core cron, by contrast, stops in `stopping-admission` with no dependency (`server.impl.ts:1206`).
- **In-process restart** happens only after a clean shutdown and when a fresh process cannot be spawned (`run-loop.ts:163-191`). `globalThis` survives it.
- **Deploy and rollback** use Swarm `order: stop-first` with automatic rollback on failure (`stack.yml:85-93`, `:182-190`). Two gateway processes never share a state volume.
- **Crash.** No drain runs. `recordFatalCrash` records it (`src/index.ts:91`, `src/cli/run-main.ts:94`, `src/infra/unhandled-rejections.ts:207`, `:216`). Swarm restarts after 10 s (`stack.yml:80-84`). An overdue schedule fires once on the first check, not once per missed interval (`scheduler.ts:84-93`).

### Ownership map

| Resource | Where | Scope | Owner today | Released by |
| --- | --- | --- | --- | --- |
| Schedule map, `loaded`, store path | `globalThis` key, `scheduler.ts:32-48` | per process, keyed by `flowId`, no organisation | the module | never; survives in-process restart |
| 60 s check timer | `scheduler.ts:179-180` | per process | `flows-scheduler` service | `stop` (`scheduler.ts:183-187`) in the sidecars finalizer |
| Schedule file | `scheduler.ts:69-76` | per state directory | whichever handler or check saves last | no handle |
| Sends in flight | detached `fetch`, `scheduler.ts:95-109` | per due time | nobody | finish on their own |
| `flows.schedule.*` handlers | `scheduler.ts:127-169` | per registry; boot copy dispatched | registry | registry disposal |
| Relay state, `relay.db`, sweep, re-pings, hook | `relay/index.ts:48-66`, `:215-269`, `:524-610` | per process | `flows-relay` service and hook runner | sweep cleared; `db` dropped without closing; detached sends keep running |
| Data methods, relay settings | `src/plugins/lifecycle/flows-data*.ts` | per process | Cordis slot owner (spec 162) | `flows-data-methods` close |
| Event trigger registry | `src/flows/trigger-manager.ts:107-118` | per process | core | out of scope |

No Agent Builder schedule or relay state is owned per organisation. Each gateway has its own state volume and schedule file.

### Permission and execution identity

`flows.schedule.*` are in neither the read nor the write list, so `authorizeGatewayMethod` requires `operator.admin` (`src/gateway/server-core/server-methods.ts:279-393`). The `flows.` base-plan prefix keeps them open to organisations without the AI plan (`server-methods.ts:226-243`). A send carries no organisation, user or token.

### Hub callers

Activate calls `flows.schedule.register` with `{ flowId, every, unit, atTime }`; deactivate calls `flows.schedule.unregister` with `{ flowId }` (`+page.svelte:74-112`). `coordinateFlowActivation` calls the gateway first and saves `active` only if that call resolves; if the save fails, it compensates over the captured socket, best effort (`src/lib/flows/flow-activation.ts:25-41`). A request rejects only on a failed RPC response or transport error (`src/lib/services/gateway-rpc.ts:92-99`); a `{ ok: false }` payload resolves. Hub lists the two methods as platform-admin methods (`src/lib/services/gateway/platform-admin-methods.ts:59-61`).

These paths can already leave Hub and the gateway disagreeing, and slice 1 does not close them:

- A timeout or socket close after the gateway saved the change rejects in Hub, so Hub keeps the old `active` while the gateway holds the new schedule.
- A failed Hub save triggers compensation, which can itself fail.
- Compensating a deactivate re-registers from current graph data, so `lastFired` restarts at the compensation time instead of the old value.

### Tests that pin today's behaviour

- `extensions/flows/src/scheduler.test.ts` covers only `isDue`.
- `src/gateway/server.flows-lifecycle.e2e.test.ts` boots a real gateway in a child process (`server.flows-lifecycle.e2e.test.ts:166-191`, child `src/gateway/test-support/flows-lifecycle-child.ts:129-132`). It counts service *invocations* through a `registerService` proxy (`:58-86`, `:247-256`), not intervals. Its `stop()` kills the child after shutdown (`:269-276`). PR CI does not run `*.e2e.test.ts` (spec 169).
- `src/plugins/lifecycle/{adapter,cordis-packed,flows-data,flows-config}.test.ts` cover the slot and the data owner.

## Slice 1 · A fail-closed store and claim before send (no switch)

Slice 1 changes only `extensions/flows/src/scheduler.ts` (plus one new store module next to it) and the e2e fixture. It adds no core module, no switch and no new method.

### S1-FR-01 · One entry validator

One function validates an entry for both `register` and boot. An entry is valid when:

- `flowId` is a non-empty string;
- `every` is a finite number (legacy edge values such as `0`, negative or fractional stay valid; `intervalMs` keeps clamping them);
- `unit` is `"minutes"`, `"hours"` or `"days"`;
- `atTime` is absent, `null` or a string (a string that does not match `HH:MM` stays valid and ignored, as `isDue` does today);
- `lastFired` is a finite number (boot only; `register` computes it);
- it has no other keys (the legacy writer never writes others).

`register` keeps today's missing-fields check and envelope exactly: `!flowId || typeof every !== "number" || !unit` answers `respond(true, { ok: false, reply: "schedule.register: missing flowId/every/unit" })`. Any other entry the validator refuses answers a failed RPC response, code `INVALID_REQUEST`, *"Agent Builder schedule is invalid: <field>."* It touches neither disk nor memory. `unregister` with a non-string `flowId` answers `{ ok: true }` with no save, as today.

### S1-FR-02 · Read contract

The store path is `<ctx.stateDir>/plugins/flows/schedules.json`, resolved by the service at start. Supported state: a regular file, written only by this gateway process (trusted single writer). Edits made while the gateway runs are outside the contract.

| `lstat` of the path at service start | Store state | Methods | Check |
| --- | --- | --- | --- |
| `ENOENT` | serving, no schedules | serve | armed |
| regular file, owned by the process user, JSON array of valid entries with no repeated `flowId` | serving | serve | armed |
| regular file that fails to read or parse, is not an array, has an invalid or repeated entry, or is owned by another user | unavailable | `UNAVAILABLE` | never sends |
| symlink (valid or dangling), directory or other non-regular file | unavailable | `UNAVAILABLE` | never sends |
| any other `lstat` error (for example `EACCES`) | unavailable | `UNAVAILABLE` | never sends |

The store never writes, renames, moves, chmods or deletes a path it refused. A reason names the class only (`unreadable`, `invalid entry`, `not a regular file`, `owner mismatch`), never the path or contents. Recovery is offline: the operator replaces the path with a valid regular file, or removes it, then restarts. There is no live re-read (D-4).

### S1-FR-03 · Write contract

A save is synchronous and completes in one event-loop turn:

1. `mkdir -p` the parent directory with mode `0700` if it is missing.
2. Create `schedules.json.<pid>.<random>.tmp` in the same directory with flags `wx` (exclusive) and the mode of the current file, or `0600` when there is none.
3. Write the whole list in today's format: `JSON.stringify(list, null, 2)`, same fields in the same order.
4. `fsync` the temporary file, then close it.
5. `rename` it over the schedule path.
6. `fsync` the directory.

A failure in steps 1 to 5 is a **refused save**. The store removes the temporary file (best effort), keeps its in-memory map and returns the failure. A failure in step 6 is an **uncertain save**: the rename happened, so the file probably holds the new list but may not survive host loss. The store adopts the new list in memory, then moves to `unavailable` with reason `save outcome unknown`. It sends nothing more and refuses every method until a restart re-reads the file. Ownership after a save is the process user (step 2), the reason S1-FR-02 refuses a file owned by another user. The mode is kept.

The existing helper `writeJsonAtomic` (`src/infra/json-files.ts:15-36`) is async, does no `fsync` and swallows `chmod` errors, so slice 1 does not use it. A narrow synchronous writer in the extension keeps every step inside one turn, which preserves write order on the gateway's single thread without a lock.

### S1-FR-04 · Armed readiness

Until `flows-scheduler.start` has read the store, all three methods answer `UNAVAILABLE` with *"Agent Builder schedules are starting."* The legacy `storePathDefault()` is no longer used for reads or writes (B-6). If `start` never completes (it throws, or the sidecars never start), the store stays *starting* and the methods keep refusing. A `start` that throws is left out of the stop list (`services.ts:49-60`), so it clears any interval it armed before rethrowing. `start` arms at most one interval: a second `start` clears the previous one first, as today (`scheduler.ts:179-180`). `stop` clears it and returns the store to *starting*, so a call during shutdown is refused rather than served from a stale map.

### S1-FR-05 · The three methods

Names, parameters and successful payloads do not change.

- `register`: validate (S1-FR-01), build the next map with today's `lastFired` rule (`scheduler.ts:147-149`), save (S1-FR-03), and only then commit the map and answer `{ ok: true }`. A refused save answers `UNAVAILABLE` *"Agent Builder could not save the schedule."* An uncertain save answers `UNAVAILABLE` *"Agent Builder schedule save outcome is unknown. Restart the gateway."*
- `unregister`: an absent or unknown `flowId` answers `{ ok: true }` with no save. A known one is saved without that entry, with the same failure answers.
- `list`: `{ schedules }` from memory while serving or degraded.
- While starting or unavailable, all three answer `UNAVAILABLE` with the store's reason.

### S1-FR-06 · Claim before send

A check takes `now` once, finds due entries with today's `isDue`, builds the next map with `lastFired = now` for each, and saves it.

- **Saved.** Commit the map, mark the store serving, then call `fire` for each due entry.
- **Refused.** Commit nothing, send nothing, mark the store *degraded*. The next check retries. A later check that saves returns it to serving.
- **Uncertain.** Send nothing (S1-FR-03). Those due times are consumed without a send.

A send's continuation may only log. It never touches the store or the map.

### S1-FR-07 · What one send guarantees

Within one gateway process and one state volume (the single-writer, process-crash domain):

- **At most one admission attempt per durably advanced interval.** A send starts only after its claim is on disk, and no later check finds that due time due again.
- **One attempt is one request.** `fire` passes `redirect: "manual"`. A 3xx answer is logged like any non-2xx answer and not followed. `fire` takes a narrow `{ logger, runnerUrl }` boundary instead of the whole plugin API.
- **The outcome after a claim is unknown.** A crash, a graceful exit or a forced exit between the claim and the request leaving the process loses that due time, with no replay. The request may also be sent and its run never acknowledged: the receiver replies only after the run ends and has no admission key. A slow run can overlap the next interval's send.
- **No timeout is added.** Today's `fetch` has none. If one is added later, it must not imply that the run was cancelled downstream.
- **Host loss.** Step 6 makes the claim durable on a local filesystem. When it fails, the store fences itself (S1-FR-03) instead of continuing on an unknown disk state.

Slice 1 adds no runner receipt, retry, lease or replay. Those belong to [durable due occurrences](#direction-after-slice-2).

### S1-FR-08 · Identity and permission unchanged

Sends keep today's URL, environment lookup and body, and add no organisation, user or credential. Method permission stays with `authorizeGatewayMethod` at dispatch: `operator.admin` plus the base-plan prefix.

### S1-FR-09 · Legacy file preflight and rollback floor

- **Preflight.** Slice 1 ships a read-only preflight entry point that runs the same `lstat` classification and validator (S1-FR-01, S1-FR-02) without writing. The [plan](plan.md) fixes its location; the PR body records the exact command. It prints the state class and the count of entries, never contents. Running it against every gateway's file before rollout is a rollout gate, not part of this spec's work. A file it refuses is a cutover refusal: the operator repairs it from a backup copy before the image is rolled out.
- **Rollback floor.** Once slice 1 runs on a gateway, its image is that gateway's rollback floor. An older image may erase a file slice 1 refused (B-1) and send claims it could not save (B-4). Returning to an older image is a guarded manual downgrade, not an automatic rollback: copy the schedule file aside, run the preflight, and accept the older behaviour in writing. The Swarm rollback target is pinned to the slice 1 image or newer.
- **Read compatibility.** Slice 1 writes the same format as `775811576a4`. A file it writes is read by the legacy `load` without loss of any field, including `lastFired` (T-8).

### Slice 1 failure, restart and rollback

| Event | Behaviour | Recovery |
| --- | --- | --- |
| File unreadable, invalid or non-regular at start | unavailable; path untouched; methods `UNAVAILABLE`; no send | repair offline, restart |
| Malformed `register` | `INVALID_REQUEST`; nothing saved | caller fixes the value |
| Refused save on a method | `UNAVAILABLE`; memory and file unchanged | caller retries |
| Refused save on a check | no send; degraded | next check that saves |
| Uncertain save | memory adopts the new list; unavailable; no send | restart re-reads the file |
| Method before service start | `UNAVAILABLE` starting | wait for readiness |
| `start` throws or never runs | stays starting; methods refuse; no interval | restart |
| Shutdown | service `stop` clears the interval when the sidecars finalizer reaches it; methods refuse after `stop` | next boot re-reads the file |
| Same-PID in-process restart | `start` re-reads the file; old interval cleared | none |
| Crash | no drain; claims already saved hold | Swarm restart; boot re-reads |
| Automatic rollback | returns to the floor (slice 1 or newer) | none |
| Manual downgrade below the floor | guarded, see S1-FR-09 | backup copy |

The shutdown stop still waits behind other services in the sidecars finalizer, as today. A check that runs during that window saves its claim before it sends, so the window can delay a stop but cannot cause a repeat send. Slice 2 moves the fence out of that queue.

### Slice 1 success criteria

- **SC-1.** With an unreadable, invalid or non-regular schedule path at start, every `flows.schedule.*` call answers `UNAVAILABLE`, and the path is byte-for-byte and `lstat`-for-`lstat` unchanged after any number of calls and checks.
- **SC-2.** Every acknowledged `register` and `unregister` is present after a fresh process reads the file. Every refused one is absent.
- **SC-3.** A check whose claim cannot be saved makes no request. The receiver gets at most one request per saved claim, including across a 307, a held response, a shutdown and both restart kinds.
- **SC-4.** A malformed `register` answers `INVALID_REQUEST` and changes neither file nor memory. A file containing that entry is refused at start and by the preflight.
- **SC-5.** A file written by slice 1 reads back through the legacy reader with the same entries and `lastFired`.
- **SC-6.** A caller without `operator.admin` is refused all three methods with today's error, and an admin of an organisation without the AI plan is allowed.

For Hub, SC-1 to SC-4 promise only the gateway's WS answer. Hub's own state is unchanged only when that answer is a definitive refusal. The divergence paths in [Hub callers](#hub-callers) stay as they are.

## DELTA and verification

All tests use temporary state directories, made-up flow ids (`flow-a`, `flow-b`), a loopback receiver (`FLOWS_RUNNER_URL`) and no production host, Hub database or real channel. **Fails first** means the test is committed on `775811576a4` with only fixture and test changes, run, and its failing assertion and cause recorded. **Guard** means it passes before and after. **New** means it covers a function that does not exist on `DEV`.

### Fixture (test-only, valid on `DEV`)

The child fixture imports nothing that `DEV` lacks.

- **Captured check timer.** The fixture already wraps `registerService` (`server.flows-lifecycle.e2e.test.ts:58-86`). For `flows-scheduler` only, it swaps `globalThis.setInterval` and `clearInterval` during the synchronous body of `start`, records each 60 s callback and handle, and restores both before returning. No other service's timer is touched.
- **Scoped clock.** IPC `schedule-check { at }` sets `Date.now` to `at`, invokes the captured callback synchronously, and restores `Date.now` before returning. The check and the start of each send run inside that call, so nothing else sees the fixed clock.
- **Receiver.** The parent runs a loopback HTTP server that records method, path and body for each request. Modes: `ok` (200), `hold` (keep the first response open until the test releases it), `redirect` (307 to `/flows/run-triggered-2` on the same server).
- **Stop and restart.** IPC `stop` returns the shutdown summary, the captured interval and clear counts and the store state before the child exits. `restart: "fresh"` starts a new child on the same state directory. `restart: "same-pid"` closes the gateway and calls `startGatewayServer` again in the same child, as `run-loop.ts:163-191` does after a clean shutdown.
- **Seed data.** `flow-a`: `every: 1, unit: "minutes", lastFired: T0 - 2 days` (overdue). `flow-b`: `every: 1, unit: "days", lastFired: T0` (future).

### Tests

| Test | Proves | Steps | On `775811576a4` |
| --- | --- | --- | --- |
| T-1 | S1-FR-02, SC-1, B-1 | write `[{` to the path; boot; call all three methods as admin; `schedule-check` at `T0 + 1 day` | **Fails first:** `register` answers `{ ok: true }` and the file is overwritten |
| T-2 | S1-FR-03/05, SC-2, B-2 | boot with no file; wait until `flows-scheduler` started and one `list` answered (both boot readers done); make the schedule path a directory; `register flow-a`; `list`; remove the directory; `restart: "fresh"`; `list` | **Fails first:** `register` answers `{ ok: true }`, `list` shows `flow-a`, the fresh child does not |
| T-3 | S1-FR-03 | extensions lane, store unit test with an injected `fs` boundary: fail at write, at file `fsync` and at rename; then fail at directory `fsync` | **New:** old bytes intact and no temporary file after the first three; the fourth leaves the store unavailable with the new list in memory |
| T-4 | S1-FR-06, SC-3, B-4 | seed both; boot; replace the file with a directory; `schedule-check` at `T0`; remove the directory; `schedule-check` at `T0 + 30 s` | **Fails first:** one request for `flow-a` at `T0`. Expected: none at `T0`, store degraded; exactly one at the second check; none for `flow-b` |
| T-5 | S1-FR-07, SC-3, B-5 | receiver `redirect`; seed `flow-a`; `schedule-check` at `T0` | **Fails first:** two requests. Expected: one, to `/flows/run-triggered`, and a logged 307 |
| T-6 | S1-FR-01, SC-2, SC-4, B-3, B-8 | `register` with `unit: "weeks"`, then `atTime: 2`, then `flowId: 5`; then missing `unit`; then a valid `flow-a`; `restart: "fresh"`; `list`. Separately boot a file holding a legacy-written `unit: "weeks"` entry and run the preflight on it | **Fails first:** `unit: "weeks"` answers `{ ok: true }` and is saved; the file boots as valid. Expected: three `INVALID_REQUEST`, today's missing-fields envelope, only `flow-a` after restart; the legacy file and the preflight both refuse |
| T-7 | S1-FR-06/07, SC-3 | receiver `hold`; seed both; `schedule-check` at `T0` (one held request); `stop` with the response held; `restart: "fresh"`; `schedule-check` at `T0 + 30 s` (observation); `schedule-check` at `T0 + 61 s` (next interval); release. Repeat with `restart: "same-pid"` | **Guard:** exactly one request before the restart, none at the observation check, exactly one at the next interval, none for `flow-b`; the summary shows the interval cleared once |
| T-8 | S1-FR-02/03/09, SC-1, SC-5, B-6, B-7 | (a) valid symlink and (b) dangling symlink at the path: boot, call `register`, check `lstat` and target bytes; (c) file mode `0640`: `register`, check the mode; (d) set `OPENCLAW_STATE_DIR` with `MINION_STATE_DIR` unset and `HOME` pointed at a second temporary directory, call `register` before `flows-scheduler` starts, then after; (e) a file written by the legacy code → slice 1 `register flow-b` → read with a frozen copy of the legacy reader (`scheduler.ts:57-67` at `775811576a4`, kept in test support) | **Fails first** for (a), (b), (d): the link is followed or replaced, and the early call writes under the other directory. Expected: (a), (b) unavailable with the link and target unchanged; (c) mode kept; (d) `UNAVAILABLE` starting, then the file under the `OPENCLAW_STATE_DIR` path only; (e) all entries and `lastFired` read back. (c) and (e) are guards |
| T-9 | S1-FR-04 | fixture makes the proxied `flows-scheduler.start` throw instead of starting; call all three methods; check the captured interval count | **Fails first:** `register` answers `{ ok: true }` while no check is armed. Expected: `UNAVAILABLE` starting for all three and no interval |
| T-10 | S1-FR-08, SC-6 | call all three methods as `operator.read`; call them as an admin of an organisation without the AI plan; check the receiver body | **Guard:** `missing scope: operator.admin` for all three; the admin is allowed; body is exactly today's |
| T-11 | read compatibility, no regressions | existing `scheduler.test.ts` (`isDue`), the existing e2e tests, `src/plugins/lifecycle/*.test.ts` | **Guard** |

T-1, T-2, T-4, T-5, T-6, T-8 (a, b, d) and T-9 must be recorded failing on `DEV` for the stated cause before any implementation commit. The PR body lists each red test with its assertion and each green run with its exit status.

### Exact-head gates (slice 1 implementation PR)

1. **Red receipt.** On a branch at `775811576a4` with only fixture and test changes: `pnpm exec vitest run --config vitest.e2e.config.ts src/gateway/server.flows-lifecycle.e2e.test.ts` and `pnpm exec vitest run --config vitest.extensions.config.ts extensions/flows/src/scheduler.test.ts`. Record the commit SHA, the test ids and each failure cause.
2. **Focused lanes on the implementation SHA**, one at a time: the extensions lane above (T-3, T-11); the e2e command above with explicit test names and exit status (T-1, T-2, T-4 to T-10); `pnpm exec vitest run --config vitest.unit.config.ts src/plugins/lifecycle/` (T-11).
3. **Build gates, in this order, never in parallel:** `pnpm baml:generate`, `pnpm tsgo`, `pnpm exec oxlint <touched files>`, `pnpm exec oxfmt --check <touched files>`, `pnpm build`, `pnpm release:check`. Spec 169 saw false `release:check` failures from overlapping builds.
4. **CI.** PR CI on the head, plus both full Linux Node test shards from `workflow_dispatch` on the same SHA. The PR run uses smoke groups for the `test` matrix entries (`.github/workflows/ci.yml:408-425`, `:460-491`), so it does not qualify the full suite on its own. Record the checkout SHA, run ids, attempt numbers and both shard commands with results. E2E is confirmed separately in step 2.
5. A new source head needs new receipts for steps 2 to 4.

Never run root `pnpm test` on the development machine; it runs the full suite and has crashed it.

Slice 1 is accepted on T-1 to T-11, the gates above, and both review axes (standards and spec). It is tagged `data` because it changes how the schedule file is written. The owner approves the spec before code and merges the PR.

## Slice 2 · One owner in the generation slot (requirements only)

Slice 2 starts after slice 1 is merged and running. It moves ownership and adds no store behaviour: the store, validator, write contract, claim rule and send contract are slice 1's, shared by both modes. It gets its own plan and tasks.

- **S2-FR-01 · Switch.** `MINION_FLOWS_SCHEDULE_PILOT`, default off, read once at boot, ignored in the minimal test gateway. Independent of `MINION_FLOWS_LIFECYCLE_PILOT`. Off means slice 1's path exactly. Both combinations (schedule only, both on) are tested.
- **S2-FR-02 · Effective enablement.** When `flows` is disabled, denied or not allowlisted (`src/plugins/config-state.ts:165-194`, `loader.ts:343-369`), the switch is a no-op. The gateway logs that once, starts no owner and runs no registration assertion. Boot never fails because of an optional plugin's absence (D-6).
- **S2-FR-03 · One owner.** One schedule owner per process, under a `Symbol.for` key, with a second owner refused and an uncertain-close fence that lasts until a fresh PID, as `flows-data-runtime.ts:132-165` does. After plugins load, the registry must hold the owner's own handlers (`:168-176` pattern). The registry refuses the three names from any other owner. The loader cache key includes the schedule owner's identity and `validateOnly` in both switch states.
- **S2-FR-04 · Slot outcomes.** Every `slot.replace()` outcome and every `slot.close()` result is handled (`adapter.ts:59-84`, `:92-116`):

  | Call | Outcome | Owner behaviour |
  | --- | --- | --- |
  | initial publish | refused or unavailable | owner `unavailable`; methods refuse; boot continues |
  | arm (`replace` with an interval) | refused or unavailable | not armed; status `unavailable` with reason; mutations refused |
  | disarm | refused or unavailable | process fence; throw a cleanup failure so shutdown is dirty |
  | `close()` | `false` (uncertain) | process fence; throw, never resolve as success |

- **S2-FR-05 · Fence outside the services queue.** The owner registers its own shutdown resource in `stopping-admission` with no dependency, as core cron does (`server.impl.ts:1206`). It refuses new method calls, disarms and closes there. That makes it independent of other services, the sidecars finalizer (`server-post-listen-lifecycle.ts:167-189`) and the WS drain result (`server-owned-resources.ts:695-705`).
- **S2-FR-06 · Identity on callbacks.** The interval callback and the service's `start`/`stop` carry the owner and generation they were created for. A callback whose owner or generation is no longer current does nothing. `start` checks the owner's real lifetime before arming. `stop` acts only on the owner its `start` armed. Repeated `start` or `stop` is idempotent. A send's continuation still only logs.
- **S2-FR-07 · Status.** `plugins.config.get` for `flows` (`src/gateway/server-methods/plugins.ts:117-135`) gains `schedules: { state: "starting" | "serving" | "degraded" | "unavailable" | "stopped", count?, reason? }` from the actual published generation. No path in the reason.
- **S2-FR-08 · No new adapter capability.** No async disposer, lease or drain. The owner's steps stay synchronous.
- **S2 tests**, to be specified in its plan: startup rollback (owner start fails after publish), stop and start each delayed past their timeout, a stale captured callback after replace and after close, clean and dirty shutdown, same-PID restart, fresh child, switch rollback with the same file, both switch combinations, cache rebuild including validate-only, all three method permissions in both modes and an allowed base-plan admin.

## Direction after slice 2

Each item gets its own spec. None is a gate for slices 1 or 2.

- **Slice 3 · Message checking.** Give the relay one owner. Close `relay.db` at stop and join the detached re-pings and suggestion writes first. Add call leases and a bounded drain (at most the 6 s screening window), or keep the relay outside the slot. Never let an active human chat fall through to AI during a handoff.
- **Durable due occurrences and per-organisation schedules.** Store schedules with the Hub flow's `tenant_id`, reserve each `(org, flow, schedule, dueOccurrence)` once, and add a runner admission receipt that can be looked up after an unknown outcome.
- **Schedule handoff without restart.** Replace the armed generation in place once there is a reason to.
- **Legacy removal.** Delete the switch and the legacy owner after a separately approved rollout with verified recovery.

## Assumptions

- Production schedule files were written by the legacy code and probably pass S1-FR-01 and S1-FR-02. This is unverified, because this spec uses no production access. The S1-FR-09 preflight on each gateway's file is a rollout gate.
- One gateway process owns each state volume (`stop-first`).
- The state volume is a local filesystem on which `rename` within a directory is atomic and directory `fsync` is supported.

## Owner decisions, with recommended defaults

These stay open until re-review passes.

| # | Decision | Recommended default |
| --- | --- | --- |
| D-1 | Start with schedules or with message checking | **Schedules** (review: accept). They fit the synchronous slot |
| D-2 | A separate switch for slice 2, or reuse `MINION_FLOWS_LIFECYCLE_PILOT` | **Separate, default off** (review: accept on a safe shared baseline, which slice 1 now is; test both combinations) |
| D-3 | Harden the legacy path too, or leave it unchanged | **Harden it in slice 1.** Pass 1's "leave unchanged" was rejected by the review; this is the new default |
| D-4 | After a refused file, recover by restart only, or add a "re-read" method | **Restart only** (review: accept). No new method or permission surface |
| D-5 | A file with one bad or repeated entry: refuse the whole file, or skip bad entries | **Refuse the whole file** (review: accept with the shared validator and the preflight). Never repair or skip silently |
| D-6 | Slice 2 with `flows` disabled, denied or not allowlisted: no-op, or a boot precondition | **No-op, logged once.** An optional plugin's absence never blocks boot |
| D-7 | Slice 1 behind a kill switch, or none | **None.** A switch back to the old store would bring back the erasing path the review rejected; the guarded downgrade in S1-FR-09 covers emergencies |
| D-8 | Methods before the service starts: refuse (B-6), or serve from the boot path | **Refuse until started.** Serving from a second path is how early registrations reach the wrong file |

## Review dispositions (pass 2)

| Finding | Disposition | Where |
| --- | --- | --- |
| 1 · register and boot validate differently | Accepted. One validator; outer `INVALID_REQUEST` for present malformed fields, missing-fields envelope kept; legacy edge values stay valid; previously accepted malformed legacy entries are a cutover refusal found by the preflight | S1-FR-01, S1-FR-09, B-3, B-8, T-6 |
| 2 · D-3 keeps the destructive bug in the rollback target | Accepted. Slice 1 hardens the legacy path with no switch and becomes the rollback floor; guarded downgrade; `writeJsonAtomic` rejected with reasons; slices split | Decisions, S1-FR-03, S1-FR-09, D-3, D-7 |
| 3 · lifecycle cleanup can report success | Accepted for slice 2, where the slot is used: all `replace`/`close` outcomes, fence in `stopping-admission`, owner and generation identity, idempotent `start`/`stop`. Slice 1 states its unchanged shutdown window and why it cannot repeat a send | AS-IS Shutdown, slice 1 failure table, S2-FR-04 to S2-FR-06 |
| 4 · claim guarantees broader than commit and transport | Accepted. At most one admission attempt per durably advanced interval; claim-to-delivery loss and unknown outcome stated; `redirect: "manual"`; directory `fsync` and an uncertain-save fence; no receipts, retries or leases; no-loss wording removed from the title and criteria | S1-FR-03, S1-FR-06, S1-FR-07, SC-3, T-5, T-7 |
| 5 · filesystem contract and rollback rehearsal | Accepted. Regular-file and trusted single-writer contract; symlink and non-regular classification; exclusive temp file with explicit mode; best-effort cleanup; `ENOENT` from `lstat`; mode kept, ownership restricted; old→new→legacy-reader rehearsal with a state-dir override and an early call | S1-FR-02, S1-FR-03, S1-FR-04, T-8 |
| 6 · Hub rollback language too strong | Accepted. Promises limited to the gateway's WS answer; existing divergence paths named | Hub callers, SC note |
| 7 · verification table insufficient | Accepted. Deterministic fixture (captured timer, scoped clock, loopback receiver, held response, stop summary, both restart kinds); red T-2 by directory swap after both boot readers; separate old-bytes test; real requests and on-disk claims; red receipts required. Slice 2's own lifecycle cases are listed for its plan | Fixture, T-1 to T-11, S2 tests |
| 8 · failed arms look healthy; optional plugin absence | Accepted. Armed readiness and truthful refusal in slice 1; slice 2 status from the published generation; absence is a no-op; cache parity includes validate-only and owner identity in both states; narrow `fire` boundary | S1-FR-04, S1-FR-07, S2-FR-02, S2-FR-03, S2-FR-07, D-6 |
| 9 · anchors and gate mapping | Accepted. Anchors corrected (`flows-data-runtime.ts:132-165`, `:168-176`; shutdown authority is the sidecars finalizer); each test names its lane and config; T-8 (e) uses a real boot; the checklist claims no proof before receipts | AS-IS, Exact-head gates, checklist |
