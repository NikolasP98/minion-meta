# Feature specification: WhatsApp chat as the WhatsApp plugin

**Status**: Draft. No approval to merge, build or roll out.
**Created**: 2026-12-10
**Pinned sources**: hub `master` `40f9ca8f`, gateway `minion-ai` `DEV` `1e0420dd`, meta `dev` `5e845617`, hub PR #838 head `7d4a46b2`. Hub paths are relative to `minion_hub/`. Gateway paths carry `gw:`.

## Problem

The owner linked a Receive-only WhatsApp account (…663) on a dev gateway in PINONITE and found nowhere to send. Today a person can send only as a reply, and only from two places that were built separately: the CRM contact **Messages** card and the Home **Omnichat** dock. Each has its own thread view and its own hand-built send. Neither can start a chat with a new number, and neither shows which account a reply leaves from. A send that names no account leaves from the gateway's `default` slot. There is no limit on how many numbers an organisation links.

## Owner decisions

Owner, 10 Dec: “First, in dev, implement a whatsapp chat interface (a starter is built and implemented in the crm detail page, but extrapolate it into the "whatsapp plugin", based on the most recent cordis implementation).”

Answers to four choices (owner, 10 Dec):

1. Where it ships: “idk, I just want to see it in prd”. The chat ships to the production Hub and is visible on both build channels. The organisation's WhatsApp module switch is the only on/off. The organisations that are switched on at the first release are chosen at merge time.
2. New chat to a number: “Yes, from the WhatsApp page”.
3. Sending account and plan limit: “It should be very clear what account the message is being sent from. Also, limit whatsapp connections to 1-per org and unlimited for premium orgs.”
4. Gateway order: “Yes, chat first”.

Earlier decisions that still bind:

- “I want PRD to only mix with PRD, and dev, with dev.”
- “I want to feel like whatsapp itself is in the app, working flawlessly; implement the quick-win features first, then lets get more sophisticated.”
- “Excellent state machines and signals/live statuses.” “Excellent plugin SDK use so that the frontend isnt flaky/glitchy.”
- WhatsApp is “a global plugin that should be available at the highest level”.
- 8 Dec ([proposal #1220](../../proposals/2026-12-08-whatsapp-persistent-hub-inbox.md)): one two-pane inbox reused in CRM and Home; unread per staff member; opening a chat sends no blue ticks; a person replying from the Hub pauses the assistant on that chat until handed back.

**Assumption.** One sentence from the owner flips it.

- **A1. WhatsApp is a Hub module that owns the chat.** One conversation component, grown from `ContactChat.svelte` and the dock thread view, is mounted in three places: the module's own page, the CRM Messages card and the Home dock thread view.

## AS-IS

| Area | Behaviour today | Anchor |
|---|---|---|
| Send from CRM | `sendContactMessage` picks the account from `opts.accountId`, else the contact's latest ledger row, else nothing. If nothing, it omits `accountId`. | `src/server/services/crm-send.service.ts:60`, `:88`, `:95` |
| Send from Home dock | `sendConversationMessage` takes the account from the thread's latest row. If that row has no account, it omits `accountId`. | `crm-send.service.ts:123`, `:141`, `:148` |
| Door follow-up | Calls `sendContactMessage` with the candidate's `account_id`. | `src/server/services/doors-followup.service.ts:225-232` |
| Ledger row for a send | The Hub writes it, with the account, because `channels.send` writes none. | `crm-send.service.ts:27-36` |
| Gateway routing | Both sends use `resolveOrgGatewayRpc(orgId)`, which routes strictly by organisation and build channel, with no fallback. | `src/lib/server/gateway-rpc.ts:337-351`, `src/server/services/gateway.pg.service.ts:331-358` |
| Gateway send | `channels.send` reads `channel`, `to`, `text` and `accountId`. It returns `{ok, channel, messageId}` with no declared schema. It does not check the calling organisation. The handler does not read `idempotencyKey` (unverified: the adapter below it). | `gw:src/gateway/server-methods/channels.ts:263-299` |
| Empty account | The WhatsApp outbound path treats a missing account as `default`. | `gw:src/web/active-listener.ts:46-61` |
| Account ownership in gateway config | Config maps channel and account to organisations (`accountOrgs`). | `gw:src/gateway/server-methods/channels.ts:90-91` |
| Receive-only | Stored as `replies: 'none'`. Enforced only on inbound, so manual sends still leave. | `ChannelCard.svelte:268-269`, `gw:src/web/inbound/access-control.ts:170-177` |
| Two chat UIs | CRM: `ContactChat.svelte` posts to `/api/crm/contacts/[id]/message` (`:100`); the composer shows `{#if canSend}` (`:169`). Home: `OmnichatDock.svelte` lists (`:162`), reads the thread (`:221`) and posts to `/api/messages/send` (`:286`). Neither shows the sending account. | as cited |
| Live refresh | Both use `watchMessageChanges` on `message.committed`. It coalesces 100 ms and polls only while not live. Dock fallbacks are 60 s for the list and 15 s for the thread. | `src/lib/realtime/message-refresh.ts:3`, `:41-44`; `OmnichatDock.svelte:30-31`, `:312`; `PageBody.svelte:572` |
| Conversation key | The list is keyed by organisation only. Two accounts sharing a peer merge. A `TODO(handoff)` points to proposal slice 7. | `src/server/services/messages.service.ts:393-399` |
| Gateway on ledger rows | Each ingested row stores `gatewayId`. Reads can filter on it. | `messages.service.ts:79-84`, `:308` |
| Accounts of an organisation | `channels` rows per tenant and gateway, with `accountId` and `replies`. | `src/server/services/channel.service.ts:79-100` |
| Permissions | Reading uses `crm:view` (`OmnichatDock.svelte:74`). Sending maps `/api/crm` and `/api/messages/send` to CRM write. | `src/server/services/rbac.service.ts:868`, `:872` |
| Module switch | An absent `app_modules` row means enabled, for every module. | `src/server/services/modules.service.ts:31` (`isModuleEnabled`) |
| Plans | `org_plans` has at most one row per organisation; no row means Base. The keys are `base` and `premium`. `resolveEntitlements` returns `base` without a lookup while `ENTITLEMENTS_ENFORCED` is not `true`. `lookupPlan` reads the row. | `src/server/db/pg-schema/entitlements.ts:3-10`, `src/server/entitlements/catalog.ts:4-7`, `src/server/services/entitlements.service.ts:39-41`, `:67`, `:82-93` |
| Number claim | `POST /api/gateway/whatsapp/claim` runs `claim`, `release` and the dev-copy actions. A primary claim is one row per number in `whatsapp_number_claims` (gateway, account). A repeat claim by the same gateway and account, or a pairing rename, succeeds. The route has no count limit. | `src/routes/api/gateway/whatsapp/claim/+server.ts:89`, `:179-245` |
| Add a WhatsApp account | Settings → Communications, **Add account**. | `src/lib/components/channels/ChannelsTab.svelte:421` |
| Module slots (spec 163, #838, open) | One slot `crm.contact.grid`, one contribution `offers`. `ModuleSlotId` and `ModuleContributionId` are single-literal unions. The renderer map is client-only and typed `Component<{contactId}>`. `HUB_MODULE_SLOTS_PILOT` defaults off. The card reads on click, with no live data. | #838: `src/lib/modules/sdk.ts`, `src/lib/modules/crm/facts.ts`, `src/lib/modules/pos/facts.ts`, `src/lib/components/modules/module-slot-renderers.ts`, `src/routes/(app)/crm/[contactId]/+page.server.ts` |
| Gateway plugin reload (spec 162) | Slice 1 reloads Agent Builder data methods through a Cordis adapter. The WhatsApp per-number worker is row 2 of the plugin direction (FR-06). | `specs/162-cordis-gateway-pilot/plugin-direction.md`, `spec.md` FR-06 |

Not verified: whether PINONITE owns the dev gateway row that holds …663; the value of `ENTITLEMENTS_ENFORCED` in production; whether the settings module list shows a new toggle without extra code; the adapter's idempotency handling; what the gateway shows a person when a claim is refused.

## TO-BE

### Walk-through

The WhatsApp module is switched on for PINONITE. The owner, on build channel DEV, opens **WhatsApp** from the sidebar. The left pane shows an account filter set to “NIKO · …663” and that account's chats, all from the dev gateway. A list banner reads **Live**. The owner opens a chat. Above the composer it reads “Sending from NIKO · …663 (Receive-only)”. The owner types and presses Enter. The bubble appears at once as **Sending**, then **Sent**, and is labelled with …663. The contact replies on the phone. Within a second the reply appears in the thread, and the chat moves to the top of the list. Nobody refreshes the page. The owner switches to PRD: the same page now lists only the production gateway's accounts and chats. No dev chat appears on PRD, in the CRM or in Home.

### Requirements

- **FR-01 Module.** Add label-free `whatsapp` module facts: app prefix `/whatsapp`, toggle `whatsapp`, off unless its `app_modules` row is enabled. Only this module changes the absent-row default; every other module keeps “absent means enabled”. The page and New chat require the switch and `crm:view`; sending also requires CRM write. Add `/api/whatsapp` to the RBAC write map as CRM. The nav label, page text and errors are localized. The page is the same on both build channels.
- **FR-02 Module off.** An organisation with the switch off sees no WhatsApp nav item, and `/whatsapp` returns the existing module 404. The CRM Messages card and the Home dock keep today's reply-only chat. They use the shared component with its account display (FR-06), and there is no New chat. No host shows an error or an empty frame.
- **FR-03 PRD with PRD, dev with dev.** Every WhatsApp read and send resolves the organisation's gateway for the current build channel. Reads show only rows whose account is one of that gateway's WhatsApp `channels` accounts. A send names one of those accounts or is refused with 403 and a permission message. If the organisation has no gateway on this channel, the page shows the spec 199 “no gateway” hint.
- **FR-04 One conversation component.** `WhatsAppConversation.svelte` (thread, account line, composer, message machine) replaces the thread and composer in `ContactChat.svelte` and in `OmnichatDock.svelte`. It has one send client and one server send service. The list pane is a second component used by the page and the dock.
- **FR-05 Key.** Conversations and threads are keyed by organisation, account, channel and peer. Two accounts sharing a peer stay separate. This resolves the `TODO(handoff)` at `messages.service.ts:399`.
- **FR-06 Sending account is always visible.** Every composer, on the WhatsApp page, in the CRM card and in the Home dock, shows the sending account's label and masked number before and while the person types. It also shows Receive-only when that applies. A thread sends from the account it belongs to. Where the account is not fixed by the thread (New chat, or a CRM contact reachable from several accounts), the person picks it. The pick stays visible in the composer and is not carried silently to another chat. With exactly one account, it is preselected and shown. Each sent bubble shows the account that sent it, from the ledger row's `account_id`.
- **FR-07 Never `default`.** The server send service requires an account. It never omits `accountId` and never falls back to `default`. If no account is named: with one WhatsApp account on the gateway, the service uses it; with several, it returns 409 “choose an account”; with none, it returns 409 “no account”. An automated door follow-up with no account skips with reason “no account”.
- **FR-08 Message machine.** One machine per outgoing bubble, keyed by a client send ID:

  | From | Event | To |
  |---|---|---|
  | — | `submit` | `queued` (bubble shown with its account) |
  | `queued` | `accepted{messageId}` | `sent` |
  | `queued` | `rejected{reason}` (refused before dispatch: 4xx, gateway refused) | `failed` (retry offered) |
  | `queued` | `timeout` or lost response | `unconfirmed` (no automatic retry) |
  | `failed` | `retry` | `queued` (same client send ID) |
  | `unconfirmed` | `committed` (ledger echo with that client send ID) | `sent` |
  | `sent` | `committed` | `sent` (reconcile to one bubble) |

  `delivered` and `read` come with proposal slice 8. An `unconfirmed` bubble resends only on an explicit second click with a warning, until the gateway honours an idempotency key (FR-11).
- **FR-09 Conversation-list machine.** One machine per list (page or dock), driven by the existing `message.committed` hint. No polling is added. The existing fallback in `watchMessageChanges` runs only while not live.

  | From | Event | To |
  |---|---|---|
  | — | `open` / `scopeChanged` (org, build channel, account) | `loading` |
  | `loading` | `fetched` + `subscribed` | `live` |
  | `loading` | `fetched` + subscribe failed | `stale` (fallback refetch) |
  | `loading` | `fetchFailed` | `stale` (empty, retry action) |
  | `live` | `hint` | `live` (one coalesced refetch) |
  | `live` | `channelDown` | `reconnecting` (last list kept) |
  | `reconnecting` / `stale` | `subscribed` | `live` (catch-up refetch) |
  | `reconnecting` | `fetchFailed` | `stale` |
  | any | `visible` | same state, catch-up refetch |

  The banner shows **Live**, **Reconnecting…** or **Last updated hh:mm**. Old responses for a previous scope are discarded.
- **FR-10 Slots.** These are written in spec 163 terms.

  | Slot | Host | Contribution | Props |
  |---|---|---|---|
  | `crm.contact.messages` | CRM facts | `whatsapp` → `chat` | `{contactId}` |
  | `home.dock.thread` | a new Home facts entry with no toggle | `whatsapp` → `chat` | `{conversationKey}` |

  With the module off, each host mounts the same component directly (FR-02), just as #838 keeps a direct mount beside its slot.

  Spec 163 does not yet provide: more than one slot ID and more than one contribution ID; props that differ per slot; a contribution that subscribes to live data and writes (the `offers` card reads on click); and a host that is not a module (Home).
- **FR-11 Gateway send.** Add one typed method `whatsapp.chat.send`. Input: `accountId` (required), `to`, `text`, `idempotencyKey`. The result schema is `{messageId, accountId, to}` or a typed error (`account_not_owned`, `account_not_live`, `invalid_recipient`, `duplicate`). The method refuses an account that `accountOrgs` does not map to the calling organisation. Register it through the plugin `api` so that spec 162's adapter can replace it without a restart. It finds the socket through one lookup (today `requireActiveWebListener`). It holds no socket reference, so the per-number process (spec 162 FR-06) can replace that lookup without changing the contract. `channels.send` stays for other callers.
- **FR-12 Connections per plan.** A WhatsApp connection is a primary claim row in `whatsapp_number_claims` held by a gateway whose `org_id` is the organisation. `base` allows 1 and `premium` allows unlimited. The plan comes from `org_plans` through `lookupPlan`, whatever the value of `ENTITLEMENTS_ENFORCED`.
  - **Enforcement point.** The `claim` action refuses a number this organisation does not already hold when the count is at the limit. It returns `{claimed: false, reason: 'plan_limit', holder: {gateway: 'plan limit', accountId: ''}}`, so an old gateway takes its existing refused-claim path. A repeat claim and a pairing rename of a number already held always succeed, so a restart never disconnects a number.
  - **Dev copies.** A spec 199 dev copy does not count: it is a second device of a number already counted.
  - **Downgrade.** From `premium` with two numbers linked, both stay. No new number links until one is removed.
  - **UI.** Settings → Communications shows “1 of 1 used. Upgrade to add another” before the QR. **Add account** is disabled at the limit. The limit never disconnects an existing number.
  - **Lookup failure.** If the plan lookup fails, the claim is allowed and the failure is logged, as the entitlements service does for paying organisations.
- **FR-13 Privacy.** Opening a chat sends no read receipt. Logs and errors carry no message text or full numbers.

## Slices

Each slice is one Hub or gateway PR. Proof uses synthetic organisations, a mocked gateway RPC and local fixtures. There is no real WhatsApp account, database or gateway.

| # | What a person sees | Repos · size · needs | #838 | Proof without a real WhatsApp account |
|---|---|---|---|---|
| S1 | With the module on: a **WhatsApp** page with an account filter and the chats of the current channel's gateway. The person opens a chat, sees the sending account, replies, and sees the answer arrive live. With the module off: nothing changes. | Hub · M · none | Independent. Rebase once if #838 lands first (`availability.ts`). | Server tests: the module off by default, and on for a row; reads limited to the current gateway's accounts on DEV and on PRD; another organisation's account returns 403; a send without an account returns 409. Mounted test: two panes, account line, machines on fake hints and timeouts. Route-contract and RBAC map entries. |
| S2 | The CRM Messages card and the Home dock use the same component. Every composer shows its sending account; each bubble shows who sent it. | Hub · M · S1 | Independent. | The existing `OmnichatDock.mounted.test.ts` and CRM page tests pass on the shared component. Account line and picker for 1 and for 2+ accounts. One send service. |
| S3 | Same as S2 when the module is on, mounted through slots. With it off, the hosts' direct mount stays. | Hub · S · S2 | **Needs #838 merged.** | Slot-facts test (`module-slot-facts.test.ts` pattern); both hosts with the module on and off; no broken host. |
| S4 | **New chat** on the WhatsApp page: enter a number, pick the “from” account, send. | Hub · S · S1 | Independent. | Number validation, account required and visible, another organisation's account refused, ledger row written. |
| S5 | Production: a reply never leaves from `default`. With one account it is used and shown; with several, the person picks. | Hub · S · S2 | Independent. | Unit tests for 0, 1 and 2+ accounts on both send paths and on door follow-up. |
| S6 | No visible change. Sends use `whatsapp.chat.send`. A retried send does not duplicate. A foreign account is refused at the gateway. | Gateway + Hub · M · S1; spec 162 slice 1 for reload | Independent. | Gateway method tests with a fake listener: schema, `account_not_owned`, duplicate key. A Hub contract test against the declared result. |
| S7 | Settings → Communications shows “1 of 1 used. Upgrade to add another” on Base. A Base organisation cannot link a second number. Nothing already linked disconnects. | Hub · S · none | Independent. | Claim route tests: Base at 1 refuses a new number but accepts a repeat and a rename; Premium unlimited; dev copy not counted; downgrade keeps both; lookup failure allows. UI test for the counter and the disabled button. |
| S8–S11 | Proposal #1220 slices 7–10: per-staff unread and assistant pause on a human reply; real ticks; attachments; replies, reactions and typing. | per proposal | — | per proposal |

## Risks

- **S5 changes production.** Today a CRM reply on a contact with no account history leaves from `default`. After S5 the person picks an account, or the send is refused. Faces has two numbers, so a hand-made contact asks “from which number”. A door follow-up whose candidate has no account skips instead of sending (unverified whether that occurs).
- **S7 changes production.** A Base organisation can no longer link a second number. The plan read ignores `ENTITLEMENTS_ENFORCED`, so the limit applies even while other plan gates only log.
- **Default-off module.** `whatsapp` is the only module whose absent row means off. A caller that reads module state without the facts default would treat it as on. S1 tests the page guard, nav and `can` checks against the facts default.
- **Double send.** Until S6, `channels.send` ignores the idempotency key. FR-08 never retries `unconfirmed` automatically.
- **Receive-only still sends by hand.** This matches today's CRM and dock behaviour. The composer shows the mode.
- **The assistant is not paused before S8.** A Hub reply on a bound account does not pause the assistant until proposal slice 7. The …663 account is Receive-only, so the walk-through is not affected.
- **Strict routing.** If PINONITE does not own the dev gateway row for …663, the page on DEV shows the “no gateway” hint instead of chats.
- **Account IDs that exist on both gateways.** FR-03 filters reads by account. An account ID present on both the dev and the production gateway (for example `default`) would show both histories.

## Not covered

Other callers that still use the `default` slot: notification rules (`src/server/services/notif.service.ts:293`), finance daily sync (`src/routes/api/finances/sync/daily/+server.ts:48`) and identity verify-request (`src/routes/api/users/[id]/identities/verify-request/+server.ts:38`). Also not covered: which organisations are switched on at the first release (asked at merge time), groups, unread, ticks, attachments, the per-number gateway process (spec 162 FR-06), link-state publishing (proposal slice 4), and any deploy or real-account check.

## Verification

Each slice lists its proof above. Every Hub PR runs `bun run check`, `bun run lint:design`, `bun run lint:tokens`, `bun run i18n:compile`, the route contract, and focused Vitest. The gateway PR runs only `pnpm vitest run` on touched files and `test/ci/`, never the full suite. After merge and deployment, the owner runs the walk-through above on PINONITE, on DEV and then on PRD.

## Open questions

Each has a pick; the build proceeds on the pick unless the owner says otherwise.

1. **Should an organisation with WhatsApp off still reply from CRM and Home?** Pick: yes, as today (FR-02). Removing reply would take it away from Faces at merge.
2. **Permissions.** Pick: `crm:view` to read and CRM write to send, plus the module switch. No new permission.
3. **Which organisation owns the dev gateway row holding …663?** Pick: Kip or the owner checks it read-only before S1 qualification. Workers make no database reads.
4. **Gateway organisation check (FR-11).** Pick: `accountOrgs` plus the organisation carried by the Hub's per-organisation token. If the connection carries no organisation, refuse. Unverified: how the token carries it.
5. **Home slot host.** Pick: a Home facts entry with no toggle, which declares `home.dock.thread`.
6. **#838 order.** Pick: S1, S2, S4, S5 and S7 do not wait. S3 starts after #838 merges.
7. **Other `default`-slot callers.** Pick: leave them to a follow-up spec. They are system notifications, not person sends.
8. **Plan limit and `ENTITLEMENTS_ENFORCED`.** Pick: the limit applies regardless of the flag, because the owner asked for it directly. The alternative is to follow the flag and only log while it is off.
9. **Which gateway's organisation counts a connection?** Pick: the claiming gateway's `org_id`, which is the organisation the claim route already authenticates. A gateway hosting another organisation's account counts against the gateway's organisation.
10. **Plan lookup failure on a claim.** Pick: allow and log (fail open), as for paying organisations elsewhere.
