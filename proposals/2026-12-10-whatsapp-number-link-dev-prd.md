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

Revision 4 applies review round 3. S1 and S2 are designed slices. S3, S4 and S5 are now directions,
and each needs its own spec. The review findings tables are in the pull request description.

**Heads read:**

| Prefix | Repository | Head | Note |
|---|---|---|---|
| `hub:` | hub master | `7e0d1e11c928` | |
| `gw:` | gateway DEV | `1eb353fdbc2` | Of the files cited here, only `src/infra/message-ledger.ts` and `message-ledger-hooks.ts` changed since `712a23f2ed9` (#409, a live upload lane). |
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

**One stored chat.** Both links key the account by the phone number as the listener spells it,
`+<digits>` (`gw:extensions/whatsapp/src/pairing.ts:132-133,229`). They therefore write the same
`clientId` for the same message, and the hub stores the message once.

**Main.** The `prd` link is the main link while it exists. It decides only which link sends
reminders, which already go through `prd` only (`hub:src/server/services/reminder-egress.ts:71-78`).
Replying needs a device: each link answers only messages its own socket delivers
(`gw:src/web/inbound/monitor.ts:416-484`).

**Order of the work.** S1 stores live inbound on Receive-only and allow-list numbers and gives
each contact one chat ID; with one device, it fixes the owner's own number if the owner includes
personal numbers (open question 2). S2 stores one row per message, whatever its origin. S3 to S5
are directions: admit the second link, show it, delete the dev copy code.

**Worked example: the number ending 663.**

| | What production has today |
|---|---|
| Claim | One `whatsapp_number_claims` row, on PINONITE's dev gateway. |
| `channels` rows | One on the dev gateway and two on the `prd` gateway. All are Receive-only, all personal (owner set), all inactive. |
| Ledger | Since the 06:59Z relink: 83,614 rows, every one from history. No live row in two hours. |
| Chat IDs | 54,768 direct rows in 1,181 chats under a phone number; 11,884 direct rows in 195 chats under an `@lid` value; 52,771 group rows in 119 groups; 600 newsletter rows in 1 chat. |

| After | What happens to …663 |
|---|---|
| S1 | If the owner includes personal numbers, the dev link stores live inbound and the chat stops being frozen. A `@lid` chat whose mapping the gateway knows moves to the phone number on its next row, so it stays one thread. |
| S2 | A reminder, a hub-sent message or an auto-reply that a later history sync brings back merges into the existing row. |
| S3 | The owner pairs …663 on PINONITE's `prd` gateway; `prd` becomes main; both links stay Receive-only until a person changes one. |

## Slice S1: store live inbound on Receive-only and allow-list numbers, one chat ID per contact (gateway, plus one hub ingest rule)

**AS-IS.**

- Access control runs before the debouncer, and a refusal `continue`s (`monitor.ts:469-484`).
- The ledger row is written only in the debouncer's flush (`monitor.ts:252-299`).
- A refused message is therefore never stored live. This covers a Receive-only account
  (`replies = 'none'`, `gw:src/web/inbound/access-control.ts:85-93`) and a sender outside an
  allow list (`:193-235`).
- History does not make up for it. It is recorded only when `messageLedger.backfillMessages` is on
  (`monitor.ts:216-226,906-908`), and WhatsApp does not replay it on reconnect (`:212-215`).
- Production confirms it on …663: history only, no live row.

**Limit of the finding.** `replies` comes only from the DB mirror, set only when
`CHANNEL_CONFIG_SOURCE=db` (`gw:src/gateway/channel-mirror.ts:31`;
`gw:src/channels/whatsapp/accounts.ts:162-177`). In JSON mode only allow-list misses and
`dmPolicy: 'disabled'` lose rows (`gw:src/web/auto-reply/monitor/on-message.ts:141-149`). Which mode
each production gateway runs is gate G3.

**TO-BE.** Right after access control returns a refusal, record the same row an open account would
record for that message. Use the same fields as `monitor.ts:268-299`. Fire no `message_inbound` hook
and no flow trigger (`monitor.ts:300-306`). Each condition below is one condition in code:

| Message | Stored after S1 | Why |
|---|---|---|
| Direct message, Receive-only or allow-list refusal, `notify` | **Yes** | The slice's purpose |
| Group message refused by group policy | **Owner's answer (asked)** | One condition: `group` |
| Account with an owner (personal) | **Owner's answer (asked)** | One condition: the mirror entry's `ownerProfileId`. The hub already sends it in every hydration item, `null` for an organisation account (`hub:src/server/services/channel-publish.service.ts:96-98,124`). The gateway drops it when parsing (`gw:src/gateway/channel-hydrate.ts:54-60`); S1 keeps it, so this needs no hub change. A missing key fails closed: under an exclusion, an item without `ownerProfileId` counts as personal and is not stored. |
| `fromMe` (the phone, the other device, self-chat notes) | No | Open accounts drop `fromMe` direct messages (`access-control.ts:160-169`). |
| Offline catch-up (`append`) | No | Open accounts skip it before the debouncer (`monitor.ts:486-491`). History records it. |
| Status and broadcast | No | Returned before access control (`monitor.ts:436-438`). |
| Account with member mode on | No | Access control refuses a Receive-only message before the member check (`access-control.ts:85-93` before `:179-192`), so membership is unknown. Spec 032 FR-007 keeps member chats out of the ledger (`monitor.ts:262-267`). The condition is `memberAgentsEnabled(accountId)`. |
| Sender blocked in WhatsApp | No | It never arrives. |

### One chat ID per contact

**AS-IS.** For a direct chat that WhatsApp addresses by `@lid`, live and history store different
chat IDs.

- `jidToE164` resolves an `@lid` value only through a stored LID mapping. It looks in the `authDir`
  it is given, then in the default account's folders (`gw:src/utils.ts:155-170,172-185,187-210`).
- Live passes the account's `authDir` and the socket's LID lookup (`monitor.ts:384-385`). A direct
  message that does not resolve is dropped (`monitor.ts:448-451`). One that resolves is stored under
  the phone number (`monitor.ts:271`).
- History passes no `authDir` (`monitor.ts:773-776`). For an account with its own auth folder, the
  lookup misses and the row keeps the `@lid` value (`gw:src/web/inbound/history-messages.ts:49`).
- …663 has 11,884 such rows in 195 chats. S1 is what first adds live rows to them, so without a fix
  each of those contacts becomes two threads.

**TO-BE: a repair where the gateway knows the mapping.**

- **History:** `recordHistoryMessages` passes `{ authDir: options.authDir }` to `jidToE164`
  (`monitor.ts:773-776`). New history rows use the phone wherever the account's stored mapping
  knows it.
- **Any row the gateway resolved from `@lid` carries the old value as `lidChatId`.** That covers
  live inbound, history and outbound rows. The ledger folds unknown keys into `metadata`
  (`gw:src/infra/message-ledger-types.ts:104-112`), and ingest stores `metadata`
  (`hub:src/server/services/messages.service.ts:38,101`), so neither row type changes.
- **Hub ingest rule:** for any accepted direct row with a phone `chat_id` and a
  `metadata.lidChatId`, update that organisation's rows with the same `channel` and `account_id`
  whose `chat_id` equals the `lidChatId`, and set `chat_id` to the phone. A stored `chat_id` may
  change from an `@lid` value to a phone number, never any other change; the rule checks both
  shapes.
- **Idempotent, one-way.** History resolves only from the stored mapping, with no socket lookup
  (`gw:src/utils.ts:187-210` against `:212-239`). So later history can write `@lid` again for a
  contact the mapping does not know yet. That chat heals on the next row that carries the mapping.
  The move is never reversed. The triggering row's `metadata.lidChatId` is the record of the old
  value.
- **Index:** `messages_org_chat_idx (org_id, channel, chat_id, occurred_at)` serves the update
  (`meta:packages/db/src/pg/schema/messages.ts:43`). Neither unique index contains `chat_id`.
- **Why not keep `@lid` on the live path:** the gateway cannot know what is stored, so it would
  have to keep `@lid` for every account. Accounts with only live rows store the phone today, so
  their threads would split.
- **Ship order:** hub first. The rule does nothing until rows carry `lidChatId`. A gateway shipped
  first would split the 195 chats on …663 until the hub rule lands.
- **The move never fails the batch.** A failed or slow move does not fail the acknowledgement of
  the batch; the rule is idempotent, so the next row that carries the mapping retries it. Size on
  …663 today: 195 `@lid` chats, median 15 rows, 14 over 200 rows, 2 over 1,000, largest 1,614.
- **CRM points for the S1 spec:**
  - The activity trigger fires on a `chat_id` update and rebuilds the contact once per moved row
    (`hub:supabase/migrations/20260825100000_crm_contact_activity_rollup.sql:208-239,270-273`).
    The cost grows with the square of one chat's size, once per chat.
  - A CRM identity stored under the `@lid` value (`external_id = chat_id`) needs a stated outcome
    once its rows move.

**After S1:** a Receive-only or allow-list number shows new inbound messages in the dock, the CRM
and the spec 168 page, with one device. Reminder replies reach the reply trigger
(`hub:src/routes/api/messages/ingest/+server.ts:49-77`).

**What looks broken if we stop here:** a Receive-only number shows inbound only. The owner's replies
typed on the phone are `fromMe` direct messages, not stored live (`access-control.ts:160-169`), as on
every account today.

**Undo:** revert the gateway, then the hub. Stored rows stay, and moved rows stay moved; the old
live path writes the phone too.

## Slice S2: one stored row per message, whatever its origin (hub and gateway, spec 168 amendment)

**AS-IS. Six writers produce a row for the same WhatsApp message under different ids:**

| Writer | `client_id` | `message_id` | Source |
|---|---|---|---|
| Gateway live inbound, history, `deliver.ts` sends | `whatsapp:<accountId>:<messageId>` | set | `gw:src/infra/message-ledger-types.ts:91-98,118-120`, `gw:src/web/inbound/history-messages.ts:51-64` |
| Gateway auto-reply | random | `null` | No `messageId` is passed (`gw:src/web/auto-reply/monitor/process-message.ts:741-750`); `reply` returns nothing (`gw:src/web/inbound/monitor.ts:626-629`). |
| Hub compose, CRM card | the UI's id or `crm-send:<contact>:<ms>` | `null` | `hub:src/server/services/crm-send.service.ts:27-41,60-116` |
| Hub compose, dock | the UI's id or `omni-send:<chat>:<ms>` | `null` | `crm-send.service.ts:123-177` |
| Hub page send (spec 168) | a UUID claimed before dispatch | `null` on every finalize | `meta:specs/168-whatsapp-chat-plugin/data-model.md:115-131` |
| Reminder, reconfirm | `rem-…`, `reconf-…` | the send result, `null` when none | `hub:src/server/services/reminders.service.ts:286-310`, `hub:src/server/services/reconfirm.service.ts:605-619` |

The gateway does not record `channels.send` sends, but it returns `messageId`
(`gw:src/gateway/server-methods/channels.ts:289-295`). Two failures follow, and both exist today on
one device:

1. **A hub compose or page send, or an auto-reply, then history:** the history row has a new
   `client_id`, and the partial unique index ignores the first row's null `message_id`
   (`meta:supabase/migrations/20260603074413_messages_rls.sql:17-19`). The result is two rows.
   `app_ledger` cannot delete either one (`:14`).
2. **A reminder, then history:** the history row violates
   `(org_id, channel, account_id, message_id)`. The bulk insert fails, and the per-row fallback
   rejects the row (`hub:src/server/services/messages.service.ts:254-271`). Ingest does not
   acknowledge it (`ingest/+server.ts:86-91`). The gateway retries it every 60 s or less, without a
   cap (`gw:src/infra/message-ledger.ts:349-362`).

**The account ID spelling.** The auto-reply record uses the route's account ID
(`process-message.ts:744`). The route normalises it (`gw:src/routing/resolve-route.ts:336,374`), and
normalising turns `+51…` into `51…` (`gw:src/routing/session-key.ts:114-130`). History, live
inbound and the listener use the raw `+51…` (`monitor.ts:290,659,774`). The ledger says so itself
(`gw:src/infra/message-ledger-hooks.ts:21-22`). Production holds no digits-only spelling; see
"Not verified".

**TO-BE:**

1. **A hit on the message index means "already stored".** In the per-row fallback of
   `insertMessagesDetailed`, a `23505` on `messages_org_channel_account_msg_uniq` (read by
   `messageSqlState`, `messages.service.ts:146-161`) updates the existing row by the "fill nulls"
   rule and acknowledges the incoming `client_id`. Nothing is inserted. `chat_id`, `sender_id`,
   `direction` and `gateway_id` stay as the first writer set them. This ends today's endless retry.
2. **Every hub mirror stores the returned message id**, when it is non-empty and not `unknown`.
   Client ids are not re-keyed. Spec 168 amendment: the page's `sent` finalize also sets
   `message_id`; `unknown` and `refused` keep `null`.
3. **The upsert fills nulls and never overwrites.** Today the conflict `set` overwrites `agent_id`,
   `session_key`, `success` and `error` with the newcomer's values (`messages.service.ts:109-113`).
   History carries none of them, so it erases routing. Each becomes
   `coalesce(messages.x, excluded.x)`, the direction `sender_name` already uses (`:114-116`). The
   cost: a stored `error` can no longer be cleared by a later copy. No producer relies on that.
4. **Existing rows without a message id stay as they are.** Production has 145 outbound WhatsApp
   rows with no `message_id`: June auto-replies, failed sends from July to October, and 9 CRM
   compose mirrors. Each can show twice after a later history sync that covers it. No
   repair: their WhatsApp ids cannot be recovered, and a content-and-time match is a guess.
5. **The auto-reply record carries the id of each message it sent**, one row per message (a long
   reply is several messages). The row's `client_id` is then the deterministic one.
6. **Every gateway ledger writer records the listener's account ID (`msg.accountId`), never the
   route's.** Only then does an auto-reply or a queued reply share its `client_id` and its message
   index key with the history copy. The first task of the S2 spec is a test pinning the stored
   `accountId` and `clientId` for an auto-reply and for a queued reply on a `+` account against
   the history copy of the same message, through the real `resolveAgentRoute` on a `+` account,
   not a stubbed route. A queued reply's originating account ID must be the listener's: today it
   is the routed one (`gw:src/auto-reply/reply/get-reply-run.ts:538`,
   `gw:src/auto-reply/reply/followup-runner.ts:98`), finds no listener
   (`gw:src/web/active-listener.ts:55`) and is recorded as a failure under the digits
   (`gw:src/infra/outbound/deliver.ts:1024-1035`).
7. **`unknown` counts as empty.** The gateway returns the literal `unknown` when Baileys gives no
   key (`gw:src/web/inbound/send-api.ts:14-18`). Mirrors, the auto-reply record and
   `deterministicClientId` treat it as no id. Production has no such row.

**History before the page finalize.** The claim row is invisible until finalize sets `chat_id`
(`meta:specs/168-whatsapp-chat-plugin/data-model.md:116-120`). A finalize that finds the message id
already stored leaves the claim row hidden, so no duplicate shows.

**Ship order: hub first.** It changes no row shape the gateway sends. A gateway shipped first is
safe against duplicates, but until TO-BE 3 ships a history copy nulls the auto-reply's routing.

**After S2:** a reminder, a hub-sent message or an auto-reply that history brings back merges into
one row, and nothing loops in the outbox. **Still broken:** these can show twice after a later
history sync: a page send finalized `unknown`, a reminder whose send returned no id, and the 145
old rows.

**Undo:** revert the gateway, then the hub. Rows written meanwhile are valid under the old code.

## Gates before S3 is specified

| Gate | Why | How it is checked |
|---|---|---|
| **G1: the same `key.id` on two devices** | The whole merge depends on it. | No code. Pair one throwaway number on two gateways, one with the hub unreachable: pairing fails open (`gw:extensions/whatsapp/src/pairing.ts:331-333`). Compare the `messageId` of the same messages in both local outboxes. |
| **G2: one database for the dev gateway and both builds** | One stored chat assumes it. | Kip, production read, counts only: `messages` rows stamped with the dev gateway's id since the …663 relink. |
| **G3: both gateways run `CHANNEL_CONFIG_SOURCE=db` with a hydrated mirror** | The link's guards come through the mirror. | Read-only check of each gateway's environment, plus the mirror size and org-tagged count (`gw:src/gateway/channel-mirror.ts:131-147`). |

## Directions: S3, S4, S5

Each of these needs its own spec and review before any build.

### S3: admit the second link

**Outcome, as rules:**

- One link per side, same organisation only, enforced by the claim key with a stored `channel`
  column. It is stored, not derived, because "one link per side, same organisation" is a security
  rule: today's cross-organisation dev copy gap came from a rule that lived only in code.
- Production is the main link. Pairing works in either order.
- The second side's claim row is granted only by a pairing claim, never by an account start.
- The key changes in four steps, so the claim route never answers 500:
  1. add a nullable `channel` and backfill it;
  2. deploy claim code that does not depend on the key;
  3. make `channel` not null and swap the key to `(number, channel)`;
  4. deploy the second-side grant.
- Dev copy admission closes in the slice that admits the link.
- A send from a dev link is refused unless it answers an inbound message or a person sent it.
- The loop guard stores a message sent from another device as outbound and never processes it.
- No slice stores less than today.
- The spec 168 page read rule ships with the link: a claimed number whose account ID is the phone
  reads across gateways.

**Depends on:** S1, S2, and gates G1 to G3. **Inputs for the S3 spec** (not solved here):

- Design r3 M1: a person's send from the DEV build needs its own allow reason at `channels.send`;
  decide the `send` RPC.
- Design r3 M2: classify each of these as allowed or refused: flow reply, relay reply to the client,
  relay notice to the owner, subagent completion, tool poll, and the other `deliver.ts` callers.
- Design r3 M3: apply S1's three conditions (personal, group policy, member mode) only to what is
  newly stored, so nothing stored today stops being stored; "do not process" stays unconditional.
- Design r3 m1, live echo: which row survives when the gateway's echo lands before the page
  finalize. The hub role cannot delete from `messages`.
- Design r3 m3: the personal rule on read counts unclaimed rows. Read whether …663's three owners
  are equal.
- Design r3 m4: publish the link flag on grant, not on the five-minute mirror tick.
- Scope r3 B and C: state the rule as "refused unless marked" and list the paths in the spec; the
  guard needs only yes or no, because the places that set the marker decide the target.
- Enforce "both gateways run the guard build" in code, or keep it a deploy precondition.
- **Ask the owner before the S3 spec (N1):** while linked, the number's own messages (typed on the
  phone or sent by the other link) are stored but never trigger the assistant; self-chat is off.
- **Ask the owner before the S3 spec (N2):** while linked, a dev gateway answers incoming messages,
  flows and the relay included, and a person on the DEV build can send; it never starts a
  conversation by itself (cron, heartbeat, alerts, agent tools outside a reply).

### S4: show the link

**Outcome:** each side's card says the number is also linked on the other gateway, and the `prd`
side says "Main". This replaces the dev copies box. For a linked second side, the sync readout
shows the gateway's delivery count. The persisted count stays near zero, because merged rows are
not new.

**Depends on:** S3. **Inputs for the S4 spec:** the double-reply warning and the composer's build
suffix stay cut.

### S5: delete the dev copy code

**Outcome:** the dev copy tables, routes, components, gateway monitor and RPCs are gone. The ingest
drop of `dev-copy-` rows stays until no deployed gateway runs dev copy code. Spec 199 is marked
superseded, and spec 168 FR-03 drops `isDevCopySlot`.

**Depends on:** S3 closing admission; an old gateway gets 400 and fails closed. **Inputs for the S5
spec:** the removal list from revision 3, in this pull request's history.

## Not covered

More than one link per side; links across organisations (refused); WhatsApp Cloud API numbers,
Telegram and Discord; group chats on the spec 168 page; moving a session on failover.

## Open questions for the owner (S1 and S2)

Already asked on the item, answers pending:

1. Store live inbound for Receive-only and allow-list numbers.
2. Include personal numbers and groups in that.
3. A dev link writing real history.
4. Merge and build.

## Not verified

- **The account ID spelling (S2 TO-BE 6).** Source and production disagree for June; the test
  decides.
  - Source: since 20 May (`155bd320c1b`) the auto-reply record uses the route's ID, and the route
    has stripped the `+` since January; DEV and `main` (`929722ec91e`) agree.
  - Production, the 145 by result: agent and success 80 (clinic 51, public 14, panik 11,
    faces_public 4; all June), no agent and success 30, agent `public` failed with an error 31
    (July to 22 Oct), no agent with an error 2, no result 2. So the June rows are real
    auto-replies stored under the `+`, and July to October are failed sends. No WhatsApp row has a
    digits-only account ID.
  - Since late October production has no live outbound row from a gateway and no agent-routed row,
    so today's auto-reply behaviour cannot be read there. Live inbound is still stored (the number
    ending 738 has rows to 10 Dec).
- G1, G2 and G3; …663's dev `account_id`.
- Live direct messages whose `@lid` value does not resolve are dropped before access control
  (`monitor.ts:448-451`); how often is not measured.
