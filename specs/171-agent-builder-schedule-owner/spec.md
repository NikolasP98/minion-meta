# Feature specification: Agent Builder schedules get a fail-closed store, then one owner

**Feature branch** `NikolasP98/cordis-agent-builder-next` · **Created** 2026-12-12 · **Revised** 2026-12-12 (pass 3 and owner decisions) · **Status** Slice 1 approved for implementation after spec merge · **Follows** [spec 162](../162-cordis-gateway-pilot/spec.md) (data methods, minion-ai #401/#402, switched on in production by #410) and [spec 169](../169-cron-settings-in-place/spec.md) (minion-ai #417)

All gateway citations are pinned to minion-ai `DEV` [`775811576a4`](https://github.com/NikolasP98/minion-ai/tree/775811576a46df3d946cde00bcd71e129c8dd086), the merge of #417. Paths are relative to that repository and use `file:line` or `file:first-last`. `scheduler.ts` means `extensions/flows/src/scheduler.ts`; `relay/index.ts` means `extensions/flows/src/relay/index.ts`. Hub citations are pinned to minion_hub `master` [`4c940acffc7`](https://github.com/NikolasP98/minion_hub/tree/4c940acffc7a12b50e117d4a478b587dee076df8). The runner is `langgraph-server/` in minion-meta at `f85fd2f8`.

The work is split in two. **Slice 1** hardens the schedule store and the check on the path that exists today, with no switch. Its image becomes the rollback floor. **Slice 2** moves ownership into the Cordis generation slot behind a switch that changes ownership only. Implementation detail in this spec is limited to slice 1. Slice 2 is stated as requirements and outcomes, and gets its own plan after slice 1 ships.

## What a person sees

An admin activates a flow whose entry is a **Schedule** node in Hub's flow editor. Hub calls `flows.schedule.register` and the gateway fires that flow on its interval.

**Today.** The gateway keeps every activated schedule in one file, `schedules.json`. If that file cannot be read (cut short by a crash during a save, or edited by hand), the gateway starts with no schedules and says nothing. The next activation saves a file that holds only the new flow, and every other scheduled flow on that gateway stops firing while Hub still shows it active. A save that fails for any other reason is also silent: Hub reports the activation as done, and the schedule disappears at the next restart. The gateway also saves values it cannot use, for example `unit: "weeks"`, and quietly treats them as days.

**After slice 1** (no switch; every gateway that runs the new image):

- If the file cannot be read at boot, or is not a plain file, the gateway leaves it untouched and fires no schedule. Activating, deactivating and listing fail with *"Agent Builder schedules are unavailable. Repair the schedule file and restart the gateway."*
- A save writes a complete new file and swaps it in. A refusal before rename preserves the previous snapshot. If sync fails after rename, the gateway reports an unknown outcome and refuses schedule operations for the rest of that boot.
- A registration with an unknown `unit`, a numeric `atTime` or a non-text `flowId` is refused at once with `INVALID_REQUEST`. Nothing is saved.
- A check dispatches only after saving the due time on disk. A refusal before rename leaves it due for the next check. An unknown save fences the store.
- Each saved claim gets at most one scheduler dispatch. The gateway declines runner redirects. Node's HTTP client can still resend a request ([S1-FR-07](#s1-fr-07--what-one-dispatch-guarantees)).

**After slice 2** (switch on, after its own approval): nothing visible changes. Schedules get one owner per gateway process, and shutdown, rollback and in-process restart retire exactly that owner. The admin status (`plugins.config.get`) shows the schedule state.

### Behaviour changes in slice 1

These are deliberate. Each is tested in the [DELTA](#delta-and-verification).

| # | Today | After slice 1 |
| --- | --- | --- |
| B-1 | An unreadable file is read as "no schedules" and overwritten by the next save | The file is kept; all three methods answer `UNAVAILABLE`; no check fires |
| B-2 | A failed save answers `{ ok: true }` and the schedule lives only in memory | The call answers `UNAVAILABLE`. A refusal preserves the snapshot. An uncertain save adopts the renamed snapshot and fences the store |
| B-3 | `register` gives an envelope for some wrong values (`flowId: 0`, `every: "1"`) and saves others (`unit: "weeks"`, `atTime: 2`) | Present invalid fields answer `INVALID_REQUEST`. Omitted required keys keep today's `{ ok: false, reply }` when supplied fields are valid ([truth table](#s1-fr-01--one-entry-validator-and-the-register-truth-table)) |
| B-4 | A check sends due flows even when it cannot save their claim | A check sends only after its claim is saved |
| B-5 | A dispatch follows HTTP redirects and may POST the same body twice | A redirect is logged as a failed dispatch and not followed; transport redispatch is not covered |
| B-6 | Methods called before the `flows-scheduler` service starts use `MINION_STATE_DIR` or `~/.minion`, which can be a different file | Methods answer `UNAVAILABLE` (*"Agent Builder schedules are starting."*) until the service has started |
| B-7 | A symlink or other non-regular file at the schedule path is followed or replaced | It is refused at boot like an unreadable file |
| B-8 | A file the legacy code wrote with a malformed entry (B-3) boots as if valid | It is refused at boot; the [installed preflight](#s1-fr-09--installed-preflight) finds it before rollout |

## Terms

The **gateway** is the minion-ai Node process that serves RPC and sockets. **Hub** is its management app. **Agent Builder** is the bundled `flows` extension (`extensions/flows/index.ts:7-28`). A **schedule** is one entry `{ flowId, every, unit, atTime?, lastFired }` (`scheduler.ts:18-26`). The **schedule file** is `<STATE_DIR>/plugins/flows/schedules.json` (`scheduler.ts:176`). A **check** is one run of `tick` (`scheduler.ts:111-124`), every 60 s (`scheduler.ts:30`). A **dispatch** (or send) is one `fetch` invocation that posts `{ flowId, prompt: "", eventPayload: { scheduled: true } }` to `${FLOWS_RUNNER_URL ?? "http://localhost:2025"}/flows/run-triggered` (`scheduler.ts:95-109`). A **claim** is the saved write of `lastFired = now` that marks a due time as taken. **Armed** means the `flows-scheduler` service has started, the store has been read and the check interval exists. A **generation** is one published value in a Cordis generation slot, with the synchronous disposers that release it (`src/plugins/lifecycle/adapter.ts:3-12`). An **in-process restart** shuts the server down and boots a new one in the same Node process (`src/cli/gateway-cli/run-loop.ts:163-191`). The **rollback floor** restricts each enabled route to digests that can safely use the schedule volume.

## Decisions already made

- **9 December, owner.** Upstream `cordis@4.0.0-rc.15`, Agent Builder as the pilot, data methods first, the relay and schedules later ([spec 162, Alternatives](../162-cordis-gateway-pilot/spec.md#alternatives-considered)).
- **11 December, owner ("yes to all your picks").** Cron stays out of Cordis until cron moves into a plugin. The next Cordis work is Agent Builder: message checking and its own schedules ([spec 169, Decisions](../169-cron-settings-in-place/spec.md#decisions-already-made)). Spec 169's core cron scheduler is not part of this spec.
- **12 December, owner (dispatch).** Finish Agent Builder (message checking and schedules) after the gateway scheduler fix (#417, merged). Cordis stays behind the existing gateway-facing plugin API. Crash handling and a minimal core are first-class requirements.
- **[Spec 162 direction](../162-cordis-gateway-pilot/plugin-direction.md#later-agent-builder-work)** (`plugin-direction.md:79`, `:84`). Before any scheduler replacement, harden both paths: save atomically with writes in order, tell a missing file from an unreadable one, and never erase a bad file by treating it as new.
- **12 December, independent review of `f85fd2f8`.** Pass 1's D-3 (leave the legacy store unchanged) is rejected: Swarm rolls back automatically on failure (`deploy/swarm/stack.yml:85-93`, `:182-190`), so an operator cannot guarantee a repair before rollback to the erasing code. Pass 2 therefore stages the hardened store on the legacy path first (slice 1) and makes the slice 2 switch change ownership alone. D-1, D-2, D-4 and D-5 are accepted with conditions, recorded in [Owner decisions](#owner-decisions).
- **12 December, re-review of `e502347f`.** Product scope and the extension-only persistence-first slice are clean. Seven corrections followed (pass 3): the first-cutover floor became release gate R-1, the dispatch guarantee was narrowed to one scheduler dispatch, and the writer, readiness, validation, tests and preflight were made exact. D-1, D-3, D-4, D-5 and D-8 are settled direction.

## Why schedules first, not message checking

The existing generation slot accepts only synchronous disposers and refuses an async one (`adapter.ts:3-6`, `:51-57`). The scheduler fits it. Its timer is cleared synchronously, its RPC handlers answer within one event-loop turn (`scheduler.ts:127-169`) and a check claims synchronously before it lets each send run detached (`scheduler.ts:111-124`).

Message checking does not fit. Its hook awaits sends and polls for up to `screenWindowMs` (6 s by default) for a handoff to open (`relay/index.ts:248-269`, `relay/types.ts:80-86`). It also starts detached re-pings and suggestion writes that keep the database handle they captured (`relay/index.ts:419-434`, `:584-609`). Moving it needs call leases and a bounded drain the adapter does not have. It is slice 3 in [Direction](#direction-after-slice-2).

## AS-IS

### Startup

1. `startGatewayServer` reads `MINION_FLOWS_LIFECYCLE_PILOT` (`src/gateway/server.impl.ts:490-491`). When it is on, it starts the data-method owner before plugins load (`server.impl.ts:498-503`), registers its close as `flows-data-methods` in phase `durability` with `dependsOn: ["ws-requests"]` (`server.impl.ts:504-512`), and after loading checks the registry holds the owner's handlers (`server.impl.ts:524-526`). Owner startup and its fence are `src/plugins/lifecycle/flows-data-runtime.ts:132-165`; the assertion is `:168-176`. Production runs with that switch on (`stack.yml:14`, `:111`).
2. `loadGatewayPlugins` runs `flows.register(api)`: relay, reactions, data methods, then schedules (`extensions/flows/index.ts:16-26`). `installScheduler` registers `flows.schedule.register`, `.unregister`, `.list` and the service `flows-scheduler` (`scheduler.ts:127-188`).
3. After admission is ready, the `gateway-sidecars` initializer runs `startGatewaySidecars` (`src/gateway/server-core/server-post-listen-lifecycle.ts:132-154`), which calls `startPluginServices` (`src/gateway/server-core/server-startup.ts:387-401`). Services start one after another; a throw is logged and that service is left out of the stop list (`src/plugins/services.ts:49-60`). `flows-scheduler.start` points the store at `ctx.stateDir`, drops its in-memory copy, re-reads the file and arms a 60 s `setInterval` (`scheduler.ts:171-181`).

### Schedule state is a process global

`installScheduler` keeps `{ schedules, timer, loaded, storePath }` on `globalThis["__minion_flows_scheduler_state__"]` (`scheduler.ts:32-48`). Before the service starts, handlers use `storePathDefault()`, which reads only `MINION_STATE_DIR` or `~/.minion` (`scheduler.ts:50-55`). The service uses `STATE_DIR`, which also honours `OPENCLAW_STATE_DIR`, `CLAWDBOT_STATE_DIR` and legacy directories (`src/config/paths.ts:67-118`). When they differ, an early registration goes to the other file. In production the Swarm entrypoint exports `MINION_STATE_DIR=/home/node/.minion` (`deploy/swarm/gateway-entrypoint.sh:38-43`), which both resolvers prefer, so the two paths match there; the running config was not inspected.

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

Slice 1 changes only `extensions/flows/src/scheduler.ts`, one new dependency-free store module next to it, one preflight script, and test support. It adds no core module, no switch and no new method. Its release is gated separately by [R-1](#r-1--first-cutover-rollback-floor-separate-release-gate).

### S1-FR-01 · One entry validator and the register truth table

One function validates an entry for both `register` and boot. An entry is valid when:

- `flowId` is a non-empty string;
- `every` is a finite number (legacy edge values such as `0`, negative or fractional stay valid; `intervalMs` keeps clamping them);
- `unit` is `"minutes"`, `"hours"` or `"days"`;
- `atTime` is absent, `null` or a string (a string that does not match `HH:MM` stays valid and ignored, as `isDue` does today);
- `lastFired` is a finite number (boot only; `register` computes it);
- it has no other keys (the legacy writer never writes others).

A field is **absent** when the request object has no own key for it. An explicit `null` field value is present. Omitted or non-record `params` (including `null`, arrays and primitives) supply no schedule keys. `register` validates the supplied schedule fields in the following order. The stored entry uses only those fields plus the scheduler's `lastFired`, as before. Extra request keys never become stored entry keys.

| Input to `register` | Answer | Disk and memory |
| --- | --- | --- |
| store starting or unavailable | `UNAVAILABLE` with the store's reason | unchanged |
| any supplied schedule field invalid, even if another required key is absent (for example `flowId: ""` or `0`, `every: "1"`, `unit: null` or `"weeks"`, `atTime: 2`) | failed RPC response, `INVALID_REQUEST`, *"Agent Builder schedule is invalid: <field>."* | unchanged |
| supplied fields valid and `flowId`, `every` or `unit` absent, including when `params` supplies no keys | `respond(true, { ok: false, reply: "schedule.register: missing flowId/every/unit" })`, today's envelope | unchanged |
| all required fields present and valid, with `atTime` omitted, `null` or text | save (S1-FR-03), then see S1-FR-05 | per save outcome |

Today's predicate `!flowId || typeof every !== "number" || !unit` (`scheduler.ts:135-138`) gave the envelope for `flowId: ""` or `0`, `every: "1"`, and `unit: ""` or `null`. It gave outer success with a saved entry for `flowId: 5`, `unit: "weeks"` and `atTime: 2`. Each now answers `INVALID_REQUEST` (B-3). Hub still treats the omitted-key envelope as success (`gateway-rpc.ts:92-99`). `unregister` with an absent or non-string `flowId` answers `{ ok: true }` without a save while the store serves, as today.

### S1-FR-02 · Read contract

The store path is `<ctx.stateDir>/plugins/flows/schedules.json`, resolved by the service at start. The pinned Swarm entrypoint exports `MINION_STATE_DIR=/home/node/.minion` (`deploy/swarm/gateway-entrypoint.sh:38-43`), which `resolveStateDir` prefers (`src/config/paths.ts:67-118`). That source gives the path `/home/node/.minion/plugins/flows/schedules.json`. The running config was not inspected. One gateway process writes the regular file on each state volume. External edits require stopping the writer.

| `lstat` of the path at service start | Store state | Methods | Check |
| --- | --- | --- | --- |
| `ENOENT` | serving, no schedules | serve | armed |
| regular file, owned by the effective UID, JSON array of valid entries with no repeated `flowId` | serving | serve | armed |
| regular file that fails to read or parse, is not an array, has an invalid or repeated entry, or is owned by another UID | unavailable | `UNAVAILABLE` | not armed |
| symlink (valid or dangling), directory or other non-regular file | unavailable | `UNAVAILABLE` | not armed |
| any other `lstat` error (for example `EACCES`) | unavailable | `UNAVAILABLE` | not armed |

The store never writes, renames, moves, chmods or deletes a path it refused. Reading a refused regular file may update its access time; nothing else changes. A reason names the class only (`unreadable`, `invalid entry`, `not a regular file`, `owner mismatch`), never the path or contents. Recovery is offline: replace the path with a valid regular file, or remove it, then restart. There is no live re-read (D-4).

### S1-FR-03 · Write contract

A save is synchronous, runs in one event-loop turn, and returns `saved`, `refused` or `uncertain`.

1. **Prepare.** Create missing containing directories with requested mode `0700`. Use `lstat` to obtain the destination's regular-file mode and owner. An absent destination uses `0600`. Refuse a non-regular or foreign-owned destination.
2. **Exclusive temp.** Open `schedules.json.<pid>.<random>.tmp` in that same directory with flags `wx` and initial mode `0600`. Record temp ownership only after open succeeds.
3. **Complete write.** Encode `JSON.stringify(list, null, 2)` as UTF-8. Loop on `writeSync`, advancing by the returned byte count until the whole buffer is written. A zero-progress or failed write is a refusal.
4. **Mode and flush.** Apply the destination's permission bits (`mode & 0o777`, or `0600` for a new file) with `fchmod` after writing. This preserves the mode under a restrictive umask. `fsync` the file descriptor and close it before rename.
5. **Rename.** Rename the temp over the schedule path.
6. **Directory sync.** Open the containing directory, `fsync` it, and close it.

Attempt to close each successfully opened descriptor exactly once, including when a write or sync throws. A close failure before rename is `refused`. A close failure after rename is `uncertain`. An error during cleanup must preserve the primary outcome.

Outcomes:

- A failure through step 5 is **refused**. Close the temp descriptor if acquired and still awaiting its first close attempt. Unlink the temp only if this transaction created it. If unlink fails, log the cleanup failure without paths or contents and leave the orphan out of subsequent reads. The old snapshot, including an absent destination, stays intact.
- A failure in step 6 is **uncertain**. The rename published the new list at the destination. Its survival after host loss is unknown. Apply the fence in S1-FR-04. The temp name was consumed by rename.
- **Saved** means all six steps succeeded.

Durability scope:

- **Process crash.** The destination is either the previous snapshot (possibly absent) or the new complete file. A crash may leave an orphan temp file.
- **Host loss.** A `saved` result is durable on the qualified filesystem when the containing directory and its ancestors were already durable before the save. Saves that rely on directories newly created by this writer carry the process-crash guarantee. Syncing the leaf alone gives no proof about newly created ancestor entries.
- **Platforms.** Qualify this release on Linux with a local filesystem that supports same-directory atomic rename and directory `fsync`. Refuse before writing if ownership cannot be verified. Return `uncertain` and fence if directory open or sync fails after rename, including when the filesystem does not support it.

The existing helper `writeJsonAtomic` (`src/infra/json-files.ts:15-36`) is async, does no `fsync` and swallows `chmod` errors, so slice 1 does not use it.

### S1-FR-04 · Readiness and the uncertain fence

The store has four states: *starting*, *serving*, *degraded* and *unavailable*.

- **Start publishes readiness atomically.** `flows-scheduler.start` reads the store into a local result, then obtains the interval handle. It publishes the map, path, handle and *serving* together after setup succeeds. If the read refuses, it publishes *unavailable* and arms nothing. If setup throws, including in the existing startup log after a handle is obtained, it clears that provisional handle and rethrows without publishing readiness. `startPluginServices` logs the error and leaves the service out of the stop list (`services.ts:49-60`).
- **Before readiness** all three methods answer `UNAVAILABLE` *"Agent Builder schedules are starting."* The legacy `storePathDefault()` is no longer used for reads or writes (B-6).
- **Uncertain fence.** An `uncertain` save on a method or a check adopts the renamed snapshot in memory and sets *unavailable* with reason `save outcome unknown`. All methods refuse and no check dispatches for the rest of that boot. Use the actual service context object as the boot marker. `startPluginServices` creates one context per boot's sidecars start and passes the same object to start and stop (`services.ts:21-29,35-57`, `server-startup.ts:387-405`). The plugin registry can be reused by the loader (`loader.ts:205-221`), so registration and cache rebuild never reset the fence. A repeat or late call with the same context has no effect, including after stop. A fresh process or a clean same-PID gateway boot reconciles from a fresh read and a successful arm. A refused read or failed arm on that boot leaves methods unavailable.
- **Stop** clears the interval only when `stop(ctx)` receives the context that armed that handle. It returns the store to *starting*, or leaves it *unavailable* when it is fenced. A repeated stop or a stop for a different context has no effect. The service remembers the attempted context through stop. A newer context can start after the clean shutdown.
- **Copies.** A method or check builds its next map by cloning each entry it changes. It never mutates an entry the committed map still holds.

**Window kept until slice 2.** The service still stops in the sidecars finalizer behind other services, and a late `start` can run while that queue drains (`services.ts:49-75`, `server-startup.ts:387-405`, `server-post-listen-lifecycle.ts:167-189`). In that window a last check may run. It still saves its claim before it sends, so the window can delay a stop but cannot cause a second dispatch for a saved claim. Admission-time fencing, stale-generation callbacks and dirty-close enforcement are slice 2 (S2-FR-04 to S2-FR-06). A dirty shutdown already prevents in-process restart (`run-loop.ts:163-191`).

### S1-FR-05 · The three methods

Names, parameters and successful payloads do not change.

- `register`: S1-FR-01, then build the next map with today's `lastFired` rule (`scheduler.ts:147-149`), save, and answer by outcome: `saved` commits the map and answers `{ ok: true }`; `refused` answers `UNAVAILABLE` *"Agent Builder could not save the schedule."* with memory unchanged; `uncertain` answers `UNAVAILABLE` *"Agent Builder schedule save outcome is unknown. Restart the gateway."* and fences (S1-FR-04).
- `unregister`: an absent, non-string or unknown `flowId` answers `{ ok: true }` with no save. A known one is saved without that entry, with the same three outcomes.
- `list`: `{ schedules }` from memory while serving or degraded.
- While starting or unavailable, all three answer `UNAVAILABLE` with the store's reason.

### S1-FR-06 · Claim before send

A check runs only while serving or degraded. It takes `now` once, finds due entries with today's `isDue`, builds the next map with cloned entries whose `lastFired = now`, and saves it.

- **saved:** commit the map, set serving, then dispatch each due entry.
- **refused:** commit nothing, dispatch nothing, set degraded. The next check retries; a later saved check returns to serving.
- **uncertain:** dispatch nothing and fence (S1-FR-04). A later boot uses whichever complete file survived.

A dispatch's continuation may only log. It never touches the store or the map.

### S1-FR-07 · What one dispatch guarantees

Within one gateway process and one state volume (the single-writer, process-crash domain):

- **At most one scheduler dispatch per persisted claim.** A dispatch is one `fetch` invocation. It starts only after its claim is saved, and no later check finds that due time due again.
- **No redirect follow.** `fire` passes `redirect: "manual"`. A 3xx answer is logged like any non-2xx answer and not followed. `fire` takes a narrow `{ logger, runnerUrl }` boundary instead of the whole plugin API.
- **Transport redispatch is outside the guarantee (D-9).** Node's `fetch` can resend the same request, for example after a `421 Misdirected Request`. The review observed two identical POSTs on Node v22.21.0 and v26.13.1 with manual redirect handling.
- **The outcome after a claim is unknown.** A crash, graceful exit or forced exit between the claim and the request leaving the process loses that due time, with no replay. A sent request may also never be acknowledged: the receiver replies only after the run ends and has no admission key (`langgraph-server/src/flow/server.ts:142-185`). A slow run can overlap the next interval's dispatch.
- **No application deadline** is added. If one is added later, it must not imply the run was cancelled downstream.

Slice 1 adds no runner receipt, retry, lease or replay.

### S1-FR-08 · Identity and permission unchanged

Dispatches keep today's URL, environment lookup and body, and add no organisation, user or credential. Method permission stays with `authorizeGatewayMethod` at dispatch (`server-methods.ts:279-393`): `operator.admin`, and the `flows.` base-plan prefix lets an admin whose `features` lack `ai` through.

### S1-FR-09 · Installed preflight

- **Artifact.** `extensions/flows/scripts/check-schedule-file.ts` imports `../src/schedule-store.ts` (the repository allows `.ts` import extensions). `schedule-store.ts` imports only `node:` built-ins and uses only erasable TypeScript, so Node can run both from source. The package ships `extensions/` (`package.json` `files`) and the image copies the source tree (`Dockerfile:101`); the extension bundler builds only each extension's `index.ts` (`scripts/build-extensions.ts`), so the preflight runs from source, not from `dist`.
- **Command.** For the pinned Swarm layout, set `schedule_image` to the candidate image by digest and `schedule_volume` to the existing state volume. Run the following before starting its gateway. The base entrypoint runs the gateway as `node` (`docker/entrypoint.sh:90-105`). The Swarm entrypoint and volume mount give the absolute path below (`gateway-entrypoint.sh:38-43`, `stack.yml:42-46`).

  ```sh
  docker run --rm --network none --user node --entrypoint node \
    --mount "type=volume,src=${schedule_volume},dst=/home/node/.minion,readonly,volume-nocopy" \
    "$schedule_image" --experimental-strip-types \
    /app/extensions/flows/scripts/check-schedule-file.ts \
    /home/node/.minion/plugins/flows/schedules.json
  ```

  Pass the service's resolved absolute path. The script classifies that path with the same `lstat` and entry validator as the service, including when parent directories are absent. It writes nothing and prints only the state class and, for a valid file, its entry count.
- **Exit status.** `0` missing or valid; `2` refused (with the class); `64` usage error; `1` internal error.
- **Use.** Verify the existing volume, effective gateway UID and resolved path for the chosen route before running the command. Quiesce every schedule writer, including the interval, and back up the file or record its absence. Keep the writer quiesced through qualification and cutover so the backup and preflight describe the same state. An exit other than `0` blocks cutover. Repair a refused file offline and rerun the preflight.
- **Read compatibility.** Slice 1 writes the same format as `775811576a4`. T-8 (e) proves a frozen copy of the legacy reader reads a slice 1 file with every field. That is a format test only; it does not exercise a runtime or release rollback, which is R-1's job.

### R-1 · First-cutover rollback floor (separate release gate)

Slice 1 depends on release controls to enforce the rollback floor. On a first cutover from an unpatched image, both the running predecessor and Swarm's `PreviousSpec` can be incompatible. The pinned release paths that can start an older image on a schedule volume are:

- Swarm automatic rollback on a failed update (`stack.yml:85-93`, `:182-190`), including through direct stack reapply (`deploy/swarm/deploy.sh:27-30`), which bypasses the update controller;
- the update controller's delivery-recovery restore, which pauses on its own delivery floor and can explicitly restore an older delivery-compatible digest (`deploy/swarm/update-controller.sh:207-259`, `:339-385`, `:410-445`, `:460-482`); its label is unrelated to schedule hardening;
- the slot switch, which restarts the parked digest on a failed health check and whose rollback verb can start it after a successful flip (`deploy/swarm/slot-switch.sh:267-308`).

Before the first slice 1 process can read or write a schedule file, a separately authorized release task must:

1. Record the controlling route for each gateway and volume, and the other enabled start paths. Identify the current digest, Swarm `PreviousSpec` where applicable, and any parked digest that could start.
2. Arm an allowlist of digest-pinned images with verified schedule hardening on every enabled route. Cover failed first boot, explicit fleet restore and any slot that could start. Disable any start path that cannot enforce the floor and record how. A delivery-compatible image or a newer tag alone gives no schedule compatibility evidence.
3. On failure, allow rollback only to a verified compatible digest. If no verified safe fallback exists, pause the rollout and repair forward. Keep unqualified predecessor and parked digests fenced from the volume.
4. Run the S1-FR-09 preflight with a backup copy.
5. Rehearse the named route on a synthetic volume. Start from unpatched predecessors, let the candidate persist a known schedule change or claim, then fail health on first cutover. Capture pause and the retained post-write bytes. Exercise the explicit restore and parked-slot paths, or show they are disabled. Record the commands, outcomes and digests showing that no unqualified process starts on the volume.

The release receipt records the exact enforcing controls, candidate digests, route coverage and rehearsal results before rollout. Controller, slot and Swarm changes require this separate release task. Recovery below the floor stays offline, backed up and separately authorized.

### Slice 1 failure, restart and rollback

| Event | Behaviour | Recovery |
| --- | --- | --- |
| File unreadable, invalid or non-regular at start | unavailable; path unchanged; methods `UNAVAILABLE`; no interval | repair offline, restart |
| `register` with an absent field | today's envelope; nothing saved | caller fixes the call |
| `register` with an invalid present field | `INVALID_REQUEST`; nothing saved | caller fixes the value |
| Refused save on a method | `UNAVAILABLE`; memory and file unchanged | caller retries |
| Refused save on a check | no dispatch; degraded | next check that saves |
| Uncertain save on a method or check | memory adopts the renamed list; unavailable; no dispatch; fence held for this boot | new boot re-reads the file |
| Method before readiness | `UNAVAILABLE` starting | wait for readiness |
| `start` throws (read, arm or the proxy) | nothing published; any partial interval cleared; methods refuse | restart |
| Repeated `start` with the same service context | keep the existing state and interval, including a fence or completed stop | none |
| Shutdown | `stop` clears the interval when the sidecars finalizer reaches it. An initial late start or one last check can run in the existing queue window | next boot re-reads |
| Clean same-PID restart | new service context, including on a registry cache hit. Fresh read and successful arm restore serving | none |
| Crash | no drain; saved claims hold | Swarm restart; boot re-reads |
| Failed first cutover with no verified safe fallback | pause and repair forward | R-1 receipt |
| Any downgrade below the floor | offline, backed up, separately authorized | backup copy |

### Slice 1 success criteria

- **SC-1.** With an unreadable, invalid or non-regular schedule path at start, every `flows.schedule.*` call answers `UNAVAILABLE`, no interval is armed, and the path keeps its identity (device and inode), type, mode and contents after any number of calls and attempted checks. Access time may change.
- **SC-2.** An acknowledged valid `register` produces the expected entry, and an acknowledged `unregister` of a known entry removes it. A fresh process sees both changes. An omitted-key envelope, `INVALID_REQUEST` or refused save preserves the previous snapshot in memory and on disk. An unknown save answers `UNAVAILABLE` after rename. Its in-memory snapshot is fenced and its survival after host loss is unknown. A new boot reads the surviving file.
- **SC-3.** A check whose claim is not saved makes no dispatch. Each saved claim gets at most one dispatch and no redirect follow, across a 307, a held response, a shutdown and both restart kinds. Transport redispatch is outside this criterion (S1-FR-07).
- **SC-4.** Every row of the S1-FR-01 truth table answers as stated and changes neither file nor memory when it refuses. A file with an invalid entry is refused at start and by the installed preflight with exit status `2`.
- **SC-5.** A file written by slice 1 reads back through the frozen legacy reader with the same entries and `lastFired`.
- **SC-6.** A caller without `operator.admin` is refused all three methods with today's error. An admin whose `features` lack `ai` is authorized for all three.

SC-1 to SC-4 specify the gateway's WS answer. Hub skips its `active` write when that answer is an outer error, including `UNAVAILABLE` for an unknown save. It treats the omitted-key outer-success envelope as success. The [Hub caller divergence cases](#hub-callers) still apply. The runner's Hub lookup still ignores `active`.

## DELTA and verification

All tests use temporary state directories, made-up flow ids (`flow-a`, `flow-b`), a loopback receiver (`FLOWS_RUNNER_URL`) and no production host, Hub database or real channel. **Fails first** means the test is committed on `775811576a4` with only fixture and test changes, run, and its failing assertion and cause recorded. **Guard** means it passes before and after. **New** means it covers a function that does not exist on `DEV`. A directory placed at the schedule path is a **synthetic storage fault** the test injects to force a refused save; it is outside the trusted-writer contract on purpose.

### Fixture (test-only, valid on `DEV`)

The child fixture imports nothing that `DEV` lacks.

- **Environment.** The child accepts a state directory from `MINION_STATE_DIR` or `OPENCLAW_STATE_DIR`. Today it refuses to start without `MINION_STATE_DIR` (`flows-lifecycle-child.ts:118-132`); that guard changes to accept either. `HOME` always points at a temporary directory.
- **Barriers.** Keep the existing fully ready helper for existing tests. Add an admission-only path for T-8(d), using a successful WS connect as proof that admission is open. The child reports scheduler start attempted and scheduler start settled (returned or threw) separately. Register IPC and start-gate handling before boot, so the parent can release a held start while startup is pending.
- **Start gate.** The proxied `flows-scheduler.start` (the existing `registerService` proxy, `:58-86`) can await a test-controlled gate before calling the real `start`, or throw instead of calling it. Services start in sequence and each `start` is awaited (`services.ts:49-60`), so the gate holds the scheduler while WS admission is open.
- **Captured timer, per lifetime.** During the synchronous body of the real `start`, intercept `setInterval` and `clearInterval` and restore both in `finally`. Register an inert timer for the captured 60 s callback so elapsed wall time cannot run an extra check. Intercept `clearInterval` again during the synchronous body of the real `stop`. Count arms and matching clears per gateway lifetime and mark each cleared handle inactive.
- **Scoped clock and dispatch count.** IPC `schedule-check { at }` scopes `Date.now` and a delegating wrapper around real `fetch` to the synchronous callback. It restores both in `finally` and returns whether the callback ran and its dispatch count. The wrapper forwards requests unchanged and records settlement of the real promise. Tests that reason about wire requests await a bounded fetch-settlement barrier and record the receiver's requests before asserting their final count.
- **Receiver.** The parent runs a loopback HTTP server that records method, path, body and, on each request, the bytes of the schedule file at that moment. Modes: `ok` (200), `hold` (keep the first response open until released), `redirect` (307 to `/flows/run-triggered-2`). An `afterEach` releases every held response and closes the server, even after a failed assertion.
- **Logger tap.** The child forwards the scheduler's 307 failure log over IPC for T-5.
- **Stop and restart.** IPC `stop` awaits shutdown and returns the summary and per-lifetime timer counters before the parent exits the child. `restart: "fresh"` starts a new child on the same state directory after exit. `restart: "same-pid"` awaits shutdown without exiting, requires `safeForInProcessRestart: true`, and calls `startGatewayServer` again in the same child. Both wait for the next lifetime's start-settled signal before schedule calls. T-7 exercises same-PID with the data pilot off, allowing a cached registry.
- **Seed data.** `flow-a`: `every: 1, unit: "minutes", lastFired: T0 - 2 days` (overdue). `flow-b`: `every: 1, unit: "days", lastFired: T0` (future).

### Tests

Lanes: **E2E** is `vitest.e2e.config.ts`, file `src/gateway/server.flows-lifecycle.e2e.test.ts`. **Ext** is `vitest.extensions.config.ts`, files `extensions/flows/src/schedule-store.test.ts` and `extensions/flows/src/scheduler.test.ts`. **GW** is `vitest.gateway.config.ts`, file `src/gateway/server-core/server-methods.test.ts`. Ext tests of `installScheduler` use a fake plugin API that captures the real handlers and service, and inject only the store's `fs` boundary and a `setInterval` seam.

| Test | Lane | Proves | Steps | On `775811576a4` |
| --- | --- | --- | --- | --- |
| T-1 | E2E | S1-FR-02, SC-1, B-1 | write `[{` to the path; boot; wait for start settled; call all three methods as admin; `schedule-check` at `T0 + 1 day` | **Fails first:** `register` answers `{ ok: true }` and the file is overwritten. Expected: three `UNAVAILABLE`; the check reports no armed callback and the arm count is 0; identity, type, mode and bytes unchanged |
| T-2 | E2E | S1-FR-03/05, SC-2, B-2 | boot with no file; wait for start settled and one `list` answer (both boot readers done); put a directory at the path; `register flow-a`; `list`; remove the directory; `restart: "fresh"`; `list` | **Fails first:** `register` answers `{ ok: true }` and `list` shows `flow-a`. Expected: `UNAVAILABLE` could not save; `list` without `flow-a`; no file after the directory is removed; the fresh child lists nothing |
| T-3 | Ext | S1-FR-02/03 | classify missing, unreadable, invalid and non-regular paths and owner mismatch. Exercise first creation, a short write followed by completion, zero-progress and failed writes, temp collision, fchmod, file and directory open/sync/close faults, rename and cleanup failure. Use a real temp directory with umask `0077` and an existing `0640` file | **New:** exact outcome per S1-FR-03. Complete bytes after partial progress, old bytes after refusal and new bytes after uncertainty. No unlink on collision. One close attempt per acquired descriptor. A cleanup failure leaves an irrelevant orphan. New file mode is `0640` |
| T-4 | E2E | S1-FR-06, SC-3, B-4 | seed both; boot; park the file and substitute a directory (synthetic fault); `schedule-check` at `T0`; remove the directory and restore the exact parked file; `schedule-check` at `T0 + 30 s` | **Fails first:** the first callback initiates a dispatch. Expected: zero dispatches at `T0`; one at the second check. The receiver sees `lastFired = T0 + 30 s` for `flow-a` when the POST arrives. No request for `flow-b` |
| T-5 | E2E | S1-FR-07, SC-3, B-5 | receiver `redirect`; seed `flow-a`; check at `T0`; await real fetch settlement with a 5 s bound, with both receiver routes recording before replying | **Fails first:** the receiver records the redirected POST to `/flows/run-triggered-2`. Expected: one fetch invocation, one POST to `/flows/run-triggered` and the 307 failure log |
| T-6 | E2E | S1-FR-01, SC-2, SC-4, B-3 | start with a known valid snapshot. Try `unit: "weeks"` first, then the old predicate exceptions (`flowId: ""`, `0`, `5`; `every: "1"`; `unit: ""`, `null`; `atTime: 2`) and a combined missing `flowId` plus `every: "1"`. Then omit each required key in turn with the others valid. Send explicit `params: null` and `params: []` over WS. Compare memory and bytes after each response. Register a valid entry and check stored bytes and a fresh boot's read | **Fails first:** `unit: "weeks"` gives outer success and replaces the expected snapshot. Expected: invalid supplied fields give outer `INVALID_REQUEST`. Omitted-only requests and non-record containers give the existing envelope. Valid registration produces the expected disk and reloaded entry |
| T-7 | E2E | S1-FR-04/06/07, SC-3 | receiver `hold`; seed both; check at `T0` and wait for the first request; await shutdown with its response held; restart; check at `T0 + 30 s`, then at `T0 + 61 s`. Run once with a fresh PID and once with the same PID. Obtain both shutdown receipts and release all held responses in teardown | **Guard:** first callback dispatches once; no dispatch at the observation check; exactly one at the next interval. No request for `flow-b`. Each lifetime shows one arm and one clear, with a matching handle |
| T-8 | E2E | S1-FR-02/09, SC-1, SC-5, B-6, B-7 | (a) a valid symlink and (b) a dangling symlink whose target's parent exists: boot, call `register`, check the link and target; (c) an existing `0640` file: `register`, check the mode; (d) `OPENCLAW_STATE_DIR` set, `MINION_STATE_DIR` unset, start gate closed: connect after admission ready, `register flow-a`, release the gate, wait for start settled, `register flow-a` again, check both directories; (e) seed a file with the pinned legacy serialization (`scheduler.ts:69-76`), boot the code under test, register `flow-b`, and read the resulting bytes with the frozen legacy reader | **Fails first** for (a), (b), (d): the link is followed or replaced, and the early call writes under `HOME/.minion`. Expected: (a), (b) unavailable with link and target unchanged; (d) `UNAVAILABLE` starting, then the file under the `OPENCLAW_STATE_DIR` path only. (c) guards mode. (e) guards file format, including entries and `lastFired`, on baseline and implementation heads |
| T-9 | E2E, Ext | S1-FR-04 | E2E: the proxy throws instead of starting. Observe attempt and settlement before calling all three methods and attempting a check. Ext: throw once in `setInterval` before it returns and once in the startup logger after a real captured handle is obtained | **Fails first** (E2E): `register` answers `{ ok: true }` with no interval armed. Expected: E2E three `UNAVAILABLE` starting and no callback. Ext rethrows and never serves. The provisional handle in the post-arm case is cleared once (**New**) |
| T-10 | E2E, GW | S1-FR-08, SC-6 | E2E: all three methods as `operator.read`. GW: `authorizeGatewayMethod` for all three with an `operator.admin` client whose `features: []` | **Guard:** `missing scope: operator.admin` for all three; the GW authorizer returns no error for all three |
| T-11 | Ext | S1-FR-04/06, SC-2/3 | Capture real handlers and timer. Fail only the directory sync once, after a real rename, for a registered `register`, a registered `unregister`, and a due check in separate cases. Read the file and test-only snapshot of the existing shared scheduler state. Invoke the captured check again and all three methods. Repeat `start` with the same context before and after `stop`, then repeat `stop`. Simulate clean same-PID boot using a new context on the same registration and call `stop` with the old context | **New:** both mutations return outer `UNAVAILABLE` outcome unknown. The shared snapshot adopts the renamed entries or claim. No check dispatches once the save is uncertain, no RPC changes either snapshot, and same-context starts leave it fenced. The new start reads the actual bytes and serves. Only the matching stop clears its own interval, once. For the claim case, check again within one interval of the persisted `lastFired` and observe zero dispatches |
| T-12 | E2E | S1-FR-05, SC-2 | Save and remove a known entry, then restart fresh and list. In a separate case, park the saved file, substitute a directory (synthetic fault), call `unregister`, list, and restore the parked file before fresh boot. Also call `unregister` for an unknown id on a valid store and compare bytes | **Fails first** (refused case): legacy answers `{ ok: true }` and removes the entry from memory while the parked bytes still hold it. Expected: successful removal survives restart, refusal answers `UNAVAILABLE` with the prior entry still in memory and after restart, and unknown id is a no-op |
| T-13 | Ext, packed | S1-FR-09, SC-4 | spawn the source preflight command from the worktree and the extracted package. Cases: absent file with absent parents, valid legacy file, `[{`, a `unit: "weeks"` entry, a symlink, a directory, and no path argument | **New:** exit `0` for missing and valid. Exit `2` with the class for the refused paths and `64` for missing arguments. No state changes |
| T-14 | Ext, E2E, Unit | no regressions | existing `isDue` tests, the existing e2e tests, `src/plugins/lifecycle/*.test.ts` (Unit lane) | **Guard** |

T-1, T-2, T-4, T-5, T-6, T-8 (a, b, d), T-9 (E2E) and T-12 (E2E refused case) must be recorded failing on `DEV` for the stated cause before any implementation commit. Keep all five T-8 subcases separately runnable so a failing assertion cannot mask another subcase or guard. The PR body lists each red test with its assertion and each green run with its exit status.

### Exact-head gates (slice 1 implementation PR)

1. **Red receipt.** On a branch at `775811576a4` with only fixture and test changes, run:
   `pnpm exec vitest run --config vitest.e2e.config.ts src/gateway/server.flows-lifecycle.e2e.test.ts`.
   Record the commit SHA, the test ids and each failure cause.
2. **Focused lanes on the implementation SHA**, one at a time, each with its exit status:
   - `pnpm exec vitest run --config vitest.extensions.config.ts extensions/flows/src/schedule-store.test.ts extensions/flows/src/scheduler.test.ts` (T-3, T-9 Ext, T-11, T-13 worktree, T-14);
   - `pnpm exec vitest run --config vitest.gateway.config.ts src/gateway/server-core/server-methods.test.ts` (T-10 GW);
   - `pnpm exec vitest run --config vitest.unit.config.ts src/plugins/lifecycle/` (T-14);
   - `pnpm exec vitest run --config vitest.e2e.config.ts src/gateway/server.flows-lifecycle.e2e.test.ts` (T-1, T-2, T-4 to T-10, T-12, T-14).
3. **Build gates, in this order, never in parallel:** `pnpm baml:generate`, `pnpm tsgo`, `pnpm exec oxlint <touched files>`, `pnpm exec oxfmt --check <touched files>`, `pnpm build`, `pnpm release:check`.
4. **Packed preflight (T-13).** Set `schedule_pack_dir` to a new temporary directory. Run `pnpm pack --pack-destination "$schedule_pack_dir"` and extract the resulting archive there with `tar -xzf <archive> -C "$schedule_pack_dir"`. From outside `node_modules`, run `node --experimental-strip-types "$schedule_pack_dir/package/extensions/flows/scripts/check-schedule-file.ts" <file>` for each T-13 path and once without a path. Record exit statuses and refusal classes. Verify fixture bytes and metadata, allowing read-access time to change. This uses the package's own ESM metadata and source files.
5. **CI.** Record PR CI for the implementation head. Set `schedule_branch` to the pushed implementation branch. Compare `git ls-remote origin "refs/heads/$schedule_branch"` with the implementation SHA, then run `gh workflow run ci.yml --repo NikolasP98/minion-ai --ref "$schedule_branch"`. Check the dispatched run's checkout SHA as well as its run ID and attempt. A `workflow_dispatch` run has no PR base and reaches both full Node test partitions (`scripts/ci-diff-base.mjs:22-29`, `.github/workflows/ci.yml:116-131`, `:408-432`, `:479-491`). Record that each of these commands ran and passed on that SHA.
   - `pnpm baml:generate && pnpm canvas:a2ui:bundle && OPENCLAW_TEST_SHARD=1/2 pnpm test`
   - `pnpm baml:generate && pnpm canvas:a2ui:bundle && OPENCLAW_TEST_SHARD=2/2 pnpm test`
6. **New head, new receipts.** Any new implementation head reruns steps 2 to 5.

Never run root `pnpm test` on the development machine; it runs the full suite and has crashed it.

Slice 1 acceptance requires T-1 to T-14, the gates above, and independent standards and spec review. The owner authorized implementation after the policy decisions are recorded and the spec merges. The owner merges the data-tagged implementation PR. Rollout additionally needs separate R-1 qualification and its receipt.

## Slice 2 · One owner in the generation slot (requirements only)

Slice 2 starts after slice 1 is merged and running. It moves ownership and adds no store behaviour: the store, validator, write contract, claim rule and send contract are slice 1's, shared by both modes. It gets its own plan and tasks.

- **S2-FR-01 · Switch.** `MINION_FLOWS_SCHEDULE_PILOT`, default off, read once at boot, ignored in the minimal test gateway. Independent of `MINION_FLOWS_LIFECYCLE_PILOT`. Off means slice 1's path exactly. Both combinations (schedule only, both on) are tested.
- **S2-FR-02 · Effective enablement.** When `flows` is disabled, denied, not allowlisted, missing or incompatible (`src/plugins/config-state.ts:165-194`, `loader.ts:343-369`), the switch is a no-op. The gateway logs that once, starts no owner and runs no registration assertion. Boot never fails because of an optional plugin's absence (D-6).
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

- Production schedule files were written by the legacy code and probably pass S1-FR-01 and S1-FR-02. This is unverified, because this spec uses no production access. The S1-FR-09 preflight and the R-1 receipt are rollout gates.
- One gateway process owns each state volume (`stop-first`).
- The release envelope is Linux with a local state filesystem that supports same-directory atomic rename and directory `fsync`. A release to a different environment needs its own durability qualification.

## Owner decisions

### Settled by review (no owner choice needed unless the owner wants to reopen one)

| # | Direction | Basis |
| --- | --- | --- |
| D-1 | Schedules first; message checking is slice 3 | They fit the synchronous slot (review passes 1 and 2) |
| D-3 | Harden the legacy store in slice 1, with no switch | Pass 1's "leave unchanged" rejected; pass 2 accepted |
| D-4 | Offline repair and restart; no live re-read method | Accepted in passes 1 and 2 |
| D-5 | Refuse the whole invalid file; never repair or skip silently | Accepted with the shared validator and preflight |
| D-8 | Methods refuse until the scheduler has started | Re-review: the small safe boundary for slice 1 |

### Approved on item 130

| # | Owner selection | Approved policy |
| --- | --- | --- |
| D-7 | **Require safe rollback** | Approves [R-1](#r-1--first-cutover-rollback-floor-separate-release-gate) as policy. Allow only verified schedule-compatible rollback digests and pause for forward repair when no verified safe fallback exists. Actual release needs separate authorization, qualification and its receipt. Recovery below the floor stays offline, backed up and separately authorized |
| D-9 | **One scheduler dispatch** | At most one scheduler fetch invocation per persisted claim. Decline redirects. HTTP transport redispatch is outside the guarantee ([S1-FR-07](#s1-fr-07--what-one-dispatch-guarantees)) |

The owner also selected **Merge and build after policy choices are recorded**. Merge the spec before dispatching gateway slice 1. The implementation keeps its own evidence and owner merge gates.

### Deferred to slice 2's own approval

| # | Decision | Recommended default |
| --- | --- | --- |
| D-2 | Separate default-off switch for slice 2, or reuse `MINION_FLOWS_LIFECYCLE_PILOT` | **Separate, default off**; test both combinations |
| D-6 | Slice 2 with `flows` disabled, denied, not allowlisted, missing or incompatible | **No-op, logged once**; never block boot |

## Review dispositions (pass 3)

Re-review of `e502347f`: product scope clean; seven findings.

The independent review of `80bc0c3f4505bfca172d2bebfa4febd6cf757cf1` cleared product scope and design for the owner decision and cleared verification planning with minor clarifications. This revision records the owner selections and those clarifications. Verification execution remains pending.

| Finding | Disposition | Where |
| --- | --- | --- |
| 1 · rollback floor at the wrong control point, first cutover missed | Accepted. The floor is now a separate release gate armed before the first hardened process touches state, covering Swarm rollback, the update-controller restore and the slot switch, with pause and forward repair when no compatible predecessor exists and a synthetic failed-cutover rehearsal. Controller and slot changes stay out of slice 1's PR | R-1, D-7, failure table |
| 2 · one fetch is enforceable, one POST is not | Resolved by the D-9 selection. At most one scheduler dispatch per persisted claim, with redirects declined, HTTP transport redispatch outside the guarantee, and no application deadline | S1-FR-07, SC-3, B-5, T-5, D-9 |
| 3 · writer durability and cleanup incomplete | Exclusive temp ownership, complete write, mode application and one close attempt per descriptor. Preserve refusal before rename and uncertainty after rename. Bound host-loss durability to established directories on the qualified Linux filesystem. SC-1 tracks identity, type, mode and contents | S1-FR-03, SC-1, T-3 |
| 4 · readiness and uncertain fence need causal evidence | Publish after read and arm, clear a provisional handle on failure, clone edited entries, and hold the fence across repeated starts. A new service context renews the read even when registration is cached. The fixture exercises real handlers and checks. Slice 1's late start and stop window remains explicit | S1-FR-04, T-9 Ext, T-11 |
| 5 · absent vs malformed and Hub wording | Omitted required keys alone keep the legacy envelope. Present invalid values, including required `null`, return outer `INVALID_REQUEST`. SC-2 specifies each operation and the unknown outcome. Preflight uses the service's UID and resolved path | S1-FR-01, B-3, SC-2, S1-FR-09 |
| 6 · several red/green receipts not executable | Accepted. Fixture gains state-dir choice, admission/start-attempted/start-settled barriers, a start gate, stop-scoped clear capture per lifetime, receiver file snapshots and teardown, a logger tap and a safe same-PID restart. T-1, T-4, T-5, T-6, T-7, T-8 (d), T-9 rewritten; T-10 split into WS scope denials and a GW authorizer guard with `features: []`; unregister covered (T-12) | Fixture, T-1 to T-12 |
| 7 · preflight lacks a runnable artifact contract | Specify the candidate-image invocation, source module resolution, refusal exit code and the worktree and packed-artifact cases. The extensions command lists both test files | S1-FR-09, T-13, gates 2 and 4 |

## Review dispositions (pass 2, kept for history)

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
| 9 · anchors and gate mapping | Accepted. The anchors, lanes and receipt requirements were corrected. The earlier description of T-8(e) as a real-boot check is superseded. Its receipt proves file format compatibility through the frozen reader | AS-IS, T-8(e), Exact-head gates, checklist |
