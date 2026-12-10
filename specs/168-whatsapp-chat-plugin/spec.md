# Feature specification: WhatsApp chat in the WhatsApp plugin

**Status**: Draft, review round 1 applied. No approval to merge, build or roll out.
**Created**: 2026-12-10 · **Revised**: 2026-12-10 (round 1)
**Pinned sources**: hub `master` `40f9ca8f`, gateway `minion-ai` `DEV` `1e0420dd`, meta `dev` `5e845617`. Hub paths are relative to `minion_hub/`; gateway paths carry `gw:`. Hub `master` has since moved to `ef4bbcdc` (#846, footer and Receive-only pill); the anchors below were read at `40f9ca8f`.
**Companion files**: [data model](data-model.md), [route contracts](contracts/routes.md), [plan](plan.md), [tasks](tasks.md).

## Problem

The owner linked a Receive-only WhatsApp account (…663) in PINONITE and found nowhere to send from. Today a person can reply only from two places that were built separately: the CRM contact **Messages** card and the Home **Omnichat** dock. Each has its own thread view and its own send. Neither can start a chat with a new number, and neither shows which account a reply leaves from. A WhatsApp reply on a thread with no known account names no account, so the gateway uses its `default` slot. If no `default` listener exists, the send fails. Both routes answer every failure with a 502 that carries the gateway's error text. There is no limit on how many numbers an organisation links.

## Owner decisions

Owner, 10 Dec: “First, in dev, implement a whatsapp chat interface (a starter is built and implemented in the crm detail page, but extrapolate it into the "whatsapp plugin", based on the most recent cordis implementation).”

The owner's answers of 10 Dec to four choices:

1. Where it ships: “idk, I just want to see it in prd”. The chat ships to the production Hub on both build channels.
2. New chat: “Yes, from the WhatsApp page”.
3. Sending account and limit: “It should be very clear what account the message is being sent from. Also, limit whatsapp connections to 1-per org and unlimited for premium orgs.”
4. Gateway order: “Yes, chat first”.

Earlier decisions that still bind:
- “I want PRD to only mix with PRD, and dev, with dev.”
- “I want to feel like whatsapp itself is in the app, working flawlessly; implement the quick-win features first, then lets get more sophisticated.”
- “Excellent state machines and signals/live statuses.”
- 8 Dec ([proposal #1220](../../proposals/2026-12-08-whatsapp-persistent-hub-inbox.md)):
  - one inbox shared by CRM and Home;
  - unread is tracked per staff member;
  - opening a chat sends no blue ticks;
  - a reply from the Hub pauses the assistant until it is handed back.

**Replaced.** The 8 Dec proposal says “The plugin remains the provider integration and diagnostics surface, not a second inbox.” The owner's 10 Dec words replace that line: the chat now lives in the WhatsApp plugin's Hub page.

**Coordinator decisions (Kip, 10 Dec, round 1).** These are D1–D8 in the [round 1 brief](#review-round-1). Each requirement below names the decision it implements.

**Relation to the proposal.** This spec is proposal slice 7 without per-staff unread and without the assistant pause. Until the pause ships, a Hub reply does not pause the assistant, exactly as today.

## What this spec takes from the plugin work

- **Hub module slots (spec 163): not used.** Spec 163 pilots one slot (`crm.contact.grid`) and one contribution. It chooses a second slot “between two other modules” only after the first is live, and it treats the direct mount as temporary. A WhatsApp contribution to CRM and Home would add two more slots on the same hosts and keep a permanent direct mount. Instead, the chat is one shared, channel-neutral component, imported directly by its three hosts.
- **Gateway Cordis pilot (spec 162): nothing to sit on yet.** Slice 1 reloads only three Agent Builder methods (`flows.db.query`, `flows.db.exec`, `flows.file.write`). The WhatsApp extension moves onto that lifecycle with the per-number process slice (spec 162 FR-06). The owner placed that slice after the chat (“Yes, chat first”). This spec adds no gateway method and claims no reload.
- **The “WhatsApp plugin”** here means the plugin's Hub page under `/channels`, the place the owner calls the plugin. Its per-organisation switch is `plugin_org_disabled` (organisation, gateway, plugin).

## AS-IS

| Area | Behaviour today | Anchor |
|---|---|---|
| Plugin page | `/channels/[id]` renders the plugin's control-center iframe. It returns 404 when the organisation lacks the `ai` feature (the iframe needs the shared gateway token) or when the plugin is disabled for the organisation. | `src/routes/(app)/channels/[id]/+page.server.ts:5-9`, `src/lib/server/plugin-control-center.ts:9-29` |
| Plugin switch | `plugin_org_disabled (org_id, gateway_id, plugin_id, disabled)`. An absent row means enabled. | `src/server/db/pg-plugin-org-schema.ts:13-23` |
| Hub-native channel page | `/channels/gmail` is a hub-native page beside the plugin pages; the channels layout appends its card. | `src/routes/(app)/channels/gmail/+page.server.ts`, `src/routes/(app)/channels/+layout.server.ts:44-71` |
| Route gate | `/channels` → `channels:view`; longer prefixes override their parent. API reads are not gated centrally: `GET /api/messages` checks `crm:view` itself. | `src/lib/routes/route-access-registry.ts:186-193`, `src/server/services/rbac.service.ts:971-1010`, `src/routes/api/messages/+server.ts:13-14` |
| Channel card link | Without the `ai` feature a gateway channel's card links to `/settings?s=comms`, not to its page. | `src/lib/components/channels/channel-href.ts:5-7`, test `channel-href.test.ts:6` |
| Send services | `sendContactMessage` takes the account from `opts.accountId`, else the contact's latest row, else none (`:88`). With none it omits `accountId` (`:95`). `sendConversationMessage` takes the thread's latest row's account (`:141`, `:148`). Both write the ledger row only after the RPC resolves (`:99-113`, `:153-174`), and both write `messageId: null`. | `src/server/services/crm-send.service.ts:60-178` |
| Send routes | `POST /api/messages/send` takes `{channel, chatId, text, clientId?}`. `POST /api/crm/contacts/[id]/message` sends by contact. Both turn every error into a 502 that carries the error message. | `src/routes/api/messages/send/+server.ts:8-35`, `src/routes/api/crm/contacts/[id]/message/+server.ts:24-27` |
| RBAC | `/api/messages/send` and `/api/crm` → CRM write. `GET /api/messages` checks `crm:view` in the handler. | `src/server/services/rbac.service.ts:868-872`, `src/routes/api/messages/+server.ts:13-14` |
| Gateway target | `resolveOrgGatewayRpc(org, channel)` returns `{gatewayId, call}` for the organisation and build channel, with no fallback. A candidate's `serverId` is `legacy_server_id ?? id`. | `src/lib/server/gateway-rpc.ts:337-351`, `src/server/services/gateway.pg.service.ts:331-358` |
| Gateway on ledger rows | `messages.gateway_id` is text. Ingest stamps `legacyServerId ?? id`; Hub sends stamp the gateway uuid. Null is allowed. The only filter on it is in `getMessageIngestStats`, whose caller does not pass it. | `src/server/auth/resolve-identity.ts:152`, `src/routes/api/messages/ingest/+server.ts:16,35`, `crm-send.service.ts:100,153`, `src/server/services/messages.service.ts:84,308`, `src/routes/api/messages/stats/+server.ts:21-29` |
| Production data | 133,777 WhatsApp rows: 7 with a null `gateway_id` and 4 with a null `account_id`. One (organisation, account) pair has rows under two gateways. No index leads with or includes `gateway_id`. | Kip, production read, 10 Dec |
| Conversation reads | The list groups by `(channel, chat_id)` per organisation, through an index-only scan of `messages_org_chat_idx`. The cache keys are `omnichat-convos {t,n,o}` and `omnichat-thread {t,c,id,n}`. | `messages.service.ts:393-456`, `:490-506` |
| Account catalog | `readOrgChannelCatalog(org, call)` reads `channels.status` and keeps only accounts tagged for the organisation (fail-closed `orgVisible`). It returns name, phone, enabled and linked. `getChannelCatalog` returns null on any error. | `src/server/services/crm-channels.service.ts:34-90` |
| Personal accounts | `channels.owner_profile_id`, set from the session when the create body says `personal: true`. Personal accounts are still tagged to their home organisation in `accountOrgs`, so the catalog lists them without their owner. | `src/routes/api/servers/[id]/channels/+server.ts:63-65`, `src/server/services/channel.service.ts:47-50,185-191`, `src/server/services/org-config-sync.service.ts:72-102` |
| “Never default” precedent | `sendReminderMessage` requires an account, checks it in the catalog on the same target, then sends. | `src/server/services/reminder-egress.ts:53-113` |
| Door follow-up | The account comes from the door's configuration. An account missing from the catalog is `held` and retried (`:208-214`). A null catalog lets the send through. | `src/server/services/doors-followup.service.ts:116,189-214,225-234` |
| Live refresh | `watchMessageChanges` coalesces hints, polls only while not subscribed, and keeps its `live` flag private. The `message.committed` trigger fires `after insert` only, from a transition table, so an `ON CONFLICT` update sends no hint. | `src/lib/realtime/message-refresh.ts:9-83`, `supabase/migrations/20261209120000_crm_message_broadcast.sql:84-118` |
| Bubble states | `pending \| sent \| failed`, keyed by `clientId`. | `src/lib/components/crm/ContactChat.svelte:31` |
| Dock key | `${channel}:${chatId}`. | `src/lib/components/my-agent/OmnichatDock.svelte:28` |
| Gateway errors | The RPC client marks failures after dispatch with “(request sent)”. A gateway `ok:false` becomes `gateway <method> failed: <json>`. The no-listener error names the account ID, usually the phone number. | `gateway-rpc.ts:190-202`, `:271-273`; `gw:src/web/active-listener.ts:50-61` |
| Gateway send | `channels.send` reads `channel`, `to`, `text` and `accountId`, ignores `idempotencyKey`, never reads `client`, and wraps adapter errors as `UNAVAILABLE`. The `send` method already dedupes through `context.dedupe`. | `gw:src/gateway/server-methods/channels.ts:263-299`, `gw:src/gateway/server-methods/send.ts:52-90` |
| Receive-only | `replies: 'none'` blocks the inbound auto-reply path only. `channels.send` and `sendMessageWhatsApp` have no such check, so a person can send from a Receive-only account. | `gw:src/web/inbound/access-control.ts:78-93` |
| Organisation on the RPC | The Hub's per-organisation RPC carries no JWT (`OrgRpcOptions` is `{timeoutMs}`), so `client.orgId` is undefined at the gateway. `gatewayCallWithCreds` accepts a `jwt`, and `issueGatewayJwt` sets `orgId` but requires a member user. | `gateway-rpc.ts:140-150`, `:321`; `src/server/services/gateway-jwt.service.ts:164-210` |
| Pairing | The QR runs from the browser over the gateway WS (`requestWhatsAppPair`). The Hub `channels` row is created after the phone links. | `src/lib/components/channels/WhatsAppQrPairing.svelte:5,21`; `src/lib/components/channels/ChannelSetupWizard.svelte:124-126,176-205` |
| Plans | `org_plans`: no row means Base. The keys are `base` and `premium`. `orgAllowsForConfig` never demotes a paying organisation on a lookup error, but it returns early while `ENTITLEMENTS_ENFORCED` is off. Every organisation has a row; the one with two numbers is premium. | `src/server/entitlements/catalog.ts:4-7`; `src/server/services/entitlements.service.ts:39-41,202-231`; Kip, production read, 10 Dec |
| …663 | A primary claim held by the dev gateway row `protopi-dev`, whose `org_id` is PINONITE. It is not a dev copy. It was linked as a personal account. | Kip, production read, 10 Dec |

## TO-BE

### Walk-through

The owner opens **Channels → WhatsApp** in PINONITE on build channel DEV.
1. The header reads “Dev gateway”.
2. The account filter shows “…663 (yours, Receive-only)”, with the chats of that account on the dev gateway.
3. The owner opens a chat. Above the composer: “Sending from <label> · …663”. The owner sends.
4. The bubble shows **Sending**, then **Sent**, labelled …663.
5. The reply from the phone appears within a second, without a refresh.
6. The owner clicks **New chat**, enters a number, keeps “from …663”, and sends. The chat appears at the top.
7. Switching to PRD shows only the production gateway's accounts and chats, or “This organisation has no production gateway”.

### Requirements

Each requirement has acceptance lines (**SC**). The transition tables are acceptance tests row by row.

**FR-01 Page in the WhatsApp plugin (D1).** A hub-native page at `/channels/whatsapp` shows two panes: chats on the left with an account filter, and the thread on the right.
- The static route takes precedence over `/channels/[id]`. Today's diagnostics iframe moves to `/channels/whatsapp/diagnostics`, which keeps the `ai` gate. The page links to it.
- **Access:** two new route-access prefixes, `/channels/whatsapp` → `crm:view` (the chat follows CRM permission; longest prefix wins) and `/channels/whatsapp/diagnostics` → `channels:view` (unchanged for the iframe). Sending needs CRM write (`/api/messages/send` → `crm`). The page has no `ai` gate, so `channelHref('whatsapp', ai)` returns `/channels/whatsapp` for every organisation; this changes where the WhatsApp card leads for organisations without `ai` (today `/settings?s=comms`).
- **Plugin switch:** the page returns 404 when `plugin_org_disabled` has `disabled = true` for (organisation, resolved gateway, `whatsapp`).
- **No gateway:** with no gateway for the current build channel, the page shows its own empty state: “This organisation has no <Dev|Production> gateway.” This is not the spec 199 hint.
- **Groups:** group chats are not listed in S1.
- **SC-01a:** with the switch off the page is 404, and the CRM and Home behave as today.
- **SC-01b:** `/channels/whatsapp/diagnostics` renders the old iframe under its old gates.
- **SC-01c:** a member without `crm:view` gets the route's 403 page; a member with `crm:view` but without `channels:view` can open the page.
- **Merge consequence:** every organisation with the WhatsApp plugin enabled gets the page at the Hub merge, Faces included. Kip asks the owner about this at merge time. Rollback is a revert.

**FR-02 PRD with PRD, dev with dev (D2).** Every read on the page is scoped to the gateway resolved for (organisation, build channel).
- **Key:** organisation, gateway, account, channel, peer.
- **Predicate:** `gateway_id in (target.gatewayId, target.serverId)`, because ingest and Hub sends stamp different forms. Rows with a null `gateway_id` or a null `account_id` never appear on the page; they still appear in the dock and the CRM, unchanged.
- **Optional parameters:** the scope is passed as optional parameters, so the dock's and the CRM's current calls produce the same SQL and cache keys until S2.
- **Cache:** both cache keys carry the gateway and the account.
- **Index:** the scoped list needs a new index (see [data model](data-model.md)).
- **SC-02a:** a fixture with the same account ID under two gateways shows each gateway's rows only on its own channel.
- **SC-02b:** with no scope, the existing query, keys and dock tests are unchanged.
- **SC-02c:** an EXPLAIN on the disposable fixture shows an index-only scan for the scoped list, as a merge gate.

**FR-03 Account set (D4).** The usable accounts are those that pass all of these:
- in `readOrgChannelCatalog` on the same resolved target, fail-closed;
- `channel = 'whatsapp'`;
- not `isDevCopySlot`;
- joined to the organisation's `channels` row on that gateway for label, Receive-only and `owner_profile_id`.
- **Organisation accounts** (owner null) are usable by anyone with CRM write. **Personal accounts** are usable, and their chats listed on the page, only for their owner.
- **Sendable** means `enabled && linked !== false`.
- If the catalog read fails, the page says “Could not check accounts”, and sends are refused with `accounts_unavailable`.
- The set is served by `GET /api/messages?view=accounts&channel=whatsapp` on the existing route and its `crm:view` check ([contracts](contracts/routes.md)).
- **SC-03a:** another member does not see the owner's personal …663 on the page.
- **SC-03b:** a dev-copy slot never appears.
- **SC-03c:** a catalog error refuses sends.

**FR-04 Sending account always visible (owner, D4).** On every WhatsApp composer the account line reads “Sending from <label> · …<last 3>”. It also says Receive-only (the assistant does not answer on it; people can still send) or Not linked when that applies.
- A thread sends from its own account. With several usable accounts and no thread account (New chat, or a CRM contact reachable from several), the person picks. The pick is shown and is not carried to another chat. With one usable account, it is preselected and shown.
- Each outgoing bubble shows its sending account.
- Non-WhatsApp channels and group replies behave as today.
- **SC-04:** the account line is present before typing, on all three hosts after S2.

**FR-05 Never `default` for a person's WhatsApp send (owner, D4).**
- **Account resolution:** the server resolves the account as follows, as in `sendReminderMessage`:
  - the named account, if it is usable by this person;
  - else the thread's account, if usable;
  - else the only usable account;
  - else 409 `choose_account` (several) or 409 `no_account` (none).
- **Never omitted:** `accountId` is never omitted on a person's WhatsApp send.
- **Door follow-up:** it keeps its `held` outcome. A door whose configured account is empty is held before the claim.
- **SC-05:** for 0, 1 and 2+ usable accounts, the 0 and 2+ cases return their 409 code and the 1 case sends from that account. The follow-up test asserts `held`.

**FR-06 Send outcomes and the double-send guard (D4).** One server send service serves both routes. See [contracts](contracts/routes.md).
- **Claim:** before dispatch, the server inserts the ledger row with `metadata.sendState = 'pending'` and `success = null`. A conflict on `(org_id, client_id)` means a repeat: the server returns the stored outcome and does not dispatch. The one exception is a stored `failed` row, which may be claimed again (`failed → pending`).
- **Finalize:** after the RPC, a plain `update` sets `sendState` and `success`. If that update fails, the response is `accepted` with `recorded: false`, which reuses the `SentNotRecordedError` meaning.
- **Outcomes:**

  | Outcome | When | HTTP |
  |---|---|---|
  | `accepted` | The gateway answered `ok` | 200 `{outcome:'accepted', clientId, accountId, recorded}` |
  | `refused` | Before dispatch: a Hub check failed, the timeout or close carried no “(request sent)”, `INVALID_REQUEST`, or the no-listener error | 409/422/503 with a code |
  | `unknown` | After dispatch: the “(request sent)” marker, or any other gateway `ok:false` | 202 `{outcome:'unknown', clientId}` |
- **Privacy:** no gateway text, account ID or full number reaches the browser. Codes are listed in the contracts file.
- **Readers:** five readers treat an outbound row as “we messaged them”: door follow-up `staff_replied` (`doors-followup.service.ts:136`), the FAQ draft (`doors-faq-draft.service.ts:58`), reconfirm (`reconfirm.service.ts:465`), the reminder reply window (`reminders.service.ts:617`) and the journey text (`crm-journey.service.ts:224`). They exclude `sendState = 'failed'`. Pending and unknown rows count as sent, so a customer is not messaged twice.
- **Stale pending:** a `pending` row older than 60 s is shown as `unknown`.
- **Hints:** the claim insert fires `message.committed`. The finalize update fires none (the trigger is insert-only), so other open tabs keep **Sending** until their next refresh. Proposal slice 8 adds a post-commit signal.
- **SC-06a:** two identical POSTs dispatch once.
- **SC-06b:** a timeout with “(request sent)” returns `unknown`, and a retry with the same `clientId` returns `unknown` without dispatching.
- **SC-06c:** the five readers ignore a failed row.

**FR-07 Bubble states (D4).** Today's `pending | sent | failed`, plus `unconfirmed`.

| From | Event (who emits it) | To | Test |
|---|---|---|---|
| — | `submit` (composer) | `pending` | T-B1 |
| `pending` | response `accepted` (send route) | `sent` | T-B2 |
| `pending` | response `refused` (send route) | `failed`, with Retry | T-B3 |
| `pending` | response `unknown` (send route) | `unconfirmed` | T-B4 |
| `pending` | fetch rejects or times out with no response (browser) | `unconfirmed`, with Retry | T-B5 |
| `failed` | `retry` (person; same `clientId`; the server re-claims the failed row) | `pending` | T-B6 |
| `unconfirmed` | `retry` (person; same `clientId`; the server returns the stored outcome and never re-dispatches) | the stored outcome's state | T-B7 |
| `unconfirmed` | `sendAgain` (person, after a warning; a new `clientId`) | the old bubble stays, a new bubble is `pending` | T-B8 |
| any | thread refetch returns the row (the hint, from the claim insert) | the row's `sendState`, mapped `pending→pending`, `sent→sent`, `failed→failed`, `unknown→unconfirmed` | T-B9 |

**FR-08 List status (D4).** `watchMessageChanges` gains an optional `onStatus(live: boolean)` callback. Existing callers do not pass it.
- **Banner:** “Live” when live and the selected account is linked; “Reconnecting…” when not live; “Account not linked” when the catalog says `linked === false`. Without a `profileId` there is no subscription, and the banner says “Updates every N s”.
- **Errors:** a refresh error keeps the last list and shows “Last updated hh:mm”.
- **Scope change:** changing scope (organisation, build channel, account) discards older responses.
- **SC-08:** a fake status sequence `SUBSCRIBED → CLOSED → SUBSCRIBED` toggles the banner; a stale response for a previous account is dropped.

**FR-09 New chat (owner, D7).** On the page, **New chat** takes a number and a “from” account.
- **Validation:** `normalizeChannelUserId('whatsapp', input)`, then `^\d{8,15}$` (E.164 digits).
- **Thread form:** the ledger `chat_id` is `+` followed by the digits, the form the gateway writes for inbound DM rows (`gw:src/web/inbound/monitor.ts:271`, `gw:src/utils.ts:192`). The reply therefore joins the same thread.
- **Existing thread:** if a thread with that key exists, the page opens it and sends there.
- **Contacts:** no CRM contact is created. The existing harvest may create one when the person replies.
- **Groups:** groups are not supported.
- **Delivery:** it reuses `POST /api/messages/send` with `to` instead of `chatId`. A `to` send is refused with 404 `plugin_disabled` when the WhatsApp plugin is off for (organisation, gateway), so New chat is not reachable by API with the switch off. Replies to existing threads are not affected by the switch.
- **Rate:** no new rate limit; the send route's existing limits apply (pick, see Risks).
- **SC-09a:** an invalid number gets 422 `invalid_recipient`.
- **SC-09b:** a send to an existing thread does not create a second list entry.

**FR-10 Shared conversation component (D3).** S2 makes one channel-neutral `ConversationThread.svelte` (thread, composer, bubble states). It is used by the page, the CRM card and the Home dock. FR-04 and FR-05 apply only when `channel = 'whatsapp'` and the chat is not a group.
- **CRM timeline:** the CRM timeline read gains `account_id`, so CRM bubbles can show their account.
- **Production effect:** this changes every organisation.
  - The account line appears on WhatsApp replies.
  - A WhatsApp reply on a thread with no known account now uses the only usable account or asks the person to pick. Today it leaves from `default`, or fails.
- **SC-10:** the existing dock and CRM mounted tests pass on the shared component. A Telegram thread renders and sends as today.

**FR-11 Connection limit (owner, D6).** A connection is a distinct WhatsApp number in `channels` with `tenant_id` = the organisation, `type = 'whatsapp'` and a non-null `account_id`, on any gateway, personal accounts included. Dev copies live in `whatsapp_dev_copy_claims` and do not count. Base allows 1; Premium is unlimited.
- **Plan constant:** one numeric limit per plan in `src/server/entitlements/catalog.ts`.
- **Plan read:** `planLimit(orgId, 'whatsappConnections')` reads the plan whatever `ENTITLEMENTS_ENFORCED` says. On a lookup error it uses this instance's last answer, else allows, as `orgAllowsForConfig` does.
- **Before the QR:** `GET /api/channels/whatsapp/allowance` → `{used, limit, canAdd}`. `ChannelSetupWizard` calls it before its WhatsApp `connect` step, which covers both Settings → Communications and the per-user `ChannelLinking.svelte`. At the limit the wizard shows “1 of 1 used. Upgrade to add another” instead of the QR. **Add account** (`src/lib/components/channels/ChannelGroup.svelte:135`) is disabled.
- **Server gate:** `POST /api/servers/[id]/channels` for a WhatsApp number the organisation does not already have counts under `pg_advisory_xact_lock(hashtext('wa-connections:' || org))` inside the create transaction. At the limit it returns 409 `plan_limit` and creates no row.
  - This is reached only when the pre-QR check was bypassed or raced. The phone is already linked on the gateway then, and the response tells the person to remove it in Communications.
  - A number the organisation already has is never refused.
- **Downgrade:** with two numbers on Base, both stay. No new number links until the count is below the limit.
- **Claim route:** the claim route is not an enforcement point. A backstop there would arrive after the phone linked and would show the wrong message. If one is wanted later, it needs its own `reason` and gateway message, as a separate task.
- **SC-11a:** Base at 1 is refused a new number but accepted for the same number.
- **SC-11b:** Premium has no limit.
- **SC-11c:** two parallel creates for two different numbers yield one row.
- **SC-11d:** a lookup error allows.
- **SC-11e:** with the flag off, the limit still applies.

**FR-12 Gateway send hardening (D5, after the chat).** `channels.send` changes, and no new method is added.
- **Idempotency:** it honours `idempotencyKey` through `context.dedupe` and the in-flight map, as `send` does. A repeat returns the original result; failures are not remembered.
- **Organisation check:** when the connection carries an organisation (`client.orgId`), it refuses an account whose `resolveAccountOrgIds` list does not contain that organisation. An empty list is refused (fail-closed).
- **Hub side:**
  - `OrgRpcOptions` gains `jwt`.
  - Person sends pass `issueGatewayJwt(ctx, userId, {audience})`.
  - System sends (reminders, door follow-up, notification rules, finance sync, verify-request) have no member user. They keep the operator token, so they get no gateway check; their Hub-side catalog check remains their guard.
- **Until S4 ships,** the Hub-side catalog check in FR-03/FR-05 is the only account guard.
- **SC-12a:** a repeated key sends once.
- **SC-12b:** a JWT for organisation A cannot send from an account tagged only to B.
- **SC-12c:** an operator-token call behaves as today.

**FR-13 Privacy.** Opening a chat sends no read receipt. Browser responses and Hub logs carry no message text and no full numbers; masks use the last three digits.

## Slices

Smallest first. Each slice is one PR. Proof uses synthetic organisations, a mocked gateway RPC and the disposable Postgres lane, never a real WhatsApp account.

| # | What a person sees | Repos · size · needs | Production effect at merge | Undo |
|---|---|---|---|---|
| S1 | **Channels → WhatsApp**: an account filter, the chats of the current build channel's gateway, the thread, reply, the account line, New chat, and live updates. The diagnostics iframe moves one link deeper. | Hub · M · the index (applied concurrently by an operator before merge) | Every organisation with the plugin enabled gets the page, Faces included. The dock and the CRM are unchanged. | Revert. The index stays (harmless). |
| S2 | The CRM card and the Home dock use the shared component, with the account line and never-`default`. | Hub · M · S1 | Every organisation: account lines on WhatsApp replies. A reply on a thread with no known account picks or asks. | Revert. |
| S3 | Settings → Communications shows “1 of 1 used”; Base cannot link a second number. | Hub · S · none | The one Base organisation cannot link a second number. Nothing disconnects. | Revert. |
| S4 | No visible change. A repeated send does not duplicate, and a JWT-carrying send from another organisation's account is refused at the gateway. | Gateway + Hub · M · S1 | All callers of `channels.send` get idempotency. Person sends carry a JWT. | Revert both PRs (the Hub one first). |
| Next | Proposal slice 7 remainder (per-staff unread, assistant pause), then slices 8–10. | per proposal | — | — |

## Alternatives

| Choice | Picked | Rejected, and why |
|---|---|---|
| Where the chat lives | The plugin's hub-native page `/channels/whatsapp` | A new `whatsapp` module: its toggle ID collides with the plugin ID in the nav map (`src/lib/state/plugin-nav.svelte.ts:50-67`), “absent = enabled” is coded in many readers, and Settings has no generic toggle. |
| Sharing with CRM and Home | One channel-neutral component | Spec 163 slots: they break 163's own one-slot rule, and the direct mount would become permanent. |
| PRD and dev separation | `gateway_id` (both forms) | Account ID: production has one account ID under two gateways. |
| Gateway send | Harden `channels.send` | A new typed method: it would duplicate `send` and `channels.send`, plugin RPC throws collapse to `HANDLER_ERROR`, and spec 162 does not cover WhatsApp yet. |
| Double-send guard | Hub ledger claim before dispatch | A browser-only state: it is lost on reload, and the gateway dedupe is in memory. |
| Limit enforcement | Hub, before the QR plus at row creation | The claim route: it refuses after the phone linked, unlinks it, and shows “already linked on plan limit”. |
| Counting | `channels` rows by `tenant_id` | Claims by gateway `org_id`: that is a mutable lease (`gateway.pg.service.ts:241-244`), and hosted numbers would count for the host. |

## Risks

- **S1 ships to every organisation with the plugin enabled.** Kip confirms with the owner at merge.
- **S2 changes production for everyone** (FR-10). Faces has two numbers, so a hand-made contact with no history asks which number.
- **S3 changes production** for the one Base organisation. The limit ignores `ENTITLEMENTS_ENFORCED` because the owner asked for it directly.
- **The count spans every gateway of the organisation.** A Base organisation with a production number cannot link a separate dev test number; a dev copy (spec 199) does not count and is the way to test on dev.
- **Other tabs see Sending until their next refresh** (FR-06). The sender's own tab gets the result at once.
- **`unconfirmed` cannot be retried to the gateway before S4.** Retry returns the stored outcome; “Send again” is a deliberate new message with a warning.
- **History follows the gateway row.** If a gateway row is replaced, or the lease moves the organisation to another candidate row (`src/server/services/gateway-lease.service.ts:29-32`), old rows stay under the old ID and do not show on the page, and the account list changes. This is the price of “PRD only with PRD”.
- **New chat has no rate limit of its own.** A CRM writer can message any number from an organisation account. The ledger records who sent (`sender_name`); a limit is a later task if abuse appears.
- **Organisations without `ai` get a new card target** (FR-01): the WhatsApp card opens the chat instead of Settings → Communications.
- **The assistant is not paused** by a Hub reply until the proposal slice 7 remainder ships, as today.
- **The index is a production DDL step.** An operator applies it concurrently, with the owner's approval; the migration is then a no-op there.

## Not covered

- Per-staff unread and the assistant pause (proposal slice 7 remainder).
- Ticks, attachments, replies, reactions and typing (slices 8–10).
- Group chats on the page.
- Other readers of `messages` that are organisation-wide (`crm-contacts`, `crm-insights`, `brain-corpus` and others). They keep mixing gateways, as today.
- The gateway logs the full recipient JID on send (`gw:src/web/outbound.ts:97,115-118`); this spec keeps it out of Hub responses and logs only.
- Gateway-side senders that bypass `channels.send`: flows relay, heartbeat, the forced-logout alert and `send`.
- The gateway history backfill writing our own sent messages a second time, keyed by WhatsApp ID (unverified).
- Which organisations should get the page at merge (asked at merge).

## Verification

- **Hub PRs:** `bun run check`, `bun run lint:design`, `bun run lint:tokens`, `bun run i18n:compile`, `bun run a11y` (S1 adds a keyboard two-pane view), focused Vitest, and the route contract `docs/artifacts/UI-ROUTE-CONTRACT.md`. SQL behaviour runs on the disposable Postgres lane `vitest.qa-native-postgres.config.ts`, registered in `scripts/qc/native-postgres-manifest.ts`, as spec 163 does.
- **Gateway PR:** focused `pnpm vitest run` plus `test/ci/`, never the full suite locally; both CI Node shards must pass.
- **After deployment:** the owner runs the walk-through on PINONITE, on DEV and on PRD.

## Open questions

Each has a pick; the build proceeds on the pick unless the owner says otherwise.

1. **Personal accounts' chats on the page.** Pick: listed only for their owner (FR-03). The dock still shows them to every `crm:view` holder, as today.
2. **A catalog account with no Hub `channels` row** (legacy or config-only). Pick: treat it as an organisation account, labelled from the catalog name.
3. **The limit's server gate when the pre-QR check was bypassed.** Pick: refuse the row (409) and tell the person to remove the linked number. No automatic logout.
4. **System sends after S4.** Pick: they keep the operator token, with no gateway check (FR-12). The alternative needs a system principal, which does not exist.
