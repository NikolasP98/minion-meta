# Feature specification: WhatsApp chat in the WhatsApp plugin

**Status**: Draft, review round 2 applied. This spec builds **S1 only**. S2, S3 and S4 are recorded decisions and open findings; each needs its own plan, tasks and review before it is built. No approval to merge, build or roll out.
**Created**: 2026-12-10 · **Revised**: 2026-12-10 (round 2)
**Pinned sources**: hub `master` `40f9ca8f`, gateway `minion-ai` `DEV` `1e0420dd`, meta `dev` `5e845617`. Hub paths are relative to `minion_hub/`; gateway paths carry `gw:`; meta paths carry `meta:`. Hub `master` has since moved; the anchors were read at `40f9ca8f`.
**Companion files**: [data model](data-model.md), [route contracts](contracts/routes.md), [plan](plan.md), [tasks](tasks.md). All four cover S1 only.

## After S1

**What a person sees:**
- **Channels → WhatsApp** opens a chat page. It shows:
  - an account filter;
  - the chats of the current build channel's gateway;
  - the thread, with live updates;
  - a composer that always says “Sending from <label> · …<last three digits>”;
  - **New chat**, with a chosen “from” account.
- The Home dock header gets one link, **Open WhatsApp**, for members who can open the page.

**What does not change:**
- Replies from the Home dock and from the CRM contact card: the same account resolution, the same routes, the same responses.
- What the dock and the CRM read (they still mix gateways, as today).
- Door follow-up, reminders and reconfirm sends.
- The gateway.
- Linking numbers (no limit yet).

## Problem

The owner linked a Receive-only WhatsApp account (…663) in PINONITE and found nowhere to send from. Today a person can reply only from two places that were built separately: the CRM contact **Messages** card and the Home **Omnichat** dock. Neither can start a chat with a new number, and neither shows which account a reply leaves from.
- A reply on a thread with no known account names no account, so the gateway uses its `default` slot; if no `default` listener exists, the send fails.
- Both routes answer every failure with a 502 that carries the gateway's error text.

## Owner decisions

Owner, 10 Dec: “First, in dev, implement a whatsapp chat interface (a starter is built and implemented in the crm detail page, but extrapolate it into the "whatsapp plugin", based on the most recent cordis implementation).”

The owner's answers of 10 Dec:
1. “idk, I just want to see it in prd”. The chat ships to the production Hub on both build channels.
2. New chat: “Yes, from the WhatsApp page”.
3. “It should be very clear what account the message is being sent from. Also, limit whatsapp connections to 1-per org and unlimited for premium orgs.”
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

**Replaced.** The 8 Dec proposal says “The plugin remains the provider integration and diagnostics surface, not a second inbox.” The owner's 10 Dec words replace that line: the chat lives in the WhatsApp plugin's Hub page.

**Coordinator decisions.** Kip decided the direction in two review rounds on 10 Dec. The pull request description records each decision with the findings it answers. The requirements below state the result, so the spec does not depend on those notes.

**Relation to the proposal.** This spec is proposal slice 7 without per-staff unread and without the assistant pause. Until the pause ships, a Hub reply does not pause the assistant, exactly as today.

## What this spec takes from the plugin work

- **Hub module slots (spec 163): not used.**
  - Spec 163 pilots one slot (`crm.contact.grid`).
  - It chooses a second slot “between two other modules” only after the first is live.
  - It treats the direct mount as temporary.
  - S1 adds a page, not a contribution to another module.
  - S2 shares one component by direct import instead of adding slots.
- **Gateway Cordis pilot (spec 162): not used.** Slice 1 reloads only three Agent Builder methods (`flows.db.query`, `flows.db.exec`, `flows.file.write`). The WhatsApp extension moves onto that lifecycle with the per-number process slice (spec 162 FR-06), which the owner placed after the chat (“Yes, chat first”).
- **The “WhatsApp plugin”** is the plugin's Hub page under `/channels`. Its per-organisation switch is `plugin_org_disabled` (organisation, gateway, plugin).

## AS-IS

| Area | Behaviour today | Anchor |
|---|---|---|
| Plugin page | `/channels/[id]` renders the control-center iframe. It returns 404 without the `ai` feature or when the plugin is disabled for the organisation. | `src/routes/(app)/channels/[id]/+page.server.ts:5-9`, `src/lib/server/plugin-control-center.ts:9-29` |
| Plugin switch | `plugin_org_disabled (org_id uuid, gateway_id uuid, plugin_id, disabled)`. An absent row means enabled. The only readers load every row of a gateway (org-config sync). | `src/server/db/pg-plugin-org-schema.ts:13-23`, `src/server/services/org-config-sync.service.ts:204-211` |
| Channel navigation | The sidebar shows one **Channels** link; the channel plugins are listed in the `/channels` side menu (`ChannelsNav`). The page gate is `/channels` → `channels:view`, so a member without it sees neither. | `src/lib/components/layout/sections.ts:458-470`, `src/lib/components/channels/ChannelsNav.svelte:14-23`, `src/lib/routes/route-access-registry.ts:186` |
| Channel card link | Without `ai`, a gateway channel links to `/settings?s=comms`. | `src/lib/components/channels/channel-href.ts:5-7` |
| Route access | Prefix rules resolve longest first, so `/channels/whatsapp` can override `/channels`. | `src/lib/routes/route-access-registry.ts:190-193` |
| API reads | `apiReadCapability` gates API reads by the same prefix table as writes (`src/hooks.server.ts:645-648`). `/api/messages` has no entry for reads (only `/api/messages/send`), so `GET /api/messages` checks `crm:view` in its handler. | `src/server/services/rbac.service.ts:870-872,971-1010`, `src/routes/api/messages/+server.ts:13-14` |
| Dock send | `POST /api/messages/send` `{channel, chatId, text, clientId?}` → `sendConversationMessage`. The account comes from the thread's latest row on any gateway. Dispatch comes first, then the ledger insert. Every error is a 502 with the message. The dock's `clientId` is `omni-send:<chat>:<time>-<n>`, and any `res.ok` counts as sent. | `src/routes/api/messages/send/+server.ts:8-35`, `src/server/services/crm-send.service.ts:123-177`, `src/lib/components/my-agent/OmnichatDock.svelte:272-303` |
| CRM send | `POST /api/crm/contacts/[id]/message` → `sendContactMessage`, account from `opts.accountId` or the contact's latest row. | `src/server/services/crm-send.service.ts:60-116` |
| Ledger role | The Hub touches `messages` only through `withOrg`, as `app_ledger`. `app_ledger` has `select, insert, update` on `messages` and **no `delete`**. | `src/server/db/pg-ledger-client.ts:19-35`, `meta:supabase/migrations/20260603074413_messages_rls.sql:14` |
| Ledger insert | `insertMessagesDetailed` upserts on `(org_id, client_id)`, busts the `messages` cache tag, then enqueues brain-corpus changes. | `src/server/services/messages.service.ts:106-118,236-258` |
| Gateway on rows | `messages.gateway_id` is text. Ingest stamps `legacy_server_id ?? id`; Hub sends stamp the gateway uuid. The reminder and reconfirm mirrors write `null` on every send. | `src/server/auth/resolve-identity.ts:152`, `crm-send.service.ts:153`, `src/server/services/reminders.service.ts:296`, `src/server/services/reconfirm.service.ts:605` |
| Production structure | About 749,000 `messages` rows (1.6 GB). The largest WhatsApp account has about 114,000 rows under one gateway. No index contains `gateway_id`. `messages_org_chat_idx (org_id, channel, chat_id, occurred_at)`; `messages_org_client_id_uniq (org_id, client_id)` unique. `channels.gateway_id`, `tenant_id` and `owner_profile_id` are uuid. | Kip, production read, 10 Dec |
| Conversation reads | The dock list groups by `(channel, chat_id)` through an index-only scan of `messages_org_chat_idx`, with two laterals per row. Thread reads go through `listMessages`. Caches: `omnichat-convos`, `omnichat-thread` (2 min, tag `messages`). | `src/server/services/messages.service.ts:393-466,468-506` |
| CRM timeline | `crm_contact_timeline` is a view that joins messages on `chat_id = identity.external_id`; a row with a null `chat_id` is not in it. | `meta:supabase/migrations/20260614060000_crm_conversation_linkage.sql:32-46` |
| Account catalog | `readOrgChannelCatalog(org, call)` calls `channels.status` (2.5 s timeout) and keeps accounts tagged for the organisation (fail-closed). `getChannelCatalog` returns null on any error. | `src/server/services/crm-channels.service.ts:34-90` |
| Personal accounts | `channels.owner_profile_id` (not in the Drizzle types; raw SQL), set to the session profile when the create body says `personal: true`. The catalog has no owner. | `src/routes/api/servers/[id]/channels/+server.ts:63-65`, `src/server/services/channel.service.ts:183-192` |
| Never-default precedent | `sendReminderMessage` requires an account, checks it in the catalog on the same target and never substitutes another. It resolves the `prd` gateway. | `src/server/services/reminder-egress.ts:53-113` |
| RPC errors | Timeout and close carry “(request sent)” once the request id is set; the socket `error` handler does not. Connect refusal is `gateway connect failed: <json>`; `ok:false` is `gateway <method> failed: <json>`; no gateway is a thrown error. The default timeout is 8 s. | `src/lib/server/gateway-rpc.ts:29,190-203,255-277,337-351` |
| Gateway send | `channels.send` answers `INVALID_REQUEST` for missing fields and `UNAVAILABLE` for “cannot send messages” before dispatch. Every adapter error becomes `UNAVAILABLE` with the error text. The WhatsApp adapter checks the listener before sending (no listener → “No active WhatsApp Web listener (account: <id>)…”). Text that sanitises to nothing returns `messageId: ""` without sending. | `gw:src/gateway/server-methods/channels.ts:263-299`, `gw:src/web/outbound.ts:31,47,111`, `gw:src/web/active-listener.ts:50-61` |
| Receive-only | `replies: 'none'` blocks the inbound auto-reply path only; a person can send from a Receive-only account. | `gw:src/web/inbound/access-control.ts:78-93` |
| Live refresh | `watchMessageChanges` coalesces hints, polls only while not subscribed, keeps `live` private and swallows refresh errors. The broadcast trigger fires on insert only. | `src/lib/realtime/message-refresh.ts:9-83`, `supabase/migrations/20261209120000_crm_message_broadcast.sql:84-118` |
| …663 | A primary claim on dev gateway row `protopi-dev` (org PINONITE), linked as a personal account; not a dev copy. | Kip, production read, 10 Dec |

## TO-BE (S1)

### Walk-through

The owner opens **Channels → WhatsApp** in PINONITE on build channel DEV.
1. The header reads “Dev gateway”.
2. The account filter shows “…663 (yours, Receive-only)”, with that account's chats on the dev gateway.
3. The owner opens a chat. Above the composer: “Sending from <label> · …663”. The owner sends.
4. The bubble shows **Sending**, then **Sent**, labelled …663. A reply from the phone appears within a second.
5. **New chat**: the owner enters a number, keeps “from …663”, and sends. The chat appears at the top.
6. On PRD the page shows only the production gateway's accounts and chats, or “This organisation has no production gateway”.

### Requirements

Each requirement has acceptance lines (**SC**); the [tasks](tasks.md) name the test for each.

**FR-01 Page and entry points.**
- **Pages:**
  - `/channels/whatsapp` (new, hub-native): the chat.
  - `/channels/whatsapp/diagnostics` (new): today's iframe through `loadPluginControlCenter`, with the `ai` gate unchanged. The static route shadows `/channels/[id]` for `whatsapp`.
- **Route access:** `/channels/whatsapp` → `crm:view`; `/channels/whatsapp/diagnostics` → `channels:view` (longest prefix wins). Sending needs CRM write (`/api/messages/send` → `crm`).
- **Card target:** `channelHref` gains a third argument, `canChat`. For `whatsapp`:
  - with `canChat` (`canViewPath('/channels/whatsapp')`) it returns `/channels/whatsapp`;
  - otherwise it returns `/channels/whatsapp/diagnostics` when `ai`;
  - otherwise it returns `/settings?s=comms`, as today.
- **Members without channels view:** the sidebar's channel plugins sit behind `channels:view`, so they cannot reach the page that way. The Home dock header (`OmnichatDock.svelte:361`) gains an **Open WhatsApp** link when `canViewPath('/channels/whatsapp')`. This is the only dock change.
- **Plugin switch:** `isPluginDisabledForOrg(orgId, gatewayId, 'whatsapp')` (new, in `src/server/services/plugin-org.service.ts`) reads one `plugin_org_disabled` row. Disabled → the page and its data reads return 404.
- **No gateway:** “This organisation has no <Dev|Production> gateway.”, with a link to diagnostics for `channels:view` holders.
- **Archetype:** `master-detail` (list and thread).
- **SC-01a:** with the switch off, the page and `view=accounts` return 404.
- **SC-01b:** the diagnostics page renders the iframe under its old gates.
- **SC-01c:** a member without `crm:view` gets 403 on the page, and the card sends them to diagnostics.
- **SC-01d:** a member with `crm:view` and no `channels:view` reaches the page from the dock link.
- **SC-01e:** with no gateway, the page shows the empty state and makes no data query.

**FR-02 Reads scoped to the gateway.** Every read on the page is scoped to the gateway resolved for (organisation, build channel). The conversation key is (organisation, gateway, account, peer).
- **Forms:** rows match `gateway_id in (target.gatewayId, target.serverId)` because ingest and Hub sends stamp different forms. The full SQL is in the [data model](data-model.md#scoped-list).
- **List:** grouped by `(account_id, chat_id)`; groups are not listed (`is_group is not true`).
- **Thread:** additionally includes rows with a null `gateway_id` whose account and chat match, so older mirrors show.
- **Mirror stamping:** S1 makes the reminder and reconfirm mirrors stamp the gateway uuid. `sendReminderMessage` returns `{ messageId, gatewayId }`; both callers pass `gatewayId` to `insertMessages`.
- **Unscoped reads unchanged:** the scope is a new function pair, not a change to the dock's or the CRM's reads.
- **No new index.** The list must finish within **250 ms** on a 120,000-row fixture, using the existing indexes (SC-02c).
- **SC-02a:** one account ID under two gateways shows each gateway's rows only on its own build channel.
- **SC-02b:** the dock's list and thread SQL and cache keys are byte-identical to today's.
- **SC-02c:** the budget test passes on the disposable Postgres lane. If it fails, S1 does not merge, and the index in [data model](data-model.md#if-the-budget-fails) becomes its own change first.
- **SC-02d:** a reminder sent after S1 shows in the page thread.

**FR-03 Usable accounts.** The account set for (organisation, gateway, profile):
1. Start from `readOrgChannelCatalog` on the resolved target, keeping `channel = 'whatsapp'` and dropping `isDevCopySlot` accounts.
2. Join the organisation's `channels` rows with `type = 'whatsapp'` and `gateway_id = target.gatewayId` on account **digits**. The join gives the label, `replies` and `owner_profile_id`.
3. A digit match to a row with an owner is a personal account. It is usable only by that owner and listed only for that owner.
4. A catalog account with no matching row is an organisation account.

Further rules:
- **Label:** `channels.label` if set, else the catalog name, else “WhatsApp”.
- **Sendable:** `enabled && linked !== false`.
- **Cache:** 30 s, keyed by organisation, gateway and profile. A catalog failure is not cached.
- **Catalog unavailable:**
  - reads fall back to the `channels` rows with the same owner rule (`catalog: 'unavailable'`, nothing sendable);
  - sends are refused with 503 `accounts_unavailable` (fail-closed).
- **SC-03a:** another member does not see the owner's personal …663.
- **SC-03b:** a dev-copy slot never appears.
- **SC-03c:** with the catalog unavailable, the list still renders and sends get 503.
- **SC-03d:** two reads within 30 s make one `channels.status` call.

**FR-04 Sending account always visible.** The page composer reads “Sending from <label> · …<last three digits>”, plus “Receive-only (the assistant does not answer on it; you can still send)” or “Not linked” when they apply. Each outgoing bubble shows its account. There is no account switch inside a thread.
- **SC-04:** the account line is visible before typing, for a thread and for New chat.

**FR-05 Account choice never substitutes a number.**
- **Named or thread account:** an account named in the request, or the thread's own account, that this person may not use returns 403 `account_not_usable`. There is no fall-through.
- **Thread without an account:** only then does the only usable account apply, or 409 `choose_account` (several) or 409 `no_account` (none).
- **The page:** it always sends `accountId`, so the page itself never reaches the 409s; they guard the route.
- **SC-05:** a thread on a colleague's personal account returns 403 and dispatches nothing. A named unusable account returns 403. A thread with no account and one usable account sends from it.

**FR-06 Send from the page: one service, a claim, typed outcomes.**
- **Opt-in:** a request to `POST /api/messages/send` that carries `accountId` (reply) or `to` with `accountId` (New chat) runs the new `sendFromPage`. Any request without `accountId`, and every call to `sendConversationMessage` and `sendContactMessage`, keeps today's path: no claim row, no new codes, the same account resolution.
- **Claim:**
  - the client send ID is a UUID;
  - before dispatch, the service inserts the ledger row with `chat_id = null`, `metadata.chatId`, `metadata.sendState = 'pending'`, `metadata.claimedAt` and `metadata.sentBy = ctx.profileId`;
  - the row is invisible to every reader keyed on chat (dock, CRM timeline, page) until it is finalized.
- **Finalize:**
  - `sent` and `unknown` set `chat_id`, which makes the row visible;
  - `refused` leaves `chat_id` null, so a refused send never appears anywhere (this replaces deleting the row, which `app_ledger` may not do);
  - every finalize busts the `messages` tag;
  - only `sent` enqueues the brain corpus.
- **Classification:** an ordered table in [contract 2](contracts/routes.md#classification). Anything not positively identified as before dispatch is `unknown`. S1 adds the “(request sent)” marker to the socket `error` handler in `gateway-rpc.ts`.
- **RPC timeout:** `channels.send` from the page uses `timeoutMs: 15000`.
- **Repeats:** a repeated client send ID returns the stored outcome (table in contract 2). A repeat with another chat or text returns 409 `client_id_conflict`.
- **Unscoped readers:** they see a `sent` or `unknown` page row as a sent message (Not covered).
- **SC-06a:** two identical POSTs dispatch once.
- **SC-06b:** a socket error after the request is written returns `unknown`, and a retry with the same ID does not dispatch.
- **SC-06c:** a no-listener answer returns 422 `refused` and the row stays invisible.
- **SC-06d:** a request without `accountId` follows today's path exactly (pinned test).
- **SC-06e:** a mismatched repeat returns 409.

**FR-07 Bubble states.** `pending | sent | failed | unconfirmed` (today's three plus one).

| From | Event (who emits it) | To | Test |
|---|---|---|---|
| — | `submit` (composer) | `pending` | T-B1 |
| `pending` | response `accepted` | `sent` | T-B2 |
| `pending` | response `refused` | `failed`, with Retry | T-B3 |
| `pending` | response `unknown` | `unconfirmed` | T-B4 |
| `pending` | no response within 30 s, or the fetch rejects (browser) | `unconfirmed`, with Retry | T-B5 |
| `failed` | `retry` (same ID; the server re-claims the refused row) | `pending` | T-B6 |
| `unconfirmed` | `retry` (same ID; the server returns the stored outcome, never re-dispatches) | that outcome's state | T-B7 |
| `unconfirmed` | `sendAgain` (after a warning; new ID) | old bubble stays, new bubble `pending` | T-B8 |
| `pending` or `unconfirmed` | thread read returns the row | the row's state: `sent → sent`, `unknown → unconfirmed` | T-B9 |

- **Precedence:** a terminal local state (`sent`, `failed`) is never replaced by a server row. A local `unconfirmed` may become `sent`.
- **Polling:** while a shown bubble is `pending` and younger than 60 s, the page refetches the thread every 3 s.
- **Stale pending:** the server returns a stored `pending` older than 60 s as `unknown`.
- **Scope change:** changing account or chat while a send is in flight keeps that send's bubble in its own thread; the response settles it there.

**FR-08 List status.** `watchMessageChanges` gains optional `onStatus(live: boolean)` and `onRefreshError(err)` callbacks; existing callers do not pass them. The page passes `fallbackMs: 15000`.

| Condition | Banner | Test |
|---|---|---|
| live and the account is linked | Live | T-L1 |
| subscribed once, now not live | Reconnecting… | T-L2 |
| no `profileId` (no subscription) | Updates every 15 s | T-L3 |
| catalog says `linked === false` | Account not linked | T-L4 |
| refresh error | Keeps the last list; “Last updated hh:mm” | T-L5 |
| scope change | Older responses are discarded | T-L6 |

**FR-09 New chat.**
- **Fields:** a number and a “from” account, which is preselected when only one is usable.
- **Validation:** `normalizeChannelUserId('whatsapp', input)` then `^\d{8,15}$`; otherwise 422 `invalid_recipient`.
- **Thread form:** the row's `chat_id` is `+<digits>`. The gateway writes inbound DMs as `senderE164 ?? chatId` (`gw:src/web/inbound/monitor.ts:271`).
  - When the gateway resolves the sender's number, which is the normal case, the reply joins the same thread.
  - When it cannot, the reply arrives under the raw JID and shows as a separate thread.
- **Existing thread:** the page checks its loaded list, then the server checks for rows under (gateway, account, `+digits`). If one exists, the page opens it and sends there.
- **Contacts:** no CRM contact is created.
- **Groups:** not supported.
- **Plugin switch:** a `to` send with the plugin off returns 404 `plugin_disabled`.
- **SC-09a:** an invalid number returns 422.
- **SC-09b:** a send to an existing thread adds no list entry.
- **SC-09c:** the plugin is off → 404.

**FR-10 Privacy.**
- **Read receipts:** opening a chat sends no read receipt; the page reads Postgres only.
- **Error bodies and Hub logs:** no full account numbers and no gateway text; masks keep the last three digits, as reminder egress does.
- **Chat IDs:** chat IDs in list and thread rows are the customer's number and do reach the browser, as they do in the dock today.
- **SC-10a:** opening a thread issues only `GET` requests.
- **SC-10b:** no error body contains the account ID or the gateway message.

### What S1 changes at merge, and undo

| Who | Sees | Undo |
|---|---|---|
| Organisations with the plugin enabled, with `crm:view` | The chat page, from the card and the dock link | Revert the PR |
| Members with `channels:view`, no `crm:view` | The card leads to diagnostics | Revert |
| Organisations without `ai` | The card opens the chat instead of Settings → Communications | Revert |
| Plugin disabled for the organisation | 404, as today | — |
| Everyone | Reminder and reconfirm mirrors carry a gateway | Revert (rows already stamped keep their value; harmless) |
| Dock, CRM, door follow-up | No change | — |

Rows written by S1 stay after a revert; `sent` and `unknown` rows look like ordinary sent messages, and `refused` rows stay invisible.

## Later slices (decisions only; each needs its own plan, tasks and review before build)

### S2 · CRM card and Home dock on the shared component

**Goal.** The dock and the CRM card render `ConversationThread`, with the account line and never-`default` on WhatsApp.

**Decided.**
- WhatsApp rules apply only to WhatsApp DMs; other channels behave as today.
- Door follow-up keeps `sendContactMessage` (D-19).
- Adding the account to the CRM timeline needs a `create or replace view` migration of `crm_contact_timeline` (R-15).
- S2 closes these S1 holes:
  - the dock and the CRM can send from a colleague's personal number (D-13);
  - `GET /api/messages?channel=whatsapp&accountId=…` without scope returns any account's chats to `crm:view` holders;
  - the dock and CRM reads mix gateways (D-1, D-6);
  - unscoped readers show `unknown` page rows as sent.

**Open findings.**
- R-16: the contact send path (contact → chat, a contact with no thread).
- R-17 and D-14: the dock key and what the unscoped list returns.
- R-17: what replaces `JourneyTimeline` rows in the card.
- D-2 and R-2: production effect on every organisation.

### S3 · WhatsApp connections per plan

**Goal (owner).** “limit whatsapp connections to 1-per org and unlimited for premium orgs.”

**Decided.**
- A connection is a distinct number in `channels` with `tenant_id` = the organisation.
- Only IDs with 8–15 digits count (D-10).
- One count-under-lock helper is called from `createChannel`, from `updateChannel` when the account changes, and from the import (D-8, R-18).
- A re-pair of a number the organisation already holds is never refused.
- On a refused create the wizard logs the just-paired account out with `channels.logout` (D-9).
- The allowance answer names each counted row by masked number and gateway label (D-10).
- The per-organisation count is read in production as a merge gate (D-10).

**Open findings.**
- R-18: the `ChannelLinking` QR entry outside the wizard; the pre-QR check before the number is known; the permission of the allowance route and what a non-200 does (D-20); error body `details`; `PLAN_LIMITS` types.

### S4 · Gateway `channels.send` hardening

**Goal.** A repeated send does not duplicate, and a send for one organisation cannot use another organisation's account.

**Decided.**
- No JWT (D-12, R-12, R-13).
- The gateway accepts a Hub-asserted organisation on the connect frame under shared-token auth, beside the existing user claim (`gw:src/gateway/server/ws-connection/message-handler.ts:1068-1081`).
- `channels.send` checks the asserted organisation against `resolveAccountOrgIds`. Scopes stay as they are; system sends pass their organisation too.
- The idempotency key is scoped by organisation and account, with a stated window (D-21).

**Open findings.**
- R-14: rollout across every gateway row the Hub can resolve, dev and prd.
- D-21: the window value.
- R-14: one concern per commit.

## Alternatives

| Choice | Picked | Rejected, and why |
|---|---|---|
| Where the chat lives | The plugin's hub-native page | A `whatsapp` module: its toggle ID collides with the plugin ID, and “absent = enabled” is coded in many readers |
| Sharing with CRM and Home | Later (S2), one channel-neutral component | Spec 163 slots: they break 163's one-slot rule |
| PRD and dev separation | `gateway_id` (both forms) | Account ID: production has one account ID under two gateways |
| S1 and the dock | Opt-in by `accountId`; the dock is unchanged | Moving the shared route in S1: it changes dock sends for every organisation without a picker or account line |
| Refused sends | Claim row with a null `chat_id`, set on finalize | Delete the row: `app_ledger` has no `delete`. A `sendState` filter in the dock reads: it breaks the dock's index-only scan and misses the CRM view |
| Index | None in S1; a measured budget | A new index: an operator step on a 1.6 GB table before merge |
| Gateway send | S4: harden `channels.send` | A new method; a per-user JWT (it replaces the connection's scopes and refuses every non-admin send) |

## Risks

- **Every organisation with the plugin enabled gets the page at merge**, Faces included. Kip confirms with the owner at merge.
- **Organisations without `ai` get a new card target** (the chat instead of Settings → Communications).
- **The budget can fail on production-sized data** even when the fixture passes. Then the page list is slow for the largest accounts until the index change ships.
- **A server crash between claim and finalize** leaves a hidden `pending` row. The sender's bubble shows `unconfirmed`; after a reload it is gone, though the message may have been delivered.
- **Other tabs** see a page send only after finalize; the sender's tab polls every 3 s while pending.
- **New chat has no rate limit of its own.** The claim row records the sender (`metadata.sentBy`).
- **History follows the gateway row.** If the organisation's lease moves to another candidate row (`src/server/services/gateway-lease.service.ts:29-32`), old rows stay under the old ID and the account list changes.
- **The assistant is not paused** by a Hub reply until the proposal slice 7 remainder ships.

## Not covered

- Everything in S2, S3 and S4 above.
- **Dock and CRM:** they may send from a colleague's personal number (closed by S2), and they read across gateways and accounts (S2).
- **Unscoped readers** show a page row in `unknown` as a sent message. This covers the dock, the CRM timeline and the outbound readers in door follow-up, the FAQ draft, reconfirm, the reminder window and the journey.
- **Gateway logs** keep the full recipient JID (`gw:src/web/outbound.ts:97-98,115-118`).
- Per-staff unread and the assistant pause (proposal slice 7 remainder); ticks, attachments, replies, reactions and typing (slices 8–10); group chats on the page.
- Whether the gateway's history backfill writes our own sends a second time.

## Verification

- **Hub PR:** `bun run check`, `bun run lint:design`, `bun run lint:tokens`, `bun run i18n:compile`, `bun run a11y`, focused Vitest, and `docs/artifacts/UI-ROUTE-CONTRACT.md`.
- **SQL behaviour and the budget:** the disposable Postgres lane `vitest.qa-native-postgres.config.ts`, with files registered in `scripts/qc/native-postgres-manifest.ts` (both exist at `40f9ca8f`).
- **After deployment:** the owner runs the walk-through on PINONITE, on DEV and on PRD.

## Open questions

Each has a pick; the build proceeds on the pick unless the owner says otherwise.
1. **Personal accounts on the page.** Pick: listed only for their owner (FR-03). The dock still shows those chats to every `crm:view` holder until S2.
2. **A catalog account with no Hub row.** Pick: an organisation account, labelled from the catalog.
3. **The dock link.** Pick: shown to every member who can open the page, on every channel's dock (one link, no badge).
