---
id: 2026-12-09-gateway-plugin-changes-without-restart
title: Keep the gateway running through plugin changes
status: draft
created: 2026-12-09
updated: 2026-12-09
repos: [minion, minion_hub]
tags: [infra, logic, security, data]
effort: L
source: owner-request-2026-12-08
---

# Keep the gateway running through plugin changes

## Problem

The owner said on 2026-12-08/09 that “I hate that the gw has to restart with certain changes, and cordis/dsh would solve it. Please really consider what this would save us.” The saving is continuity for **every unrelated org** on that gateway. The roughly **4 seconds to listening** reported on one laptop excludes drain time and account and client recovery.

An orderly restart sends `shutdown`, closes Hub operator WebSockets with `1012`, and stops channel account tasks across orgs. Hub reconnects, authenticates again and reconciles reads and chat history. This does not replay the interrupted call or stream. Channel startup recreates enabled account connections. WhatsApp can reuse persisted Baileys credentials if the link and claim are still valid. A logged-out link needs operator action. A fresh PID is usual on an authorized CLI restart, but even the same-PID fallback closes and rebuilds the gateway runtime.

The gateway can wait for active work before a restart, up to a limit. Shutdown aborts remaining chat controllers and clears run and dedupe state. Stored messages remain. Eligible interrupted customer turns get a best-effort resend notice, not automatic resumption. The persisted outbound queue has separate recovery. Cron reloads its definitions and checks for missed jobs. In-memory timeouts, heartbeat ticks and subscriptions do not carry over. A crash skips the drain. Link durability and delivery recovery stay in the [WhatsApp continuity proposal](2026-12-08-whatsapp-persistent-hub-inbox.md).

The [August draft](2026-08-28-gateway-plugin-effect-disposers.md) called the existing reload payoff “~80%” and assumed Cordis would require rewriting extension registrations. The fetched code shows a narrower baseline. An org toggle and opt-in config reads already work live, while global plugin changes still default to restart and the loader has no complete per-plugin teardown. The December goal is to keep the existing extension API and avoid a shared outage on install and activation, then extend that boundary to core services that already have start/stop paths. DSH now gives us source to compare for each of those jobs.

## Fix

**Decision requested.** Spec one pilot with Cordis underneath Minion’s `register(api)`. Keep Minion’s runtime and deploy model. Compare the pilot with Minion-owned disposers on the same tests before committing to a fleet migration.

### Which restarts go away

| Trigger | Today | What removes the restart |
| --- | --- | --- |
| `plugins.orgDisabled` | Hub’s org toggle is already live. | Nothing to remove. Keep the current scope and write path. |
| Other `plugins.*` config | Catch-all restarts in normal `hybrid` mode. `hotReloadConfig` manifests exempt their own config subtree. | **Pilot:** validated reads in place or replace only the affected qualified plugin and its declared dependents. Global policy such as allow/deny and slot changes must reconcile the whole affected set. Unqualified plugins remain restart-only. |
| Install, update or remove a plugin | CLI writes package/config state and tells the operator to restart. A config-triggered restart is not an install transaction. | **Pilot:** first install and remove of a qualified trusted module without reboot. Add explicit, versioned activation with rollback for updates. If code cannot be replaced cleanly in-process, roll an isolated plugin runtime or keep the gateway restart. |
| `gateway.*` config | Usually restarts. `gateway.remote` and `gateway.reload` are exceptions. | Keep listener, bind, TLS and bootstrap changes on the restart path. Future changes may make individual settings live only after proving their ownership and handoff. |
| `discovery` or `canvasHost` config | Restarts. | Later, restart just the discovery advertiser or replace the canvas handler/listener behind a stable route. A change to the shared listener still needs a gateway rollout. |
| Deploy bundled extension code | The image rollout replaces a process even if only `extensions/` changed. | A separately delivered, qualified extension artifact could activate independently. Cordis does not change a Docker rollout into a plugin install. |
| Deploy new core code | Replaces a process. CLI/RPC update can also request a restart. | Keep a graceful rollout. A stable front door and leased channel-account handoff could reduce user-visible disruption, but the old core process still exits. |
| Explicit restart, forced policy, unknown paths | Manual restart and authorized signals exist. A file watcher in `restart` mode restarts on diffs. Unknown paths escalate in `hybrid`. Inline `config.patch`/`config.apply` have their own fallback and `MINION_SKIP_INLINE_HOT_RELOAD`. | Retain an operator escape hatch and conservative default for unknown changes. Add declarations rather than marking unknown config live. |
| Crash | Supervisor can replace the process, but no drain is guaranteed. | No in-process framework removes this restart. Limit process-wide impact with isolation and recover only durable work. |

### Plugin lifetime and a live example

Wrap each trusted plugin generation in its own Cordis context/fiber. Cordis mounts a function or service, waits for required `inject` services and runs the disposers recorded by its effects. Keep Minion’s typed `register(api)` and dispatch. Back every `api.register*`, `api.rpc.define` and `api.on` with an effect that removes only its generation’s contribution. Cover manifest-derived MCP tools and global registries too. Add owned timer, listener and teardown helpers. Make async setup an awaited service start, not a floating promise from legacy `register()`. Keep the gateway HTTP/WS listener, run store, durable schedules and org authorization outside the replaceable contexts.

Serialize changes and validate dependencies and collisions before publishing. Load an immutable, verified artifact into a staging registry, await readiness and publish only after the new generation passes. Pin admitted work to the old generation until it drains. For exclusive resources such as channel sockets or schedulers, use bounded stop/start with a generation fence and retained known-good artifact. On failure restore the last healthy generation or report that the affected plugin is unavailable if restoration fails. Never hide a failed activation by restarting the gateway. External effects and data migrations require their own rollback contract.

**Before.** Org A’s admin re-enables a globally installed appointment helper while a WhatsApp chat and agent run are live. Hub persists the org toggle and calls `plugins.org.set`. Neither connection drops. If the helper has never been loaded, an operator first installs and enables it globally. That path needs a reload of the gateway under the normal policy, even though only A wants to use it.

**After.** For the missing helper, stage and activate a qualified version explicitly for A, with unentitled orgs denied before publishing. Keep the same WhatsApp socket, Hub WebSocket and agent run ID. A’s next eligible dispatch sees the helper, B’s does not, and the running turn keeps its original tool set. For a helper already loaded, the org toggle stays a policy write. If activation fails, A sees the error and B keeps serving. This example does not promise an uninterrupted socket when replacing the WhatsApp adapter itself.

### Core services to move next

Treat an existing config hot action as a starting point, not as evidence that source code can be replaced. Sizes are physical TypeScript lines in the named paths, not deletion estimates.

| Order | Boundary in the gateway | First proof |
| --- | --- | --- |
| 1 | Heartbeat, `src/infra/heartbeat-{runner,wake}.ts` (~1.9k). Keep `updateConfig` for a pure config change. | No duplicate wakes or lost accepted work after reconfiguration. |
| 2 | Cron, `src/gateway/server-core/server-cron.ts` and `src/platform/cron/` (~5.7k). Depends on heartbeat for wake delivery. | A due job fires once across handoff. Durable definitions, receipts and bindings survive. |
| 3 | Gmail watcher and hook config, `src/hooks/gmail-watcher*.ts` and `gmail.ts` (~535 lines for Gmail). Leave shared dispatch mounted. | Only the Gmail watch changes and a failed auth/start leaves the failure visible. |
| 4 | Browser control, `src/gateway/server-core/server-browser.ts` and `src/browser/` (~12.3k). Wrap its stop/start seam first. | Unrelated browser profiles and gateway clients stay usable. State which in-flight browser actions must finish or fail. |
| 5 | Channel accounts, `src/gateway/server-core/server-channels.ts` (~690, excluding adapters). Use the existing `accountId` boundary rather than restarting the whole channel type. | One account reconnects, another org’s socket stays up, and a superseded socket cannot publish. |
| 6 | Discovery advertiser, `src/gateway/server-core/server-discovery-runtime.ts` (~100), then `src/canvas-host/` (~740). | Replace the advertised record or canvas mount without closing the shared listener. |

### What it saves and what it costs

| Area | Candidate saving | What Minion still owns |
| --- | --- | --- |
| Existing plumbing | Inspect ~100 lines of action switches and service branches across `config-reload.ts` and `server-reload-handlers.ts` for replacement by component declarations. **Zero whole files** promised. The two files total 769 lines. | File watching, drift, policy, readiness and restart fallbacks. The 9,066 lines in 52 `src/plugins` files are inventory, not removable code. |
| New lifecycle code | Cordis saves writing a second dependency waiter and effect/disposal engine. A Minion-only version would need per-plugin ownership and teardown, topological start and stop, and the same install transaction. | Both designs need artifact validation, dispatch snapshots, drain/fencing, install with rollback and receipts. Reuse `services.ts` and existing start/stop handles where possible. Unscoped registrations do not disappear by adding Cordis. |
| Migration and tests | Preserve `register(api)` at 168 counted call sites. | Audit 164 timer/listener candidates outside the plugin API and known test support. Some are short-lived or already managed. Test all effect types, partial starts, dependent failure, timeout, collision and repeated unload. |
| Remaining downtime | An unrelated qualified plugin no longer interrupts sockets or running jobs. | Only 20 of the last 300 non-merge commits touched extensions but not `src`. Another 106 touched only `src`, 18 both and 156 neither. That is code churn, not release or restart frequency. No savings claimed for core rollouts, crashes or a socket that the changed component owns. |

### What to borrow from DeepSeek Harness

DSH is MIT. Its base and web overlay each declare 99 named rows in the pinned source. These are declarations, not a count of running plugins. Its web host composes a shared profile, has owner and non-owner Peers, and installed host plugins run in-process outside the workspace sandbox. Its JSON/SQLite storage and React browser host do not supply Minion’s org data model or a Svelte host. The useful parts are lifecycle patterns and individual service interfaces, not a replacement gateway.

| Minion `src` | DSH part | Replacement judgment |
| --- | --- | --- |
| `agents/pi-embedded-runner/run.ts` | `core/agent-loop` | Already has it. Replacing Pi orchestration requires re-proving provider, tool and channel turn semantics. |
| `agents/pi-tools/`, `plugins/registry.ts` | `core/tools`, native/PTC tool executors | Already has it. Borrow ownership and teardown tests, keep Minion contracts and policies. |
| `gateway/sessions/`, `agents/sessions/` | `core/session`, `session/session-persistence-jsonl`, `session-query/session-query-sqlite` | Already has it. Different IDs, log format, scoped history and recovery. |
| `agents/sessions/compaction.ts` | `compaction/compaction-basic`, result pruner and image offload | Already has compaction. Borrow isolated algorithms only after trace parity. |
| `gateway/mcp/` | Base `mcp/mcp-resources`, web `mcp-manager` and `mcp-client` | Web’s outbound MCP client may fill a gap for a new consumer. It does not replace Minion’s authenticated aggregate `/mcp` server. |
| `agents/skills/` | `skill/skill`, `skill/skill-filesystem` | Already has it. Keep workspace, bundled and plugin skill resolution. |
| `platform/cron/` | `schedule/schedule` (web and SDK) | Already has it. DSH delivers to agent sessions, not Minion’s channel/webhook and binding contract. Borrow occurrence tests, not the store. |
| `agents/sandbox/` | `sandbox/sandbox-local`, `sandbox-policy` | Already has it. Local workspace sandbox is not tenant or plugin-host isolation. |
| `agents/subagents/subagent-registry.ts` | `subagent/subagent-spawn-in-process`, `subagent-fork-in-process` | Already has it. DSH’s provider split is a reference, not a replacement for Minion routing, delivery and run tracking. |

No large code deletion is supported by this comparison. Keep a DSH part only if a narrow adapter can replace, rather than duplicate, an existing contract and pass its tests.

### What hot code swap can promise

Cordis core owns effects. Its optional HMR plugin watches paths, evicts affected Node module cache entries, reloads plugin implementations and can escalate host dependencies to a full reload. DSH uses its own `dsh-hmr`: it uses private Node ESM loader internals as well as CJS cache eviction. Its watched-source path attempts a rollback, but profile/package reconciliation can stop the old plugin and leave a failed replacement inactive. Don’t use it as Minion’s install rollback guarantee.

Eviction changes future imports, not existing references. Old closures and module versions can remain reachable through listeners, active calls or imports held by other modules. Cache-busting with import URLs creates separate module instances. Re-evaluation resets the replaced module’s variables, caches and singletons. Config-only remount can leave module globals intact while recreating service state. Keep durable state outside the module. Neither path proves that memory is reclaimed after repeated updates. [Node ESM cache behavior](https://nodejs.org/api/esm.html#urls)

DSH’s base defaults to config-only watching (`root: []`). SDK and ACP disable it so a stdio connection never sees replaced dependencies. Headless also disables it. One-shot execution makes live reload unnecessary in that profile, though its docs give no separate rationale. Use HMR for development. In production, start with config, first activation and removal for qualified trusted packages. Admit code updates only with a versioned handoff that passes rollback and repeated-update tests. Keep source HMR and core upgrades out of the running production process.

### Org scope and private plugins

Cordis v4 `ctx.isolate(name, label)` separates lookups for a named service. A child context can own an org-specific service lifetime, but does not enforce tenant permissions, isolate module globals or restrict Node rights. Keep Hub authorization and row rules, the gateway’s `orgScopeVisible` tags and `plugins.orgDisabled`/account dispatch checks. Those existing checks allow unscoped legacy cases. New tenant-private endpoints, tools and events must require a proven org and installation. Test every entry point rather than inferring permission from the registry or context.

Public business plugins such as CRM, POS and stock keep one shared table set with existing per-org row rules. An org-local custom plugin may have its own tables, and this design does not assume each custom plugin serves hundreds of orgs. Future sharing needs an install record per `(org, plugin)` with active artifact and schema versions. Show a pending-update list and require an authorized approval for each org’s update and any new network grants. Apply each plugin’s ordered forward-only migrations to that org’s own table copy. Activate only after migration and readiness succeed. Use transactional migration and version publication where possible, otherwise a staged copy or backward-compatible expansion with atomic promotion. A failed migration must leave the old version active and its data usable. Never migrate B because A approved.

Private plugin server code never runs as trusted code inside the shared gateway. Prototype its browser half in a dedicated Web Worker on a separate, credential-free plugin origin. Send a bounded UI tree and events over a typed channel. The Hub maps allowed nodes to its own Svelte components and rejects unknown components, props and events. Shopify’s Remote DOM has a Svelte **remote** example, a framework-neutral receiver and React/Preact host packages. No official Svelte host binding was found. A small Svelte adapter is work the Hub must own. Use worker-response CSP with direct egress denied, and broker validated network calls against the host list approved for that plugin install. The broker must check redirects, bound payloads and keep Hub credentials out. If the isolated origin needs a bootstrap frame, it hosts the worker and bridge, not the visible UI. [Remote DOM](https://github.com/Shopify/remote-dom/tree/8d6504993e60433e1366624852cd5b62d20d8bfd) · [Worker CSP](https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Using_web_workers#content_security_policy)

## Proof

- **Gateway** [fetched `origin/DEV` at `05313a0556f53267b8cc973da2b071ff156ed5d4`](https://github.com/NikolasP98/minion-ai/tree/05313a0556f53267b8cc973da2b071ff156ed5d4). Read `src/gateway/config-reload.ts`, `server-core/server-{reload-handlers,close,startup,channels}.ts` under `src/gateway/`, `src/gateway/server-methods/{config,plugins,update}.ts`, `src/cli/{plugins-cli,gateway-cli/run-loop}.ts`, `src/agents/in-flight-turns/recovery.ts`, `src/web/{session,auto-reply/monitor}.ts`, and `.github/workflows/deploy-production.yml`. `src/plugins/{loader,registry,runtime,services,org-enforcement}.ts` show global lifecycle and dispatch. Tools and commands have per-plugin removal helpers, MCP has name-based removal, and the active registry has whole-registry cleanup. There is no general unload or plugin-owned scheduled-job API.
- **Hub** [fetched `origin/master` at `53960aa1d8a94baaab60d0d067d892d062089fdc`](https://github.com/NikolasP98/minion_hub/tree/53960aa1d8a94baaab60d0d067d892d062089fdc). Read `src/routes/api/plugins/[id]/toggle/+server.ts`, `src/server/services/org-config-sync.service.ts`, and `src/lib/services/{gateway.svelte,gateway/chat-rpc}.ts`. Hub writes the org toggle to its DB before RPC and can reconcile the gateway copy later. A pending sync is not a restart.
- **Inventory method.** Count tracked `.ts` excluding `*.test.*` and `*.spec.*`, retaining helpers and fixtures. That yields 2,959 `src` and 593 `extensions` files plus 51 direct extension directories. `git grep` finds 168 literal registration calls, including 12 `api.rpc.define` rather than 11. Raw resource counts are 13 intervals, 60 timeouts, 80 literal `.on(...)`, 21 `addEventListener` and one `process.on`. Of the 175 matches, one double-counts `process.on`, eight are `api.on` and two distinct sites are test support. That leaves 164 candidates, not a full resource census. The last 300 non-merge commits span 2026-07-19 through 2026-12-06, counting path membership per commit.
- **Upstream.** [DSH `9c2670d3bce5275e0d1610272958121af87787bb`](https://github.com/deepseek-ai/deepseek-harness/tree/9c2670d3bce5275e0d1610272958121af87787bb) (`0.2.2-rc.5`), `vendor/cordis/src/{context,fiber}.ts`, `vendor/hmr/src/index.ts`, `packages/boot/hmr/{README.md,src/index.ts}`, and `packages/bundle/{base,headless,sdk-app,acp-app,web-app}/cordis.patch.yml`. [Upstream Cordis `c5ec2ef313be48fae867f44709ff7d1f2366c29e`](https://github.com/cordiverse/cordis/tree/c5ec2ef313be48fae867f44709ff7d1f2366c29e), `packages/core/src/{context,fiber}.ts` and `packages/hmr/`. [npm metadata](https://registry.npmjs.org/cordis/4.0.0-rc.15) lists ~127 kB unpacked and two direct dependencies for upstream core, not the HMR or DSH dependency tree. DSH uses its [scoped Cordis 4.1.0](https://registry.npmjs.org/@deepseek-ai%2fcordis/4.1.0). The reported ~410 MB idle web process was not reproduced.

**Gate before implementation beyond the pilot.** With two synthetic orgs, fake providers and connected Hub clients, exercise the worked example and an affected-account reload. Assert no unrelated reconnect, no missing or duplicate reply/job, stable run ID and dispatch isolation. Compare Cordis and native disposers after failed activation and repeated cycles. Count remaining callbacks, handles and retained generations, and report code added and removed. Before any private plugin shipping, test a Svelte-rendered form and event round trip, grant/revocation, denied network and credential access, invalid UI messages and org switch cleanup. Inject a failed migration and prove both old-version reads and unaffected-org writes. Keep human approval and merge gates for security and data changes.

## Not covered

No arbitrary hot production deploy, automatic resumption of interrupted turns, new protocol, DSH adoption, or private server runtime selection. No production access or runtime, load or isolation claims. The spec must settle the pilot plugin, the threshold for keeping Cordis over native disposers, and the supported update path when an extension cannot drain safely.
