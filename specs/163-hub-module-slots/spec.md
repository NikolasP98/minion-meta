# Feature specification: Put the POS offers card in a Hub module slot

**Feature branch** `NikolasP98/hub-module-slots-spec` · **Created** 2026-12-09 · **Status** Draft for independent review

## Problem

CRM already shows what a contact bought, but the card reads POS data under CRM permission. Hub needs one place in the contact grid for a POS-owned card, with both permissions enforced and a way to remove it from an open screen when POS is disabled.

**Terms.** A **module** is a Hub business domain, such as CRM or POS. An **app** such as Clinic bundles module entitlements. A **plugin** is a separately identified extension, such as one of the gateway extensions using iframe slots. An org's **kind** is `business` or `personal` in the existing availability rules. The **module contribution resolver** is Hub server code that decides whether a module may add a card. **Fresh** means read from authoritative tables for the current org/viewer in this request, without cached entitlement or role rows. An **eligible contact** is one the verified viewer may open under CRM scope while CRM and POS are both available and viewable. The **offers card** shows `bought` (what the contact bought) and either `suggestions` (recommendations based on purchases) or `topSellers` (catalog fallback for a contact with no history).

## Goals and owner decisions

- The [owner's spec decision](https://github.com/NikolasP98/minion-meta/pull/1228) on 9 December requires POS view for the offers card. A CRM-only user loses the card unless granted POS view. Keep the existing card ID and user-triggered fetch.
- After the first slot and live on/off are live, choose a second slot between two other modules. Do not pick Stock → POS until the meaning of low stock per POS line is defined.
- Keep the direct POS → Stock call inside the sale transaction. Revisit it only if POS must operate without Stock.
- The [shared plugin direction](../162-cordis-gateway-pilot/plugin-direction.md) owns future slots, paired-plugin identity, bridges and private renderers. See its [draft PR](https://github.com/NikolasP98/minion-meta/pull/1227) before the relative link lands. [Gateway spec 162](../162-cordis-gateway-pilot/spec.md) owns the data-method reload pilot.

## AS-IS

Hub source at fetched [`origin/master` `53960aa1d8a94baaab60d0d067d892d062089fdc`](https://github.com/NikolasP98/minion_hub/tree/53960aa1d8a94baaab60d0d067d892d062089fdc). Gateway contract read in the companion at [`09797d541da`](https://github.com/NikolasP98/minion-ai/tree/09797d541da2405d96db6ad5acabbf0433aa58ef).

- Hub routes are compiled into one SvelteKit build, not necessarily one chunk. Only Stock uses `defineModule` facts and a concrete `defineServerModule` declaration today. CRM and POS are inline in `src/lib/modules/availability.ts`. The current server SDK supports module metadata, datasets and links, not contribution loaders. `apps.ts` maps app entitlement, `src/lib/nav/` builds nav, and `modules.service.ts` and `org-apps.service.ts` write `app_modules` and `org_apps`. Memberships and Team have no independent module toggle. Keep their existing kind and app rules. POS appointments still requires POS and Scheduling.
- `src/lib/plugins/{slots.ts,PluginSlotHost.svelte,PluginIframe.svelte}` render gateway plugin iframes for `settings.plugins`, `dashboard.widget`, `workforce.sidebar` and `plugins.controlCenter`. `src/lib/realtime/org-events.ts` multiplexes a private `org:<id>:events` channel. Its `message.committed` hint comes from a database trigger, not a `src/server` Broadcast publisher. No module-state Broadcast writer exists today. Module/app reads cache for five minutes plus one minute stale-while-revalidate. Role capability rows cache for two minutes plus 30 s stale-while-revalidate. The memory backend is per Hub instance and cannot propagate invalidations to peers. Module writers invalidate after commit. Unreadable app state, an absent toggle and unknown module IDs can result in allowed legacy availability. Those defaults are not authorization.
- `crm/[contactId]/PageBody.svelte` renders `CrmNextOffers` in the `offers` cell of `crm-contact-detail-v2`'s `EditableGrid`, only for non-personal orgs. It is not a tab. `CrmNextOffers.svelte` fetches the data on button click, not on page load. Its endpoint requires `crm:view`, the applicable contact owner check and POS enabled, but not `pos:view`. The service reads POS tables in the CRM context. The till reads Stock-derived quantities through `listSellables` under POS authority and uses the Stock-enabled flag for display, not `stock:view`.

### Data-boundary inventory

Source paths in the table are in the pinned Hub tree. This inventory follows the touched page/loaders and their directly relevant SQL, schema imports and write services. It is not a claim about every integration across the ten business modules. The lexical [appendix](#appendix--reproduce-the-import-scan) is a separate measurement.

| Boundary and source | Disposition |
| --- | --- |
| CRM → POS purchases/recommendations · `routes/api/crm/contacts/[id]/next-offers/+server.ts`, `server/services/crm-next-offers.service.ts`: raw `crm_contacts`, `pos_tickets`, `pos_ticket_lines` and `fin_products` joins | **Migrate and re-gate in slice 1.** Move the endpoint's business read to POS. Use a verified contact reference from CRM and keep a same-org catalog projection for names. Apply the same gate to bought, suggestions and top-sellers, including switch-off and legacy callers. |
| POS → Scheduling · `pos-accounts.service.ts:listPartyPaidServices` joins booking start into service lines; `routes/(app)/pos/sell/+page.server.ts` fetches resources/event types | **Accept** the existing Scheduling-gated till step and booking link. The purchases card does not expose booking fields or reuse the looser service-line status filter. |
| CRM → Finance and Scheduling datasets · contact `+page.server.ts`, `crm-finance.service.ts`, `scheduling-bookings.service.ts` | **Accept** the separate dataset contexts and Scheduling attendee mask. The purchase card does not reuse those readers. |
| CRM → Scheduling, Ads and Finance milestones · `crm-journey.service.ts:deterministicMilestones` selects bookings, attribution and invoices from a CRM context | **Accept temporarily as legacy only.** The page passes a finance view guard, but the raw booking and attribution reads have no equivalent partner check here. Re-gate those reads in a focused follow-up before moving them to slots. Neither is a POS purchase reader. |
| CRM → linked-record counts · `connections.service.ts` directly imports scheduling schema and Sales/Support reads and joins Stock by party in a CRM context | **Accept** current aggregate counts with the explicit viewable-module filter. For any later contribution, migrate the count to the source module and enforce its record scope, not just the contact page's view. |
| POS → Stock read · till `+page.server.ts`, `pos.service.ts:listSellables`, `lib/pos/sellable-card-fields.ts` | **Accept** the current sellable quantity/tone without `stock:view` as a till exception. The proposed Stock badge is not part of this pilot. Do not expose underlying Stock balances, warehouse records or reorder thresholds through the exception. |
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
| Separate live snapshot endpoint | Would duplicate the existing app layout refresh and introduce independent response ordering. Use `depends('app:modules')` in the app layout and `invalidate('app:modules')` on a hint, focus or reconnect. Only the contribution authority reads fresh on that path; legacy route/action gates are unchanged. |
| Browser Cordis and remote chunks | Can reload arbitrary client modules independently but adds lifecycle/runtime and trusted code provenance problems. Built-in contributors need only one compiled renderer and live authorization. |

## User scenarios

- **P1 · Read an eligible contact.** An allowed viewer sees one offers card in the existing grid. Selecting the card's button fetches purchases and suggestions or top sellers for the first time. No POS result is serialized into the load response. A CRM-only viewer gets neither the card nor data from a direct endpoint request.
- **P2 · Disable POS with two contact views open.** Both views remove the POS contribution and discard its pending and displayed results without a document reload. The rest of CRM stays mounted. Existing POS navigation, routes and actions retain their current cache behavior and are not proof of contribution revocation.

## Requirements

**FR-01 · Register one module contribution.** Move CRM and POS metadata into the existing `defineModule` declarations that feed `MODULE_MANIFEST`. Extend those declarations with one typed `crm.contact.grid` module slot and POS's `offers` contribution. Do not create a separate source of truth for built-in ability, availability or nav. Call the new types `ModuleSlotDeclaration` and `ModuleContributionDeclaration`, distinct from the existing iframe `PluginSlot` / `SlotDefinition` / `SLOT_DEFINITIONS`. Those iframe types and occupants do not change. Extend `defineServerModule` with a contribution reader reference. Supply its required `datasets` and `links` declarations (empty where not needed); existing hand-kept POS dataset routing and service reads do not move in this slice.

Resolve the offers cell's occupancy in the CRM contact page load using authorized layout facts and the verified contact. Serialize only occupancy metadata, never the POS result. The contact keeps the `crm-contact-detail-v2` grid and `offers` ID. Statically import the one renderer from its POS contribution declaration. Do not add runtime version negotiation or lazy loading. A Svelte slot renders the authorized occupant with the existing grid and focus convention. If focus is inside a removed card, focus the contact heading.

**FR-02 · Gate occupancy and read on demand.** `HUB_MODULE_SLOTS_PILOT` defaults off. It selects only whether the card mounts through the typed slot or legacy renderer. In both states deny occupancy when either module, view grant or contact scope is missing, so a denied viewer never sees an empty card with a later 403. Both renditions read the same POS endpoint on button click, and the legacy endpoint delegates to the same checked operation during migration. Remove the flag, legacy renderer path and legacy endpoint together after acceptance and caller migration. The canonical POS-owned reader remains.

Use `resolveFreshCapabilitiesReadOnlyInTransaction` from `rbac.service.ts` with the existing scoped read-only repeatable-read authority contract. Add uncached module/app table readers for this path in the same org-scoped transaction. Keep authenticated profile binding, current membership and existing authority/simulation rules. A missing `app_modules` row may mean enabled only for a declared default-on module after a successful read. Empty `org_apps` lacks a Clinic grant and errors deny; do not inherit legacy unchecked app semantics. Unreadable or unknown authority cannot enable a contribution. Both `crm:view` and `pos:view` must pass. Resolve the contact or party in the verified org under the CRM owner's record filter and PII mask before calling the POS read. Scope POS results to the matched contact or canonical party, not a name or phone or a nonexistent POS owner restriction. Use fresh capabilities for record/field rules rather than falling back to a cached helper result.

Preserve submitted, non-void catalog-line semantics. The endpoint rechecks authority at click time before reading and returns only allowed row/aggregate fields. For this pilot, **protected POS fields** are all three `bought`, `suggestions` and `topSellers` payloads for a viewer who lacks either grant, plus POS-sensitive offer prices for a viewer without that field access. No contact PII, tender details, margins, booking fields or identities of other buyers. This is not a new Finance grant (`finances` availability ID, `finance` RBAC key). CRM's existing Finance-scoped journey can still include a purchase milestone; it is not from this POS read and does not become a POS contribution.

**FR-03 · Refresh the app layout on availability hints.** Add `app:modules` to `depends()` in `src/routes/(app)/+layout.server.ts`. Return the contribution's fresh org/viewer availability from that load using the FR-02 readers. The contact page consumes it through `parent()`. Do not add a composition endpoint. Add one app layout subscription to the active org's existing private `org:<id>:events` channel using `org-events.ts`. Subscribe on org change and tear down the old subscription. The layout invalidates `app:modules` on a `modules.changed` hint, focus, initial connection/reconnect or successful own module change. No explicit revision ledger or polling. Do not reuse stale results from an older org, contact or authorization snapshot. Clear card data and invalidate outstanding offers requests when authority is refreshed or the contribution is removed. If a refresh fails, hide the contribution until an authorized read succeeds.

After the authorized `setModuleEnabled` write commits and a bounded attempt to invalidate its cache completes, a server-only scoped publisher sends `realtime.send({version: 1}, 'modules.changed', 'org:<id>:events', true)` through a narrow SQL routine. Derive the topic from the authorized org, not a client channel parameter. Reuse the existing private Broadcast contract, not the message trigger. The hint carries no data, permission or module map. A failed invalidation/send neither undoes the write nor authorizes a stale contribution. `setOrgApp` has no app caller today. App changes, membership/role writes and other out-of-band changes without a hint converge on the next authorized focus/reconnect read, not within the live-hint target. Every new contribution read still checks authority independently.

No new fresh gate for legacy POS routes/actions. In a healthy cache configuration a missed invalidation may leave module/app state stale for its existing five-minute TTL plus one-minute stale window, and capability rows for two minutes plus 30 s. The legacy route guard returns its existing 404 when its own gate sees the disable. Do not add a client redirect or promise immediate deep-link or action denial from the contribution's Broadcast.

## Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Legacy renderer or endpoint leaks the same data | FR-01/02 apply the same occupancy and read rules in both switch states and for direct requests. |
| A refresh lands after an org or role change | FR-03 remounts or clears protected state and discards responses for the old scope. Test denied authority while legacy caches still contain an allow. |
| Reading recommendations on every load adds cost | Resolve occupancy only on layout/contact load; run the co-buyer query on an authorized click. |
| A live UI refresh is mistaken for atomic checkout or instant route revocation | Neither the POS–Stock save nor legacy route/action enforcement changes. |

## DELTA and verification

| Slice | Requirements | Success criteria |
| --- | --- | --- |
| 1 · CRM/POS SDK declarations, slot and offers read | FR-01/02 | **SC-1:** preserve the grid/card ID and mount it once for a synthetic eligible viewer in either switch state. No POS purchase query or payload on SSR even for an allowed viewer. A click returns the permitted aggregate from the POS endpoint. Wrong org, wrong contact owner, disabled module, denied POS view or revoked membership returns no protected POS fields through either endpoint and hides the card on the next fresh load. A reduced field grant hides sensitive prices. Do not count Finance-scoped journey milestones as POS output. The removal path restores focus and leaves other CRM cells usable. |
| 2 · Live reconciliation | FR-03 | **SC-2:** within 2 s of a committed POS disable in a connected healthy two-tab fixture, both contact views remove the offers card and discard its data even when cache invalidation is forced to miss. In-flight responses cannot restore it. The contribution endpoint denies fresh post-commit requests. Test legacy gates separately: with fresh fills after the configured stale windows (module/app up to 6 min, roles up to 2 min 30 s), a disabled POS deep link follows the existing 404 rule; no immediate denial is expected while those legacy gates serve stale cache. A dropped hint, out-of-band app change or role downgrade reconciles the contribution on the first successful focus/reconnect read. Other orgs are unchanged. |

For implementation follow `ui-design-governance`. Use Hub primitives and semantic tokens. Run `bun run lint:design`, `bun run lint:tokens`, localized-string, accessibility and focused route/Storybook tests. This PR uses no production data and does not run the future implementation tests. Independent standards and spec review remain open.

## Out of scope

Immediate legacy route/action revocation, a second slot, Stock badges, runtime slot versioning, lazy chunks, remote scripts, new installation or worker paths, and changes to business write transactions. No runtime, production-data or merge action in this PR.

## Appendix · Reproduce the import scan

Run the [attached read-only script](scan-module-imports.py) against a local Hub Git object, for example `python3 scan-module-imports.py /path/to/minion_hub 53960aa1d8a94baaab60d0d067d892d062089fdc`. It reproduced **140 imports across 76 files and 24 directed pairs**. The most common were POS → Scheduling (55), POS → Stock (8) and Scheduling → POS (8). It counts distinct source-file → aliased module-path imports in tracked TypeScript and Svelte files, excluding tests, specs and stories. The result is a lower-bound inventory. Relative imports, SQL, schema table access, transitive wiring and generated calls are not covered by this heuristic.
