# Feature specification: Put the POS offers card in a Hub module slot

**Feature branch** `NikolasP98/hub-module-slots-spec` · **Created** 2026-12-09 · **Status** Draft for independent review

## Problem

CRM already shows what a contact bought, but the card reads POS data under CRM permission. Hub needs one place in the contact grid for a POS-owned card, with both permissions enforced and a way to remove it from an open screen when POS is disabled.

**Terms.** A **module** is a Hub business domain, such as CRM or POS. An **app** such as Clinic bundles module entitlements. A **plugin** is a separately identified extension, such as one of the gateway extensions using iframe slots. An org's **kind** is `business` or `personal` in the existing availability rules. **Fresh** means read from authoritative tables for the current org/viewer in this request, without cached entitlement or role rows. An **eligible contact** is one the verified viewer may open under CRM scope while CRM and POS are both available and viewable. The **offers card** shows `bought` (what the contact bought) and either `suggestions` (recommendations based on purchases) or `topSellers` (catalog fallback for a contact with no history).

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

Source paths in the table are in the pinned Hub tree. This inventory follows the touched page/loaders and their directly relevant SQL, schema imports and write services. It is not a claim about every integration across the ten business modules. The [Hub import scan](../162-cordis-gateway-pilot/plugin-direction.md#reproduce-the-hub-import-scan) is a separate measurement in the direction.

| Boundary and source | Disposition |
| --- | --- |
| CRM → POS purchases/recommendations · `routes/api/crm/contacts/[id]/next-offers/+server.ts`, `server/services/crm-next-offers.service.ts`: raw `crm_contacts`, `pos_tickets`, `pos_ticket_lines` and `fin_products` joins | **Migrate and re-gate in slice 1.** Move the endpoint's business read to POS. Use a verified contact reference from CRM and keep a same-org catalog projection for names. Apply the same gate to bought, suggestions and top-sellers, in either mount mode. |
| POS → Scheduling · `pos-accounts.service.ts:listPartyPaidServices` joins booking start into service lines; `routes/(app)/pos/sell/+page.server.ts` fetches resources/event types | **Accept** the existing Scheduling-gated till step and booking link. The purchases card does not expose booking fields or reuse the looser service-line status filter. |
| CRM → Finance and Scheduling datasets · contact `+page.server.ts`, `crm-finance.service.ts`, `scheduling-bookings.service.ts` | **Accept** the separate dataset contexts and Scheduling attendee mask. Finance view independently authorizes invoice item names in the Financials card (`crm-finance.service.ts:201–202`); POS view is not required for that Finance read. |
| CRM → Scheduling, Ads and Finance milestones · `crm-journey.service.ts:deterministicMilestones` selects bookings, attribution and invoices from a CRM context | **Accept** these existing reads as legacy, not contributions. Finance view independently authorizes invoice item names in the journey (`crm-journey.service.ts:115`). Booking and attribution reads retain their current scopes. None is the POS offers reader. |
| CRM → linked-record counts · `connections.service.ts` directly imports scheduling schema and Sales/Support reads and joins Stock by party in a CRM context | **Accept** current aggregate counts with the explicit viewable-module filter. For any later contribution, migrate the count to the source module and enforce its record scope, not just the contact page's view. |
| POS → Stock read · till `+page.server.ts`, `pos.service.ts:listSellables`, `lib/pos/sellable-card-fields.ts` | **Accept** the current sellable quantity/tone without `stock:view` as a till exception. The proposed Stock badge is not part of this pilot. Do not expose underlying Stock balances, warehouse records or reorder thresholds through the exception. |
| POS ↔ Stock and Scheduling ↔ POS/Stock · `pos.service.ts`, `stock-accruals.service.ts`, `stock-corrections.service.ts`, `scheduling-bookings.service.ts` | **Accept** stock issue/reserve and booking/sale effects where the caller transaction requires them. Do not replace them with slots or after-commit events. |
| POS/Sales → Finance and POS/Scheduling → package entitlements · `pos.service.ts`, `finance-sync.service.ts`, `scheduling-bookings.service.ts`, `pos-packages.service.ts` | **Accept** current catalog/emission, invoice reconciliation and grant/reversal paths. They implement business invariants, not optional presentation. This spec does not move their tables or invoke them from slots. |

## Alternatives considered

| Alternative | Trade-off |
| --- | --- |
| Add one `datasetCtx(locals, 'pos')` and another inline section | Cheapest way to fix this one card. The contact page already uses `datasetCtx`, `viewableModules` and `DataSource` degradation; `listPartyPaidServices` is precedent for a POS-owned read. Use that data pattern. An inline renderer still makes CRM import and maintain the implementation of every new contributor. An authorized contribution can instead appear or disappear without editing the page once its slot exists. That serves the owner's goals that plugins “synergize with each other” and that the app is “way more dynamic”. |
| Only neutral shared libraries | Good for pure helpers and shared UI, not a contract for availability, per-viewer admission or removal of a live contribution. |
| Existing iframes | Appropriate for the existing gateway plugin screens. They would add a separate document and keyboard/data boundary inside a card that already belongs in Hub's layout. |
| App-layout refresh or a separate snapshot endpoint | The app layout deliberately avoids re-running its full bundle for unrelated changes. An extra endpoint would duplicate the contact load. Reuse the contact page’s existing subscription and `invalidate('crm:contact')` instead. |
| Browser Cordis and remote chunks | Can reload arbitrary client modules independently but adds lifecycle/runtime and trusted code provenance problems. Built-in contributors need only one compiled renderer and live authorization. |

## User scenarios

- **P1 · Read an eligible contact.** An allowed viewer sees one offers card in the existing grid. Selecting the card's button fetches purchases and suggestions or top sellers for the first time. No POS result is serialized into the load response. A CRM-only viewer gets neither the card nor data from a direct endpoint request.
- **P2 · Disable POS with two contact views open.** Both views remove the POS contribution and discard its pending and displayed results without a document reload. The rest of CRM stays mounted. Existing POS navigation, routes and actions retain their current cache behavior and are not proof of contribution revocation.

## Requirements

**FR-01 · Register one module contribution.** Put the `crm.contact.grid` slot ID and POS's `offers` contribution ID in label-free facts created with `defineModuleFacts`. Keep `MODULE_MANIFEST` free of components and message imports. Use a client-only renderer map for the static card import. These are module contribution declarations, not changes to the iframe `PluginSlot`, `SlotDefinition` or `SLOT_DEFINITIONS`. Do not extend `defineServerModule` or migrate existing POS datasets. The POS endpoint imports its own service.

Resolve occupancy in the contact page load. Serialize only whether the verified contact can show the card, never a POS result. Keep the `crm-contact-detail-v2` grid and `offers` ID. If focus is inside a removed card, move it to the contact heading.

**FR-02 · One authorized read.** Move the only caller in `CrmNextOffers.svelte` to the POS-owned endpoint `GET /api/pos/contacts/[id]/next-offers` and remove the old CRM endpoint in the same release. `HUB_MODULE_SLOTS_PILOT` defaults off and selects only whether that card mounts through the slot or directly. Both mounts use the same contact-load gate and button-click endpoint. No slot or card if the viewer cannot read it. Remove the switch and direct mount after pilot acceptance.

Require both module availability and viewer authority in the contact load and again at the POS endpoint. In an org-scoped request, use uncached module/app reads and, for members, `resolveFreshCapabilitiesReadOnlyInTransaction` in the scoped read-only repeatable-read transaction. Preserve current membership and simulation rules. Keep today's authenticated platform-admin bypass of member grants and record restrictions within the resolved org, not a bypass of module availability or tenant scope. After a successful read, a missing toggle for a declared default-on module keeps its default, and an empty `org_apps` remains unchecked as today. If app rows exist, apply the Clinic entitlement. If a required fresh read fails, omit the card and do not return offers.

Members need `crm:view` and `pos:view`. Apply the CRM contact owner rule in the verified org and pass only the resolved contact or party to the POS service. Preserve submitted, non-void catalog-line semantics and the existing response, including catalog prices. POS has no field-level grant. Do not add contact PII, tender details, margins, booking fields or identities of other buyers. The protected POS result is `bought`, `suggestions` and `topSellers`, not existing Finance-authorized invoice items in Financials and the journey.

**FR-03 · Refresh only the contact page.** Subscribe to `modules.changed` beside `subscribeMessageCommitted` in `src/routes/(app)/crm/[contactId]/PageBody.svelte`. Use `subscribeOrgBroadcast` on the same private `org:<id>:events` channel and `invalidate('crm:contact')` refresh on hints, focus and reconnect. Tear down on org change. The contact load rechecks FR-02 to decide occupancy. Do not add an app-layout dependency or new composition endpoint. Consider layout ownership once a second slot needs it.

After `setModuleEnabled` commits, spend at most **250 ms** waiting on cache invalidation before sending `modules.changed` via the existing private `realtime.send` pattern. The server-only scoped publisher derives the topic from the authorized org and sends `{version: 1}`, with no payload from the mutation. Fresh contribution reads do not depend on a successful invalidation. App changes, role edits or out-of-band writes without a hint reconcile on the existing focus/reconnect path. If the contact refresh cannot establish authority, hide the card until a fresh check succeeds. Clear displayed and pending offers when org, contact or authority changes, not on an unchanged refresh. Ignore stale responses for a removed card or earlier scope.

No new fresh gate for legacy POS routes/actions. In a healthy cache configuration a missed invalidation may leave module/app state stale for its existing five-minute TTL plus one-minute stale window, and capability rows for two minutes plus 30 s. The legacy route guard returns its existing 404 when its own gate sees the disable. Do not add a client redirect or promise immediate deep-link or action denial from the contribution's Broadcast.

## Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Legacy renderer or endpoint leaks the same data | FR-01/02 use one occupancy gate and one click endpoint in both switch states. |
| A refresh lands after an org or role change | FR-03 remounts or clears protected state and discards responses for the old scope. Test denied authority while legacy caches still contain an allow. |
| Reading recommendations on every load adds cost | Resolve occupancy only on contact load; run the co-buyer query on an authorized click. |
| A live UI refresh is mistaken for atomic checkout or instant route revocation | Neither the POS–Stock save nor legacy route/action enforcement changes. |

## DELTA and verification

| Slice | Requirements | Success criteria |
| --- | --- | --- |
| 1 · Slot facts, mount and offers read | FR-01/02 | **SC-1:** either mount shows one card with its existing ID for an eligible member. SSR never queries or serializes POS offers. An authorized click returns today's result, including prices, from the one POS endpoint. Wrong org, wrong contact owner, disabled module, denied POS view or revoked membership hides the card and returns no POS result. A scoped platform admin without member grants retains the existing bypass, with disabled modules and other-org contacts still denied. An otherwise eligible org without `org_apps` rows keeps the card. Verify the old CRM endpoint is gone. Finance invoice items remain outside the POS assertion. |
| 2 · Live reconciliation | FR-03 | **SC-2:** in a connected two-tab fixture both contact views remove the card within 2 s of a committed POS disable, even with missed invalidation. A late response cannot restore it. An injected failed refresh hides it until a successful authorized read. Unchanged focus refresh keeps the displayed data and a dropped hint reconciles on focus/reconnect. Verify no app-layout invalidation and no change in other orgs. The endpoint denies fresh post-commit requests. Legacy route/action checks remain outside this bound and use their existing cache windows (module/app up to 6 min, roles up to 2 min 30 s). |

For implementation follow `ui-design-governance`. Use Hub primitives and semantic tokens. Run `bun run lint:design`, `bun run lint:tokens`, localized-string, accessibility and focused route/Storybook tests. This PR uses no production data and does not run the future implementation tests. Independent standards and spec review remain open.

## Out of scope

Immediate legacy route/action revocation, a second slot, Stock badges, runtime slot versioning, lazy chunks, remote scripts, new installation or worker paths, and changes to business write transactions. No runtime, production-data or merge action in this PR.
