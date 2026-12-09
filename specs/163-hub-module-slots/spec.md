# Feature specification: Hub modules as plugins: slots, synergies and live changes

**Feature branch** `NikolasP98/hub-module-slots-spec` · **Created** 2026-12-09 · **Status** Draft, pass 1

## 0. Product

When CRM and POS are enabled, staff who can read both see POS purchases on a CRM contact. Add low-stock information to a ticket without making checkout depend on the presence of a badge. Module changes become visible in open tabs without a full reload. Keep existing routes, entitlements, and data ownership. [Gateway spec 162 draft](https://github.com/NikolasP98/minion-meta/pull/1227) defines the provider boundaries and one identity for plugins with both halves. This spec owns the Hub composition, not another browser execution engine.

## User scenarios & testing

1. **P1 · Read purchases in CRM.** With the experiment enabled and both modules allowed for the viewer, open a contact and select **Purchases**. Show the permitted paid POS tickets for that contact, with empty, pending and unavailable states. A CRM-only viewer sees no tab or serialized purchase data. A POS-only viewer cannot open the CRM contact.
2. **P2 · Change availability while tabs are open.** When an admin disables POS, remove its CRM tab, navigation and background requests. Keep the CRM contact stable and move focus to its first permitted tab. If a viewer is on a disabled POS route, clear its data and redirect to an allowed app landing, showing a localized explanation. Warn the admin locally before disabling when their own form has edits. Do not trap a remotely revoked browser behind an unsaved-change confirmation or autosave a denied form.
3. **P3 · Show stock context in checkout.** When stock is available and viewable, a POS item line can show a low-stock badge. If the integration is off or stale, omit the badge or show an unavailable state for authorized readers. Existing stock validation and checkout rules still apply. The badge is not a reservation or an override.

### Edge cases

An old fetch resolves after an org switch. The Broadcast is lost or reordered. A contributor throws or its chunk fails to load. An admin retries an install. An edit is in flight when access is revoked. In all cases the current server-authorized snapshot wins. Drop stale responses, deny new protected operations, and isolate unavailable optional UI from its host screen. Keep existing core-required dependencies, including POS appointments requiring POS and Scheduling.

## Requirements

### AS-IS · pinned evidence

Hub was read at [`origin/master` `53960aa1d8a94baaab60d0d067d892d062089fdc`](https://github.com/NikolasP98/minion_hub/tree/53960aa1d8a94baaab60d0d067d892d062089fdc). Gateway plugin contract baseline is [`origin/DEV` `09797d541da2405d96db6ad5acabbf0433aa58ef`](https://github.com/NikolasP98/minion-ai/tree/09797d541da2405d96db6ad5acabbf0433aa58ef).

- The business routes are compiled into one SvelteKit build, not necessarily one chunk. `src/lib/modules/sdk.ts` supplies `defineModule` for client-safe metadata, prefixes, `requires`, and tables. Only stock uses the fact/definition split here. `availability.ts` mixes declared and inline entries, `apps.ts` maps Clinic/Extras membership, `src/lib/nav/` builds nav, and `src/server/services/{modules,org-apps}.service.ts` own the `app_modules` and `org_apps` persistence. Some modules have no independent toggle today. Do not model every app as installed per module when the current authority is at app level.
- `src/server/modules/sdk.server.ts` declares server-only datasets and cross-module links, with `stock.server.ts` a concrete implementation. Most existing integrations are still direct. A lexical scan of the ten business domains found **140 distinct source-file → module-path imports across 76 files and 24 directed domain pairs**. Count literal `from`/side-effect/dynamic imports using `$lib` and `$server` in tracked `.ts`/`.svelte`, excluding `.test`, `.spec`, `.stories`. Assign domain by the first path segment or its service/file prefix under business routes/API, components, module/state and server service/module folders. Normalize `fin`/`finance`→`finances`, `socials`→`ads`, `membership`→`memberships`. This excludes relative imports, schema joins, transitive imports and RPC wiring. Examples are POS → Scheduling (55), Scheduling → POS (8), POS → Stock (8), and CRM → Scheduling (3). `BookingEditForm.svelte` imports the POS customer picker, `SellableWizard.svelte` imports stock and scheduling components, and CRM `[contactId]/+page.server.ts` directly loads foreign datasets. Some shared code belongs in neutral libraries rather than in slots.
- `src/lib/plugins/{slots.ts,PluginSlotHost.svelte,PluginIframe.svelte}` render gateway plugin iframe occupants for `settings.plugins`, `dashboard.widget`, `workforce.sidebar` and `plugins.controlCenter`. Keep this path compatible. The reusable org Broadcast multiplexer in `src/lib/realtime/org-events.ts` subscribes privately to `org:<id>:events`. Its existing typed event is `message.committed`, not a module revision. This is not a claim that Hub has no other realtime (e.g. gateway WS). No current module-state Broadcast was found in the module/app writers.

### What DeepSeek Harness adds

Read-only inspection of [DSH `9c2670d3bce5275e0d1610272958121af87787bb`](https://github.com/deepseek-ai/deepseek-harness/tree/9c2670d3bce5275e0d1610272958121af87787bb). Paths below are relative to that tree. Use the composition pattern, not its execution or trust model.

| DSH binding | Verified behavior and Hub delta |
| --- | --- |
| Browser lifecycle · `packages/client/web/src/boot.ts`, `packages/client/ui-brand-official/src/client/index.ts` | Browser creates its own Cordis context. The official-brand plugin exports `inject = ['slots']` and `apply(ctx)` and mounts the hero frame and sidebar brand by effect. Hub uses trusted Svelte declarations tied to an org/viewer revision, without importing Cordis in the browser. |
| Typed slots · `docs/subsystems/slots.md`, `packages/client/ui-slots/src/{index,store}.ts` | `SlotMap` defines single/list/keyed/chain/hoc slots and root/session-maybe/session scopes. `register` accepts metadata including order/priority where applicable and returns a disposer. Parent removal withdraws nested contributions. Hub adds typed list/keyed seats beyond the four iframe seats. |
| Domain registries · `docs/subsystems/sidebar-right.md`, `docs/cookbook/adding-a-settings-card.md` | Right sidebar tabs pair an owned tab definition with a keyed renderer. Conversation nodes and settings surfaces use analogous registries. Hub uses declared module contributions and host-owned layout, not ad hoc component imports. |
| Chunk loading · `docs/subsystems/client-modules.md`, `packages/client/modules/src/{index,client/system}.ts`, `packages/client/web/src/platform.ts` | Host publishes `__DSH_BOOT__` and versioned combo/single scripts. Lazy CommonJS factories use a frozen module table with shared React. Hub uses compiled Vite chunks and Svelte primitives, no remote factory/script evaluation. |
| Live graph and trust · `packages/client/hmr/src/{index,events,client/index}.ts` | `/plugins/events` SSE sends an initial `graph`, later `graph`/`rebuilt`; not a `pluginEvents/follow` baseline frame at this pin. The client logs that changes stop if the stream closes. The inspected bundle and SSE handlers have no per-org login/graph check, and the executable loader lacks SRI/CSP enforcement of its own. This does not mean DSH has no API auth or any CSP. It composes one host profile, not one authorized graph per Hub tenant. Hub refreshes a scoped snapshot on reconnect and never hot-loads arbitrary remote code. |

### TO-BE · module SDK contract

**FR-01 · Declare once.** Extend `defineModule` with client-safe named `slots` and `contributes` metadata derived from the same module definition as availability and navigation. Keep caller props, stable IDs, supported version and visibility requirements in neutral contracts. Trusted renderer references resolve through Vite-known lazy import functions, not strings from a tenant. Server loaders and datasets remain in `defineServerModule`; never bring `$server` code into the client manifest. Do not add a second module registry. Existing availability and RBAC are a conjunctive gate, not alternatives.

| Slot family | First contract shape |
| --- | --- |
| `crm.contact.tabs` / `scheduling.appointment.cards` | Keyed tabs or ordered cards receiving immutable scoped record references. Host owns tabs, empty state and focus. |
| `pos.ticket.sections` / `pos.ticket.line.badges` | Ordered extensions receiving validated ticket/line handles, never callback access to the ticket store or money controls. |
| Tables / row actions | Owner-defined typed cell/action slots. Provider action uses its own API and `requireOrgCapability`, not the host table’s permission. |
| Nav / dashboard / command palette / settings | Typed contribution descriptors feeding existing nav and shared UI. Owner controls order, accessibility and action scope. Do not add global wrap/override APIs in this spec. |

`<Slot>` receives typed props, reads the route/layout’s org-viewer snapshot via Svelte 5 context, and filters using a `$derived` view of `$state` owned by that layout. SSR creates context per request, bootstraps exactly its allowed snapshot and hydrates the same list. Host uses keyed instances and `Snippet<Props>`/`{@render}` for composition. Separate async chunk and request cleanup from displayed snippets. Dispose contribution work when the org, viewer epoch, owner or provider no longer matches; stale setters cannot reinsert the old result. Sort by declared order and stable contributor ID. Contributors cannot replace reserved IDs or set host precedence. Isolate a broken chunk or component with an approved local error boundary. Existing iframe seats do not move as part of the pilot.

**FR-02 · Compose without private imports.** POS declares `id = pos.crm.purchases` for `crm.contact.tabs@1`, with `modules = [crm, pos]`, both read grants, and a POS-owned scoped loader. CRM publishes only the slot and a verified contact reference. POS resolves its existing `posTickets.crmContactId` / canonical `partyId` association using the same org and authorized record. No join by phone or name and no unverified caller-supplied party ID. Use `datasetCtx`/`requireDatasetCtx`, `ownerFilter` and field masks for both sides. Read POS in `withOrgCore` using the POS dataset context, not CRM’s. Return a narrow purchase row DTO only after both checks. POS chooses the states that count as paid and preserves void/refund truth. A deep link still runs the POS route guard. CRM remains usable with an empty/absent slot, and POS never imports CRM UI internals. Use the same rule for Stock providing `stock.pos.low-stock` to `pos.ticket.line.badges@1` via stock’s own scoped availability data. No stock permission means no quantity or badge. Host definition types are importable by both, but no hard dependency is inferred from a conditional contribution.

**FR-03 · Live availability and authority.** Write availability/install changes and a monotonic org composition revision in one authorized transaction. After commit, publish `modules.changed` with `{version: 1, revision}` only. No config, permission list, module ID or business payload on the org topic. The browser refetches its own authenticated snapshot on hint, after own mutation, on initial subscribe/rejoin, focus and a bounded 60 s fallback while visible. Coalesce duplicate hints, refuse stale snapshots, and compare `{org, viewerEpoch, revision}` before publishing. If authorization cannot be confirmed after revocation or scope loss, hide affected slots and reject reads/actions pending reconciliation. Show a recoverable unavailable state during transient transport failure. `invalidate`/navigate using approved routes, with independent server checks so a missed hint can never authorize a write. The revision is a signal, not an ACL, and not a replacement for an explicit viewer/entitlement refresh.

**FR-04 · Loading and versioning.** Public business modules remain in the signed Hub build. Use Vite dynamic imports per module or feature cohort, resolving only after the org/viewer is allowed and the slot is visible or requested. Keep facts and server authorization eager but feature renderers lazy. On one equivalent fixture compare cold caches, requested JS transfer size and chunk IDs with and without POS, interaction-to-render on first tab open, and warm revisit. A CRM-only visit must not fetch the POS contribution chunk. A first authorized open may add a request. This is an initial transfer improvement target, not a promise that total build size shrinks. Sharing common primitives can still produce shared chunks. Public compiled code can be cached without private data or entitlements in it. An availability flip is live, deploying a new public version still follows normal Hub rollout.

**FR-05 · One install identity for paired plugins.** Use one logical Hub-owned PostgreSQL install row per `(orgId, pluginId)` with desired and active artifact version, state and grants. `app_modules`/`org_apps` remain built-in entitlement authority, not duplicate artifact records. Reuse the existing org install model where it fits. The manifest names the same stable plugin ID and release version for both halves, plus compatible contract versions and side digests. Hub only reads approved per-org records. A service-authenticated gateway projection resolves the org, target gateway, expected version and grants, verifies its local artifact and reports resulting runtime state. It cannot approve installs. Expose a paired contribution as active only after required halves confirm identity and supported version. On skew keep the last compatible view or mark it unavailable. Gate private deployment, forward-only per-org migration and rollback under the owner-reviewed install spec. Do not store plugin secrets in the manifest.

**FR-06 · Private extension seam only.** Reserve an alternate contribution renderer for a versioned, validated tree from a dedicated credential-free worker. Keep it behind the same scoped slot admission and permission checks. Hub renders only allowed semantic components and brokers authorized operations approved per install. No Svelte components, scripts, custom markup, gateway code, or trusted main-thread execution from private plugins. No worker runtime, procurement of bundles or schema migration in this spec.

### Business module synergy matrix

These are proposed edges, not permissions or promises that integrations exist today. Keep each authoritative record and its write policy together. The contributor presents a projection or invokes a typed service. All optional relationships disappear independently without changing required business rules.

| Module · owns | May contribute to / offer | Uses if enabled and viewable |
| --- | --- | --- |
| CRM · contacts, identity and relationship views | Contact picker contract to POS, Scheduling, Sales and Support | POS purchases, Scheduling appointments and Finance summaries on the contact |
| POS · catalog, tickets, tenders and refunds | Purchases to CRM; checkout links to Scheduling | CRM identity, Stock advisory badge, Membership benefit view |
| Sales · orders and order state | Order summary to CRM; committed order handoff to Finance | CRM identity and Finance invoice status |
| Stock · items, reservations, movements and availability | Low-stock badge to POS; consumption view to Scheduling | POS item linkage and Scheduling demand references, never a second inventory writer |
| Scheduling · bookings, availability and resource allocation | Appointments to CRM; appointment add-ons/context to POS | CRM identity, Team resources, POS product reference and optional Stock consumption projection |
| Finances · invoices, purchases and cashflow | Invoice status to Sales and authorized cashflow to CRM | Sales and POS origin refs, Stock received-item context |
| Team · roster and resource assignments | Availability/resource picker to Scheduling | Scheduling workload aggregate. RBAC authority remains outside presentation contributions. |
| Ads · campaign configuration and attribution view | Aggregate campaign summary to CRM or dashboard | Authorized CRM conversion aggregates only, not customer rows by default |
| Memberships · enrollment and benefit rules | Eligibility view to POS, plan summary to CRM | CRM identity; POS payment reference where the plan contract permits it |
| Support · cases, ownership and status | Open cases to CRM; indicator to authorized dashboard | CRM identity and Sales/POS existing order references |

### Key entities

- A **slot** is an owner-defined data-free extension point and public input shape. A **contribution** identifies its provider, compatible slot version, gates and loader.
- A **composition snapshot** is the authorized list for the current org/viewer epoch at an install/availability revision. A revision receipt says what became active, not which user can see it.

## Success criteria

1. On a seeded synthetic fixture, only a viewer allowed to see both scoped datasets sees Purchases and only their allowed tickets. An unauthorized org, record or unmasked field yields no data in the SSR payload, client cache or request response. With the pilot off, the original route is unchanged.
2. Turning POS off removes its active contribution and clears visible POS data without a document reload. In a connected two-tab fixture it updates within 2 s of the committed hint and a successful authorized read. With a dropped hint, refocus/rejoin restores state on the first successful read, or the visible-tab fallback within 60 s plus read time. A stale response or deep link does not resurrect access.
3. A CRM-only fixture loads no POS contribution chunk. A flagged authorized tab lazy-loads a single contribution generation, and a failure affects only that tab. Store measurement receipts comparing the original and flagged build before claiming byte or time savings.

## Assumptions

Slice 1 is read-only and app-compiled. A toggle or installed-artifact event never changes database policy. DSH’s dynamic graph is design evidence, not a dependency. Framework/compiler and governance are owner constraints, so technical requirements stay explicit in the spec.

## DELTA and verification

| Slice | Proof before release |
| --- | --- |
| 1 · Module SDK slot registry + POS Purchases, FR-01/02/04 | Feature switch defaults off. Real CRM contact host and POS-owned server loader end to end in synthetic fixtures, with the `crm.contact.tabs` contract. Route/loader tests check masking, dual authorization, failed chunk and preserved existing CRM view. Storybook checks absent/empty/populated/denied, keyboard, focus and tokens. Compare imports/transfer through fixture bundles. No live writes or data access. |
| 2 · Live revision, FR-03 | Two orgs/two viewers, admin toggle and install, lost/duplicate/out-of-order hint, auth change, stale browser, existing edits on disabled route, scoped redirect and focus recovery. Check revision only after commit and no sensitive event payload. |
| 3 · Stock badge and slot expansion, FR-01/02 | Add Stock → POS independently. Verify checkout still obeys authoritative validation with or without the badge. Replace one import edge per next module slice; require no new internal cross-module imports in migrated paths. |
| 4 · Shared identity and private renderer contract, FR-05/06 | Test negotiation, expected version/role, failed activation, conflict and stale projection. Reserve only the descriptor binding for private renderers and fail closed for unknown tree versions. Worker runtime needs its own spec. |

For UI implementation use semantic tokens and Hub primitives. Required gates include `bun run lint:design`, `bun run lint:tokens`, `bun run a11y`, `bun run i18n:compile` for new strings, route contract updates where applicable, and focused `bunx vitest run` / `bun run test:storybook`. Preserve localized labels, responsive and focus behavior. Run separate independent standards and spec reviews. Security and data slices require human approval before implementation and at merge.

## Out of scope

No deploy or code change in this spec PR. No runtime loader for third-party JavaScript, browser Cordis requirement, migration of all imports in slice 1, destructive data coupling, live provider credentials, production flags, or replacement of user pages, existing iframe surfaces or gateway runtime. Stage the existing custom pages work separately.
