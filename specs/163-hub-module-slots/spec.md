# Feature specification: Hub modules as plugins: slots, synergies and live changes

**Feature branch** `NikolasP98/hub-module-slots-spec` · **Created** 2026-12-09 · **Status** Draft for independent review

## Problem

CRM already shows what a contact bought. The card reads POS data with CRM permission, and removing a route from navigation does not remove a contribution from an open screen. Hub needs a way for one business module to add to another's UI without either importing the other's implementation or borrowing its data grant.

**Terms.** A **module** is a Hub business domain, such as CRM or POS. An **app** such as Clinic is a bundle of module entitlements. A **plugin** is a separately identified extension, which may run in the gateway or expose a UI in Hub. A **slot** is a named, typed place in a page. The **slot component** renders an authorized contribution. A **contributor** supplies the renderer and owns its server read. The **server contribution resolver** enforces module availability and viewer permission. Neither the browser nor the source page can grant access to the other module's data.

## Goals and non-goals

- Replace the existing contact purchases and offers card with one POS contribution in the existing CRM grid. Keep the card's purpose and require both permissions.
- Update a connected Hub session for its org without a full reload. Prove an independent advisory Stock contribution to the POS ticket line without changing checkout behavior.
- This spec delivers only FR-01–04. The [shared plugin direction](../162-cordis-gateway-pilot/plugin-direction.md) owns segmentation, bridges, install identity, workers and future slots. It lands with [draft gateway spec 162](https://github.com/NikolasP98/minion-meta/pull/1227); see its [relative spec path](../162-cordis-gateway-pilot/spec.md). No browser plugin runtime or business-event dispatcher ships here.

## AS-IS

Hub source at fetched [`origin/master` `53960aa1d8a94baaab60d0d067d892d062089fdc`](https://github.com/NikolasP98/minion_hub/tree/53960aa1d8a94baaab60d0d067d892d062089fdc). Gateway contract read in the companion at [`09797d541da`](https://github.com/NikolasP98/minion-ai/tree/09797d541da2405d96db6ad5acabbf0433aa58ef).

- Hub routes are compiled into one SvelteKit build, not necessarily one chunk. Only Stock uses `defineModule` facts and a concrete `defineServerModule` declaration today. CRM and POS are inline in `src/lib/modules/availability.ts`. The current server SDK supports module metadata, datasets and links, not contribution loaders. `apps.ts` maps app entitlement, `src/lib/nav/` builds nav, and `modules.service.ts` and `org-apps.service.ts` write `app_modules` and `org_apps`. Memberships and Team have no independent module toggle. Keep their existing kind and app rules. POS appointments still requires POS and Scheduling.
- `src/lib/plugins/{slots.ts,PluginSlotHost.svelte,PluginIframe.svelte}` render gateway plugin iframes for `settings.plugins`, `dashboard.widget`, `workforce.sidebar` and `plugins.controlCenter`. `src/lib/realtime/org-events.ts` multiplexes a private `org:<id>:events` channel. Its `message.committed` hint comes from a database trigger, not a `src/server` Broadcast publisher. No module-state Broadcast writer exists today. Module-state reads cache for five minutes with one minute stale-while-revalidate; writers invalidate after commit. Unreadable app state, an absent toggle and unknown module IDs can result in allowed legacy availability. Those defaults are not authorization.
- `crm/[contactId]/PageBody.svelte` renders `CrmNextOffers` in the `offers` cell of `crm-contact-detail-v2`'s `EditableGrid`, only for non-personal orgs. It is not a tab. Its endpoint requires `crm:view`, the applicable contact owner check and POS enabled, but not `pos:view`. The service reads POS tables in the CRM context. The till reads Stock-derived quantities through `listSellables` under POS authority and uses the Stock-enabled flag for display, not `stock:view`.

### Data-boundary inventory

Source paths in the table are in the pinned Hub tree. This inventory follows the touched page/loaders and their directly relevant SQL, schema imports and write services. It is not a claim about every integration across the ten business modules. The lexical [appendix](#appendix--reproduce-the-import-scan) is a separate measurement.

| Boundary and source | Disposition |
| --- | --- |
| CRM → POS purchases/recommendations · `routes/api/crm/contacts/[id]/next-offers/+server.ts`, `server/services/crm-next-offers.service.ts`: raw `crm_contacts`, `pos_tickets`, `pos_ticket_lines` and `fin_products` joins | **Migrate and re-gate in slice 1.** Move the endpoint's business read to POS. Use a verified contact reference from CRM and keep a same-org catalog projection for names. Apply the same gate to bought, suggestions and top-sellers, including switch-off and legacy callers. |
| POS → Scheduling · `pos-accounts.service.ts:listPartyPaidServices` joins booking start into service lines; `routes/(app)/pos/sell/+page.server.ts` fetches resources/event types | **Accept** the existing Scheduling-gated till step and booking link. The purchases card does not expose booking fields or reuse the looser service-line status filter. |
| CRM → Finance and Scheduling datasets · contact `+page.server.ts`, `crm-finance.service.ts`, `scheduling-bookings.service.ts` | **Accept** the separate dataset contexts and Scheduling attendee mask. The purchase card does not reuse those readers. |
| CRM → Scheduling, Ads and Finance milestones · `crm-journey.service.ts:deterministicMilestones` selects bookings, attribution and invoices from a CRM context | **Accept temporarily as legacy only.** The page passes a finance view guard, but the raw booking and attribution reads have no equivalent partner check here. Re-gate those reads in a focused follow-up before moving them to slots. Neither is a POS purchase reader. |
| CRM → linked-record counts · `connections.service.ts` directly imports scheduling schema and Sales/Support reads and joins Stock by party in a CRM context | **Accept** current aggregate counts with the explicit viewable-module filter. For any later contribution, migrate the count to the source module and enforce its record scope, not just the contact page's view. |
| POS → Stock read · till `+page.server.ts`, `pos.service.ts:listSellables`, `lib/pos/sellable-card-fields.ts` | **Accept** the current sellable quantity/tone without `stock:view` as a till exception. **Re-gate** only the new advisory contribution to both grants. Do not expose underlying Stock balances, warehouse records or reorder thresholds through the exception. |
| POS ↔ Stock and Scheduling ↔ POS/Stock · `pos.service.ts`, `stock-accruals.service.ts`, `stock-corrections.service.ts`, `scheduling-bookings.service.ts` | **Accept** stock issue/reserve and booking/sale effects where the caller transaction requires them. Do not replace them with slots or after-commit events. |
| POS/Sales → Finance and POS/Scheduling → package entitlements · `pos.service.ts`, `finance-sync.service.ts`, `scheduling-bookings.service.ts`, `pos-packages.service.ts` | **Accept** current catalog/emission, invoice reconciliation and grant/reversal paths. They implement business invariants, not optional presentation. This spec does not move their tables or invoke them from slots. |

### DeepSeek Harness reference

The pinned [DSH tree `9c2670d3bce5275e0d1610272958121af87787bb`](https://github.com/deepseek-ai/deepseek-harness/tree/9c2670d3bce5275e0d1610272958121af87787bb) demonstrates ownership and live composition. It is React-only and the inspected bundle/graph paths do not provide tenant login isolation or an integrity/CSP policy suitable for Hub. Do not copy its code delivery or runtime trust model.

| DSH facility | What Hub does not have today |
| --- | --- |
| `packages/client/web/src/boot.ts`, `packages/client/ui-brand-official/src/client/index.ts` | A browser Cordis tree mounts and unmounts a client plugin through `inject` and `apply`. |
| `docs/subsystems/slots.md`, `packages/client/ui-slots/src/{index,store}.ts` | Typed registrations return disposers, with single/list/keyed/chain/hoc cardinality and root/session scope. |
| `docs/subsystems/sidebar-right.md`, `docs/cookbook/adding-a-settings-card.md` | Domains can add tabs, settings cards and conversation renderers through named registries. |
| `docs/subsystems/client-modules.md`, `packages/client/modules/src/{index,client/system}.ts` | Versioned combo/single scripts register lazy factories and share React through a frozen table. |
| `packages/client/hmr/src/{index,events,client/index}.ts` | An initial `graph` and later `graph`/`rebuilt` on `/plugins/events` SSE update the UI live. The client does not reconcile after stream loss. |

## Alternatives considered

| Alternative | Trade-off |
| --- | --- |
| Add one `datasetCtx(locals, 'pos')` and another inline section | Cheapest way to fix this one card. The contact page already uses `datasetCtx`, `viewableModules` and `DataSource` degradation; `listPartyPaidServices` is precedent for a POS-owned read. Use that data pattern. An inline renderer still makes CRM import and maintain the implementation of every new contributor. An authorized contribution can instead appear or disappear without editing the page once its slot exists. That serves the owner's goals that plugins “synergize with each other” and that the app is “way more dynamic”. |
| Only neutral shared libraries | Good for pure helpers and shared UI, not a contract for availability, per-viewer admission or removal of a live contribution. |
| Existing iframes | Appropriate for the existing gateway plugin screens. They would add a separate document and keyboard/data boundary inside a card that already belongs in Hub's layout. |
| Browser Cordis and remote chunks | Can reload arbitrary client modules independently but adds lifecycle/runtime and trusted code provenance problems. Built-in contributors need only trusted compiled renderer chunks and live authorization. |

## User scenarios

- **P1 · Read an allowed contact.** A viewer with CRM and POS view sees the one existing purchases/offers card, including its authorized empty state. A CRM-only viewer sees neither the card nor its data. A POS-only viewer cannot open the CRM contact. The layout retains the existing card ID.
- **P2 · Disable POS while two tabs are open.** The CRM card and POS navigation disappear. If the user is on a POS route, clear protected content, then show the same localized unavailable/404 state as the route guard. No document reload, forced redirect or unauthorized autosave. Restoring access does not submit any old edit.
- **P3 · Read an advisory POS badge.** A viewer with POS and Stock view sees a configured low-stock badge on an eligible line. A viewer without Stock view still gets the existing till reading, never the new detail. A missing badge cannot change whether a sale succeeds.

## Requirements

**FR-01 · Declare and resolve slots.** Move CRM and POS to `defineModule` without changing route and nav metadata. Extend that SDK with typed slot/contribution declarations and `defineServerModule` with contribution loaders. The existing declarations feed the one resolver; do not add a second registry. The supported slots are `crm.contact.grid@1` (list of authorized cells, first ID `offers`) and `pos.ticket.line.badges@1` (advisory list). Contribution shapes use immutable record references and versioned props, not access to another module's stores. The server contribution resolver checks known matching definitions, org/kind/app availability, both modules' read permissions and the record before authorizing a loader. The Svelte 5 slot component uses request- or layout-scoped context and keyed, reactive snippets. It renders only an authorized result and owns stable ordering and focus. If the focused card is removed, focus the contact header rather than a tab that does not exist.

**FR-02 · Move the existing card; add an advisory badge later.** Gate the slot renderer with `HUB_MODULE_SLOTS_PILOT` (default off). In both renderer paths, replace the legacy CRM-context purchase read with one POS-owned loader. The old endpoint can forward to the same secured loader for compatibility; it cannot remain a second purchase path. CRM verifies the requested contact with `requireDataset(locals, 'crm')`, `ownerFilter(locals, 'crm')` and `shouldMaskSensitive(locals, 'crm')`. Only it resolves the same-org contact/party association. POS uses `requireDataset(locals, 'pos')` or the non-throwing `datasetCtx`/`readDataset` path and reads in its own `withOrgCore` context. POS has no per-rep owner scope. Limit rows to the verified org and canonical contact ID or verified party ID, keep the card's submitted and non-void catalog-line semantics, and never match by name or phone. Keep purchase output to existing product name/ID, quantity and date. No contact PII, ticket/payment/booking details, margins, other buyer identities or unmasked records. Keep offer aggregates; omit unit price for viewers below the POS sensitive field level. Shared catalog labels used by POS are not a grant to Finance; its availability ID is `finances`, RBAC key `finance`.

In slice 3, Stock contributes a badge for an item mapped unambiguously from the line, using its own scoped balance in the line's authorized warehouse. Low means that the authoritative balance is at or below a non-null item `reorder_level`. Do not interpret the existing display heuristic (10/0) as the policy. The new contribution returns an advisory badge only, not the raw balance or threshold. Without both read grants, an eligible mapping or a fresh Stock result, omit it. Keep the till exception in the inventory. A reaction that must succeed for a sale to succeed stays in the same transaction as the sale. Keep the direct POS/Stock call until the owner asks for POS to run independently of Stock.

**FR-03 · Reconcile live availability.** The Hub server module and app mutation services publish a private `modules.changed` hint (payload `{version: 1}`) to the existing org Broadcast channel after commit and tagged invalidation. Add the server publisher in this slice; do not reuse the message trigger as a publisher. Register a trusted install-finalization writer to emit the same hint when such an install can affect a supported contribution. No install mechanism is built here. A failed invalidation or publish cannot undo the commit; record it, and the fresh-read fallback still converges. A hint is not authority and contains no record, grants, module-state map or user identifiers.

On hint, initial subscription/reconnect, focus, and a successful own change, fetch a `no-store` server-authorized composition snapshot from fresh module/app, membership and RBAC reads, not the existing stale cache. Use the existing fresh authority reader in `src/server/services/fresh-org-authority.ts` and request capability context before dataset helpers so a cached role cannot re-enable the contribution. During a session/org change invalidate pending work and reconcile. Coalesce and cancel superseded requests; reject late results for a replaced request or org. No stored revision unless a test proves an ordering failure the fresh read cannot solve. Use a declared default for a known default-on module only after a successful read confirms the absent toggle; unknown, failed or unreadable authority cannot enable a contribution. A role change removes access at the next fresh reconciliation (or immediately on an observed auth change), and every loader/action rechecks current authority even if the browser missed a hint. If an open route becomes blocked, clear its data and enter the existing route-guard 404/unavailable state. Show a retryable unavailable state on read failure without retaining protected slot data.

**FR-04 · Lazy-load trusted renderers.** Keep built-in modules compiled into Hub. Resolve an authorized contribution's renderer via a build-known dynamic import only when the slot needs it. SSR and hydration agree on the authorized occupants. Do not read a remote script URL or serialize server code. Isolate failed or superseded chunks to the contribution. A flagged CRM-only browser never requests the POS contribution chunk. This can reduce initial transfer for an ineligible viewer and add a request on first eligible use. It does not promise a smaller total build or require a performance harness.

## Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Old endpoint or switch bypasses POS authority | FR-02 makes the gate common to both renderers and the existing endpoint. Check response bodies, SSR and UI, not only slot visibility. |
| Cached or late response restores a removed card | FR-03 uses a fresh read, rejects superseded results and enforces the same gates on every server request. |
| Slot error blocks contact or checkout | FR-01/04 isolate contributors, and FR-02 leaves atomic POS/Stock effects in place. |

## DELTA and verification

| Slice | Requirements | Success criteria |
| --- | --- | --- |
| 1 · CRM/POS SDK migration, server loader and purchases card | FR-01/02/04 | **SC-1:** on synthetic orgs, one card preserves its grid ID, works for a CRM owner with POS view, and displays only the allowed aggregate. Denied role, wrong org, wrong contact or revoked membership yields no protected fields in SSR, the fetch response or retained UI. Check both switch states and direct requests to the former endpoint, including suggestions/top-sellers and masked price. **SC-2:** CRM-only loads no POS contribution chunk. An authorized Storybook or integration fixture mounts it once. Chunk failure, removal and focus recovery leave the other contact cells usable. |
| 2 · Live reconciliation | FR-03 | **SC-3:** from the committed POS disable, both reachable connected fixture tabs remove protected views and clear pending UI data within 2 s. CRM stays mounted; the open POS route and a direct deep link show the guard's 404/unavailable state. With a dropped hint, focus/reconnect clears state on the first successful fresh read. Seed stale cache, duplicate hints, late old-org response and a role downgrade. No denied loader/action may succeed, including a pending edit on the disabled route. Other orgs are unchanged. |
| 3 · Stock → POS advisory contribution | FR-01/02/04 | **SC-4:** badge on eligible balance at/below threshold with both grants. No badge for unmapped lines, unavailable data, disabled Stock or no Stock view. The existing till reading still works for POS-only staff. Inject stock write failure and assert checkout still rolls back together with the related stock effect. |

Use Hub design-system components and semantic tokens. For implementation follow `ui-design-governance` and run `bun run lint:design`, `bun run lint:tokens`, localized-string and accessibility gates, plus focused route and Storybook tests with Bun. Tests use synthetic records only. This document does not implement or run them. Independent standards and spec reviews remain open. Security/data work keeps its human approvals.

## Out of scope

No actual runtime or production-data change in this PR. No worker runtime, shared install/version record, cross-module flow bridge or outbox work. The [direction](../162-cordis-gateway-pilot/plugin-direction.md#synergies-and-bridges) describes reuse of existing notification event storage and reconciliation with the existing per-gateway org disable state. No new permission model, arbitrary remote chunks or migration of all direct imports.

## Appendix · Reproduce the import scan

Run the [attached read-only script](scan-module-imports.py) against a local Hub Git object, for example `python3 scan-module-imports.py /path/to/minion_hub 53960aa1d8a94baaab60d0d067d892d062089fdc`. It reproduced **140 imports across 76 files and 24 directed pairs**. The most common were POS → Scheduling (55), POS → Stock (8) and Scheduling → POS (8). It counts distinct source-file → aliased module-path imports in tracked TypeScript and Svelte files, excluding tests, specs and stories. The result is a lower-bound inventory. Relative imports, SQL, schema table access, transitive wiring and generated calls are not covered by this heuristic.
