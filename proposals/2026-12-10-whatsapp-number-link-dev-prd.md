---
id: 2026-12-10-whatsapp-number-link-dev-prd
title: "WhatsApp number linked on the dev and production gateway of one organisation: two devices, one stored chat"
status: draft
created: 2026-12-10
updated: 2026-12-10
repos: [minion_hub, minion]
tags: [logic, data, migrations]
---

# WhatsApp number linked on dev and production: two devices, one stored chat

Revision 2 applies review round 1: a design review and a scope review, with the coordinator's
decisions. The findings table is at the end.

**Heads read:**

| Prefix | Repository | Head | Note |
|---|---|---|---|
| `hub:` | hub master | `7e0d1e11c928` | |
| `gw:` | gateway DEV | `712a23f2ed9` | No cited file changed since `8a78c54f0e0d`. |
| `meta:` | minion-meta dev | `bf5b53094c` | Spec 168 is merged here. |

Production facts are counts and structure only, read by Kip on 10 Dec. This proposal did not open the
production database.

## What the owner asked (10 Dec 2026, verbatim)

- "by org-only, I mean that both dev and prd can point to the same stored chat, meaning that if
  initially loaded on prd, then dev can add it, and viceversa. More like a LINK/bridge than a COPY."
- Cross-organisation: "No, same organisation only".
- Who replies: "Both, but each has different behaviors (recieve-only, allow-list, public/open)".
- Dev first, then production: "Yes, production is always the main one".
- 9 Dec: "it should be able to co-exist with it being registered to FACES if its a local dev server."

## The model

**Who can link.** A WhatsApp number can be linked on both gateways of one organisation: at most
one link on the `prd` gateway and one on the `dev` gateway, added in either order.

**Each link.** A link is an ordinary companion device with the ordinary handlers. It has its own
`channels` row, so it keeps its own reply behaviour.

**One stored chat.** Both links use the phone number as the account id, so they write the same
`clientId` for the same message, and the hub stores the message once.

**Main.** The `prd` link is the main link while it exists. "Main" is derived from the gateway
channel and is not stored. It decides only which link sends reminders, and reminders already go
through `prd` only (`hub:src/server/services/reminder-egress.ts:71-78`).

The reviewers agree this is the smallest model that meets the owner's words. Reading and sending
need no second device. Replying does: each link answers only messages its own socket delivers
(`gw:src/web/inbound/monitor.ts:416-484`).

**Order of the work.**

1. Store live inbound on Receive-only and allow-list numbers. This fixes the owner's own number
   today, with one device.
2. Store one row per message, whatever its origin.
3. Admit the second link.
4. Show the link.
5. Delete the dev copy code.

**Worked example: the number ending 663.**

| | What production has today |
|---|---|
| Claim | One `whatsapp_number_claims` row, on PINONITE's dev gateway. |
| `channels` rows | One on the dev gateway and two on the `prd` gateway. All are Receive-only, all personal (owner set), all inactive. |
| Ledger | Since the 06:59Z relink: 83,614 rows, every one from history. No live row in two hours. Direct messages stop at 07:10:58Z, the end of the history hand-over. |

After each slice:

| After | What happens to …663 |
|---|---|
| S1 | The dev link stores live inbound. The chat stops being frozen. |
| S2 | A reminder or a hub-sent message that a later history sync brings back merges into the existing row instead of jamming the outbox. |
| S3 | The owner pairs …663 on PINONITE's `prd` gateway from the wizard. The pairing claim, not an account start, creates the `prd` claim row. Personal carries over. `prd` becomes main, and both links stay Receive-only until a person changes one. |
| S4 | Both cards say "Also linked on …", and the spec 168 page shows the same thread on DEV and PRD. |

## Slice S1: store live inbound on Receive-only and allow-list numbers (gateway)

**AS-IS.**

- Access control runs before the debouncer, and a refusal `continue`s (`monitor.ts:469-484`).
- The ledger row is written only in the debouncer's flush (`monitor.ts:252-299`).
- A refused message is therefore never stored live. This covers a Receive-only account
  (`replies = 'none'`, `gw:src/web/inbound/access-control.ts:85-93`) and a sender outside an
  allow list (`:193-235`).
- History does not make up for it. It is recorded only when `messageLedger.backfillMessages` is on
  (`monitor.ts:216-226,906-908`), and WhatsApp does not replay it on reconnect (`:212-215`).
- Production confirms it on …663: history only, no live row.

**Limit of the finding.**

- `replies` comes only from the DB mirror. It is set only when `CHANNEL_CONFIG_SOURCE=db`
  (`gw:src/gateway/channel-mirror.ts:31`; `gw:src/channels/whatsapp/accounts.ts:162-177`;
  `access-control.ts:78-85`).
- In JSON mode, an account with no agent binding passes access control when the sender is allowed,
  and is stored. Its reply is skipped later (`gw:src/web/auto-reply/monitor/on-message.ts:141-149`).
- In JSON mode, only allow-list misses and `dmPolicy: 'disabled'` lose rows.
- The …663 evidence fits DB mode on PINONITE's dev gateway. Which mode each production gateway runs
  is unverified; checking it is gate G3.

**TO-BE.** Right after access control returns a refusal, record the same row an open account would
record for that message. Use the same fields as `monitor.ts:268-299`. Fire no `message_inbound` hook
and no flow trigger (`monitor.ts:300-306`). Each condition below is one condition in code:

| Message | Stored after S1 | Why |
|---|---|---|
| Direct message, Receive-only or allow-list refusal, `notify` | **Yes** | The slice's purpose |
| Group message refused by group policy | **Owner's answer (asked)** | One condition: `group` |
| Account with an owner (personal) | **Owner's answer (asked)** | One condition: the mirror entry is personal. The mirror carries no owner today (`gw:src/gateway/channel-hydrate.ts:21-34`), so S1 adds an optional `personal` to the hydration item. Absent means not personal, the same pattern as spec 043's `aiEnabled`. |
| `fromMe` (the phone, the other device, self-chat notes) | No | Open accounts drop `fromMe` direct messages (`access-control.ts:160-169`). Self-chat notes are `fromMe`. |
| Offline catch-up (`append`) | No | Open accounts skip it before the debouncer (`monitor.ts:486-491`). History records it. |
| Status and broadcast | No | Returned before access control (`monitor.ts:436-438`). |
| Account with member mode on | No | Access control refuses a Receive-only message before the member check (`access-control.ts:85-93` before `:179-192`), so membership is unknown. Spec 032 FR-007 keeps member chats out of the ledger (`monitor.ts:262-267`). The condition is `memberAgentsEnabled(accountId)`. |
| Sender blocked in WhatsApp | No | It never arrives. |

**After S1:** a Receive-only or allow-list number shows new inbound messages in the dock, the CRM
and the spec 168 page, with one device. Reminder replies on such a number reach the reply trigger
(`hub:src/routes/api/messages/ingest/+server.ts:49-77`).

**What looks broken if we stop here:** nothing new.

**Undo:** revert the gateway. Rows already stored stay.

## Slice S2: one stored row per message, whatever its origin (hub)

**AS-IS. Three writers produce a row for the same WhatsApp message under different ids:**

| Writer | `client_id` | `message_id` | Source |
|---|---|---|---|
| Gateway live or history | `whatsapp:<accountId>:<messageId>` | set | `gw:src/infra/message-ledger-types.ts:91-98,118-120`, `gw:src/web/inbound/history-messages.ts:51-64` |
| Hub compose, CRM card | the UI's id or `crm-send:<contact>:<ms>` | `null` | `hub:src/server/services/crm-send.service.ts:27-41,60-116` |
| Hub compose, dock | the UI's id or `omni-send:<chat>:<ms>` | `null` | `crm-send.service.ts:123-177` |
| Hub page send (spec 168) | a UUID claimed before dispatch | `null` on every finalize | `meta:specs/168-whatsapp-chat-plugin/data-model.md:115-131` |
| Reminder, reconfirm | `rem-…`, `reconf-…` | set | `hub:src/server/services/reminders.service.ts:296-309`, `hub:src/server/services/reconfirm.service.ts:605-618` |

The gateway does not record `channels.send` sends, but it returns `messageId`
(`gw:src/gateway/server-methods/channels.ts:289-295`). Two failures follow, and both exist today on
one device:

1. **A hub compose or page send, then history:** the history row has a new `client_id` and the
   partial unique index ignores the mirror's null `message_id`
   (`meta:supabase/migrations/20260603074413_messages_rls.sql:17-19`). The result is two rows.
   `app_ledger` cannot delete either one (`:14`).
2. **A reminder, then history:** the history row violates
   `(org_id, channel, account_id, message_id)`. The bulk insert fails, and the per-row fallback
   rejects the row (`hub:src/server/services/messages.service.ts:254-271`). Ingest does not
   acknowledge it (`ingest/+server.ts:86-91`). The gateway retries it every 60 s or less, without a
   cap (`gw:src/infra/message-ledger.ts:253-262`,
   `gw:src/infra/message-ledger-flusher.ts:122-127`).

   A second link's history sync makes this certain for every reminder in the sync window. Each one
   also pushes its batch into per-row inserts.

**TO-BE:**

1. **A hit on the message index means "already stored".**
   - Where: the per-row fallback in `insertMessagesDetailed`.
   - Trigger: a `23505` on `messages_org_channel_account_msg_uniq`. `messageSqlState` already reads
     the code (`messages.service.ts:146-161`).
   - Action: update the existing row with the "fill nulls" rule below, and acknowledge the incoming
     `client_id` as accepted. Insert nothing.
   - Untouched: `chat_id`, `sender_id`, `direction` and `gateway_id` stay as the first writer set
     them. The reminder mirror's `chat_id = null` is deliberate and is kept.
   - This also ends today's endlessly retried row.
2. **Every hub mirror stores the returned message id.**
   - `sendContactMessage` and `sendConversationMessage` write the `messageId` that `channels.send`
     returns, when it is non-empty. Client ids are not re-keyed.
   - The spec 168 page's `sent` finalize also sets `message_id`. The claim row keeps its UUID, so
     its repeat rules are unchanged. This is a one-line amendment to spec 168's data model
     (`data-model.md:131`); `unknown` and `refused` keep `null`.
3. **The upsert fills nulls and never overwrites.**
   - Today the conflict `set` overwrites `agent_id`, `session_key`, `success` and `error` with the
     newcomer's values (`messages.service.ts:109-113`). History rows carry none of them, so history
     erases routing.
   - Change each to `coalesce(messages.x, excluded.x)`, the direction `sender_name` already uses
     (`:114-116`).
   - The cost: a stored `error` can no longer be cleared by a later copy. No producer relies on
     that. A failed gateway send has no message id, so it gets a random `client_id` and never meets
     its successful retry. Routing patches use their own `UPDATE` (`applyRoutingPatches`,
     `messages.service.ts:328`).
4. **Existing mirror rows without a message id stay duplicated** after a history import. Matching
   them needs the WhatsApp id, which only the history row carries, and a content-and-time match is
   a guess. The duplicates are bounded by hub compose sends made before S2 that fall inside a sync
   window.

**After S2:** a reminder or a hub-sent message that history brings back merges into one row, and
nothing loops in the outbox.

**What looks broken if we stop here:** hub sends made before S2 keep their history duplicate.

**Undo:** revert the hub. Rows written meanwhile are valid under the old code.

## Gates before S3 is specified

| Gate | Why | How it is checked |
|---|---|---|
| **G1: the same `key.id` on two devices** | The whole merge depends on it, for inbound messages and for each device's view of the other's sends. | No code is needed. Pair one throwaway number on two gateways, one of them with the hub unreachable: pairing fails open (`gw:extensions/whatsapp/src/pairing.ts:331-333`). Compare the `messageId` of the same messages in both gateways' local outbox. |
| **G2: one database for the dev gateway and both builds** | One stored chat assumes it. | Kip, production read, counts only: `messages` rows stamped with the dev gateway's id since the …663 relink. The 83,614 history rows Kip read are this check if they came from the production `messages` table; confirm the table. The claim row for …663 already proves the dev gateway reaches the production hub for claims. |
| **G3: both gateways run `CHANNEL_CONFIG_SOURCE=db` with a hydrated mirror** | S3's guards come through the mirror. In JSON mode nothing reaches the gateway. | Read-only check of each gateway's environment, plus the mirror size and org-tagged count the gateway already exposes (`mirrorMeta`, `accountOrgsFromMirror`, `gw:src/gateway/channel-mirror.ts:131-147`). |

## Slice S3: admit the second link (hub, plus a small gateway change)

### Claims

**AS-IS.**

- `whatsapp_number_claims.number` is the primary key
  (`hub:supabase/migrations/20261204120000_whatsapp_number_claims.sql:9-14`).
- The claim writes with `on conflict (number)` (`hub:src/routes/api/gateway/whatsapp/claim/+server.ts:214-221`).
- `20261210012000_whatsapp_number_claims_repair.sql:43-80` raises on any shape other than four
  columns and the primary key `(number)`. It runs once.
- The repository has no down migrations.

**Rollout in four steps.** The claim route must never answer 500 while the key changes. The gateway
reads any non-2xx as "unreachable" and starts the account anyway (`gw:src/web/number-claim.ts:62-63`,
`gw:extensions/whatsapp/src/number-claim-gate.ts:64-89`).

1. **Migration, after `20261210012000`:** add a nullable `channel` and backfill it from
   `gateway.channel`. That column is already `not null default 'prd'`
   (`hub:supabase/migrations/20260719210000_gateway_channel_lease.sql:13`). The primary key stays
   `(number)`.
2. **Deploy claim code that does not depend on the key, on every hub build that writes claims:**
   - take `pg_advisory_xact_lock` on the number;
   - select the number's rows;
   - decide;
   - plain `insert` or `update`, writing `channel`.

   Answers are the same as today.
3. **Migration:** set `channel` to not null, with the check `in ('dev','prd')`, and swap the
   primary key to `(number, channel)`.
4. **Deploy the second-side grant.**

Undo is a forward migration back to the primary key `(number)`. It refuses to run while any number
has two rows.

**Grant rule.** Under the lock, grant `(number, caller's channel)` when all of these hold:

1. The caller's side is free, or its row is the caller's own. The own-row case covers repeat
   claims and the pairing rename.
2. Every other row for the number is on a gateway of the caller's organisation. The cross-org
   answer and the alerts are unchanged (`claim/+server.ts:188-209,234-240`).
3. The caller's `accountId` equals the other row's `account_id`.
4. A new second-side row is created only by a pairing claim: the request body carries
   `fromAccountId`. Pairing sends it (`gw:extensions/whatsapp/src/pairing.ts:320-324`); an account
   start does not (`number-claim-gate.ts:45`). `JSON.stringify` drops an undefined field
   (`number-claim.ts:58`), so the hub reads its presence from the raw body before defaulting it
   (`claim/+server.ts:111-114`).

   A start claim only confirms an existing row. Production already has the case this prevents:
   …663 has `channels` rows on PINONITE's `prd` gateway with no claim there. After S3 a restart of
   that gateway still gets `held`.

**Other claim details.**

- **Holder lookup:** order by the other side first, so the answer names the right holder.
  `limit 1` today has no order (`claim/+server.ts:224-232`).
- **Stored `channel` differs from `gateway.channel`:** the route allows demoting a Dev
  registration (`claim/+server.ts:149`). On a mismatch, the caller's own row is moved to the live
  channel when that side is free, and refused otherwise.

**Condition 3 refused** (a different account id; only possible when one side was not re-keyed to
the phone, `pairing.ts:307-339`):

- **What the person sees:** the answer stays `{ claimed: false, holder: { gateway } }` with
  `holder.gateway` a string. Any other shape reads as unreachable and the account would start
  (`number-claim.ts:95-100`). The holder text is
  "<gateway>/<account> (different account ID)". The gateway unlinks the new device and shows
  "This number is already linked on <holder>. Remove it there first."
  (`pairing.ts:325-329`).
- **Remedy:** remove the older side in the hub and pair it again on a current gateway. Rows already
  stored under the old account id stay in their own thread; new rows use the phone id.
- **Before build:** read …663's dev `account_id`. If it is not the phone, the worked example fails
  here.

### Personal

**Where the row is born.** The second side's `channels` row is created by the wizard POST, which
takes `replies`, `allowFrom` and `personal` from the request
(`hub:src/routes/api/servers/[id]/channels/+server.ts:59-65`;
`hub:src/server/services/channel.service.ts:150-192`). It is not created by channel sync, which
imports only accounts already tagged (`hub:src/server/services/channel-sync.service.ts:119-122`).

**Rule, applied in `createChannel` and in channel sync:**

- An account id is personal if any of the organisation's `channels` rows for that id has an owner.
  The new row takes that owner.
- A second row with a different owner is refused.
- A new link defaults to Receive-only, the column default (`meta:packages/db/src/pg/schema/channels.ts:62`).

Without this rule, a `prd` row without the owner makes the personal …663 visible to every
`crm:view` member on PRD.

### Gateway guards while a number has two claim rows

**Source.** The hub adds an optional `link: { side: 'dev' | 'prd' }` to the hydration item while
both claim rows exist. This follows spec 043's `aiEnabled` pattern (`channel-hydrate.ts:21-34`):
absent means no link, so an older hub changes nothing. Both guards need G3.

**Loops.**

- The `fromMe` refusal applies only to direct messages to third parties (`access-control.ts:160-169`).
- The echo tracker holds only this process's own texts
  (`gw:src/web/auto-reply/monitor/echo.ts:19`, `on-message.ts:166-171`).
- So with both links answering, self-chat loops, and so do groups with activation `always`
  (`gw:src/web/auto-reply/monitor/group-gating.ts:124-141`).
- **Rule:** while `link` is set, every `fromMe` message is refused for auto-reply and not recorded
  live, in direct messages, groups and self-chat alike. History records it as `outbound`.
- **Cost:** self-chat with the assistant is off on both sides while the number is linked.

**Sends that no person typed, from the dev link.**

- Auto-replies go through `msg.reply` (`gw:src/web/auto-reply/deliver-reply.ts:101,220,228`).
- Every other WhatsApp send passes one function, `sendMessageWhatsApp`
  (`gw:src/web/outbound.ts:17-30`). That includes:
  - `channels.send` (`gw:extensions/whatsapp/src/channel.ts:371-383`);
  - agent tools, cron and deliveries (`gw:src/infra/outbound/deliver.ts`);
  - the flows relay (`gw:extensions/flows/src/relay/index.ts:101`);
  - alert-watcher (`gw:extensions/alert-watcher/src/notifier.ts:54`).
- Receive-only gates none of them.
- **Rule:** while `link.side === 'dev'`, `sendMessageWhatsApp` refuses a send unless it came
  through the `channels.send` RPC. The handler passes `origin: 'rpc'`.
- **Result:** a person on the DEV build can still reply, and flows, cron, agent tools and alerts on
  the dev gateway cannot speak from the real number.
- **Existing mechanism found:** the dev copy's hub-issued send permit
  (`hub:src/server/services/whatsapp-dev-copy.service.ts:131-167`). It is not reused, because it is
  deleted in S5 and covers person sends only.

**Chat ID per device.**

- History resolves the chat ID with `jidToE164(jid)` and no LID lookup (`monitor.ts:773-776`).
- The live path uses the LID lookup (`monitor.ts:384-385`).
- `chat_id` is first-writer, so one conversation can split into a LID thread and an E.164 thread.
  This happens on one device today.
- **Fix:** history uses the same `resolveInboundJid` as the live path. S2's "already stored" rule
  never overwrites `chat_id`.

### Dev copy closed in this slice

- The hub refuses `can-pair-dev-copy` and `claim-dev-copy` (`claim/+server.ts:152-162`).
- The "WhatsApp dev copies" box is hidden (`hub:src/lib/components/channels/ChannelsTab.svelte:18,376-379`).
- Release and removal stay open, so the zero existing rows can still be cleaned up.
- The same-organisation fix in progress (meta #1273 and the hub change) merges first, because S3
  comes later.

### After S3

- **What a person can do:** pair a number on the other gateway of the same organisation, in either
  order, from the wizard. It starts Receive-only, merges into the same chat, and `prd` becomes main.
- **What looks broken if we stop here:**
  - the cards do not say the number is linked;
  - the spec 168 page on each build shows only rows its own gateway wrote first;
  - the hub's persisted-rows figure for the second link stays near zero. It counts by
    `created_at >= since` (`messages.service.ts:296-315`), and merged rows are not new. The
    gateway's delivery figure does count them.
- **Undo:** remove one side in the hub. `release` deletes only that row (`claim/+server.ts:179-186`).
  Then revert the code; the key stays until the forward migration.

## Slice S4: show the link (hub, spec 168 amendment)

- **Cards:** each side's card shows "Also linked on the <Dev|Production> gateway", and the `prd`
  side shows "Main". This replaces the dev copies box.
- **Sync readout:** for a linked second side, the readout shows the gateway's delivery count, not
  the persisted count.
- **Spec 168 read rule, FR-02:**
  - Rule: an account whose number the target gateway holds a claim for reads by
    `(org_id, account_id)`, without the `gateway_id` predicate. Every other account keeps the
    gateway scope.
  - It depends on the target's own claim, not on both claims existing. So removing one side hides
    nothing the other side can still use.
  - SC-02a changes for claimed numbers: rows of that account show on the build that holds the claim.
  - FR-03 drops `isDevCopySlot` in S5.
- **Cut:** the double-reply warning with allow-list overlap, and the composer's "(Dev)/(Production)"
  suffix. The card already says the number is linked, and the page header names the build
  (`meta:specs/168-whatsapp-chat-plugin/spec.md:102`).
- **Which device a reply leaves from:** the current build's gateway
  (`hub:src/lib/server/gateway-rpc.ts:337-343`). No change.
- **What looks broken if we stop here:** nothing.
- **Undo:** revert. No data is written.

## Slice S5: delete the dev copy code (hub, gateway, meta)

Nothing depends on the dev copy at runtime. An old gateway gets 400 and fails closed
(`number-claim.ts:119-133`, `channel.ts:524-537`).

| Repo | Remove |
|---|---|
| Hub | the dev actions in `claim/+server.ts:9-16,104-177`; `src/server/services/whatsapp-dev-copy.service.ts`; `src/routes/api/servers/[id]/channels/whatsapp-dev-copies/+server.ts`; `src/lib/components/channels/WhatsAppDevCopies.svelte` and `ChannelsTab.svelte:18,376-379`; the dev-copy branch of `src/lib/components/channels/WhatsAppQrPairing.svelte`; `src/lib/services/gateway/whatsapp.ts` (dev-copy calls); `src/lib/services/gateway/platform-admin-methods.ts` (the `whatsapp.devCopy.*` entry); migration dropping `whatsapp_dev_copy_claims` and `whatsapp_dev_copy_sends` (zero rows) |
| Hub, kept | the ingest drop of `dev-copy-` slot rows (`ingest/+server.ts:26-33`) until no deployed gateway runs dev-copy code. Its two helpers move into the ingest route, because their file is deleted (`ingest/+server.ts:14`). |
| Gateway | `extensions/whatsapp/src/dev-copy-rpcs.ts`; `src/web/dev-copy-identity.ts`; `monitorWhatsAppDevCopy`; the branches in `extensions/whatsapp/src/channel.ts:92,483,524-545,636-661`; `extensions/whatsapp/index.ts` (import, RPC registration, start branch near line 172); `src/web/session.ts` (dev-copy imports and branches); the dev-copy functions in `src/web/number-claim.ts`; `src/gateway/server-core/server-channels.ts:304,604`; `src/gateway/channel-health-monitor.ts:96`; `src/plugin-sdk/channels/whatsapp.ts` (re-exports) |
| Meta | spec 199 marked superseded; spec 168 FR-03 drops `isDevCopySlot` |

Exact line ranges for the files listed without them are fixed when S5 is specified.

**Undo:** revert. The tables come back empty when `20261209080000_whatsapp_dev_copies.sql` is
re-run.

## Failure and removal

| Event | Result |
|---|---|
| One side logged out from the phone | That socket ends. Its claim stays; only "Remove account" releases it. If `prd` is down, reminders fail with "disabled or not linked" (`reminder-egress.ts:100-103`). They do not fall back to dev. |
| One side removed in the hub | Only that row goes. The other side keeps reading the whole chat (S4 rule). Its own `link` flag clears, so its `fromMe` and dev-send guards lift. |
| A gateway row deleted | `on delete cascade` drops its claim (`20261204120000…sql:11`). |
| Lease failover to another gateway on the same channel | The new holder's pairing is refused while the old row exists, the same as today. Failover moves service, not sessions (`hub:src/server/services/gateway-lease.service.ts`, `revalidateChannelLease`). |
| Number re-registered on another phone | Expected (not verified) to unlink every companion device. Both sides log out and keep their claims. Re-pairing re-keys to the same phone id. |

## Findings, review round 1

| Finding | Decision | Where |
|---|---|---|
| Design B1: hub sends duplicated, fix late and partial | Resolved: S2 before the link; all mirrors store the message id; ingest treats an index hit as stored; old rows stated | S2 TO-BE 1, 2, 4 |
| Design M1: reminder rows retried forever | Resolved: same ingest rule, in S2 | S2 AS-IS 2, TO-BE 1 |
| Design M2: key change breaks the running claim code | Resolved: four-step rollout | S3 Claims |
| Design M3: blocked duplicates start without pairing | Resolved: a new row only on a pairing claim | S3 grant rule 4 |
| Design M4: `fromMe` loops in groups and self-chat | Resolved: refuse all `fromMe` for auto-reply while linked | S3 Gateway guards |
| Design M5: S3 stored more than stated | Resolved: table of what is and is not stored; personal and groups each one condition | S1 TO-BE |
| Design M6: personal row born in the wizard | Resolved: rule in `createChannel` and channel sync | S3 Personal |
| Design M7: removing one side hides rows | Resolved: exemption from the target's own claim | S4 read rule |
| Design m1: claim rule wording | Resolved: own-row clause, holder order, string holder, live channel | S3 grant rule and details |
| Design m2: finding holds in DB mode only | Resolved: limit stated, G3 | S1 limit, Gates |
| Design m3: coalesce order | Resolved: existing value first | S2 TO-BE 3 |
| Design m4: removal list incomplete | Resolved: list completed | S5 |
| Design, not covered: non-typed dev sends | Resolved: `origin: 'rpc'` rule | S3 Gateway guards |
| Design, not covered: one database | Resolved: G2 | Gates |
| Design, not covered: chat ID per device | Resolved: history uses the LID lookup | S3 Gateway guards |
| Design, not covered: history progress | Resolved: delivery count shown | S3 After, S4 |
| Design, not covered: two agents, last-writer routing | Not adopted: both links default Receive-only; two bound links are an owner choice. Routing patches stay last-writer. | Not covered |
| Zoom-out M1: start claim grants | Resolved (same as design M3) | S3 grant rule 4 |
| Zoom-out M2: Receive-only fix ordered third | Resolved: now S1 | S1 |
| Zoom-out M3: duplicates, no re-key needed | Resolved: no re-key; message id plus index hit | S2 |
| Zoom-out M4: dev copy stays a rival | Resolved: admission closed in S3; deletion S5 | S3 Dev copy closed |
| Zoom-out m1: `fromMe` stored as outbound in S3 | Resolved: cut from S1 | S1 TO-BE |
| Zoom-out m2: double-reply warning | Resolved: cut | S4 |
| Zoom-out m3: composer suffix; "else the only row" | Resolved: cut both | S4; The model |
| Zoom-out m4: personal has no slice | Resolved (same as design M6) | S3 Personal |
| Zoom-out m5: condition-3 refusal unhandled | Resolved: what is seen, the remedy, …663 id read before build | S3 Condition 3 |
| Zoom-out m6: removal holes, early `key.id` proof, migration order | Resolved: S4 rule, G1, step 1 sorts after the repair | S4, Gates, S3 Claims |

## Not covered

- More than one link per side.
- Links across organisations (refused).
- WhatsApp Cloud API numbers; Telegram and Discord.
- Group chats on the spec 168 page.
- Moving a session on failover.
- Two bound links each running its own agent session. Routing patches are last-writer
  (`messages.service.ts:328-345`).
- The `channels.send` callers that use the platform gateway: finances daily, notify-user and
  identity verify.

## Open questions for the owner

**Already asked on the item (answers pending):**

- Store live inbound for Receive-only and allow-list numbers.
- Include personal numbers and groups in that.
- A dev link writing real history.
- Merge and build.

**New:**

| # | Question | Pick |
|---|---|---|
| N1 | While a number is linked on both gateways, self-chat with the assistant is off on both sides. This is the cost of stopping loops. Accept? | Yes |
| N2 | While linked, the dev gateway may not send from the number by itself (flows, cron, agent tools, alerts); a person on the DEV build still can. Accept? | Yes |

## Not verified

- G1 (`key.id` on two devices), G2 (the source table of Kip's 83,614 rows) and G3 (config mode of
  each production gateway).
- …663's dev `account_id`.
- That Baileys delivers the other device's sends as `notify`. The loop guard does not depend on it.
- `jidToE164` and `isSelfChatMode` in `gw:src/utils.ts`. I did not read them.
