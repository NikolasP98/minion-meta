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

Code read at **hub master `7e0d1e11c928`**, **gateway DEV `8a78c54f0e0d`**, and **minion-meta dev
`5c72af4e13`** (schema in `packages/db`, migrations in `supabase/`). `hub:`, `gw:` and `meta:`
prefix the paths. Production facts come from the task brief (counts only). This proposal did not
open the production database.

## What the owner asked (10 Dec 2026, verbatim)

- "by org-only, I mean that both dev and prd can point to the same stored chat, meaning that if
  initially loaded on prd, then dev can add it, and viceversa. More like a LINK/bridge than a COPY."
- Cross-organisation: "No, same organisation only".
- Who replies: "Both, but each has different behaviors (recieve-only, allow-list, public/open)".
- Dev first, then production: "Yes, production is always the main one".
- 9 Dec: "it should be able to co-exist with it being registered to FACES if its a local dev server."

## 1. The model

A WhatsApp number can be linked on both gateways of one organisation: at most one link on its
`prd` gateway and at most one on its `dev` gateway, added in either order. Each link is an ordinary
WhatsApp companion device running the ordinary inbound and outbound handlers. Both links use the
same account id (the phone number), so both write the same `clientId` for the same message and the
hub stores the message once. Each link has its own `channels` row, so each keeps its own reply
behaviour. The `prd` link is the main link whenever it exists. "Main" is derived from the gateway
channel, not stored, and it decides which link sends system messages such as reminders.

**Worked example (…663).** Today …663 holds one claim, on PINONITE's dev gateway `protopi-dev`
(brief). When the owner pairs …663 on PINONITE's `prd` gateway today, the hub answers
`claimed: false` with the dev holder (`hub:src/routes/api/gateway/whatsapp/claim/+server.ts:214-244`).
The gateway then refuses the pairing with "This number is already linked on …. Remove it there first."
(`gw:extensions/whatsapp/src/pairing.ts:319-330`). After slice S1:

1. The `prd` gateway pairs …663 and re-keys the session to the phone number (`pairing.ts:303-339`).
2. The hub grants a second claim row (…663, `prd`) because the existing row is on a gateway of the
   same organisation and on the other channel. The gateway starts the account
   (`gw:extensions/whatsapp/src/number-claim-gate.ts:59-61`).
3. The new `prd` link syncs history. Each history message gets
   `clientId = whatsapp:<phone>:<messageId>` (`gw:src/infra/message-ledger-types.ts:91-98,118-120`),
   the same id that the dev link wrote. Ingest upserts on `(org_id, client_id)`, so the rows merge
   (`hub:src/server/services/messages.service.ts:105-118`).
4. Channel sync creates the `prd` `channels` row as Receive-only, because the new account has no
   agent binding (`hub:src/server/services/channel-sync.service.ts:139-142`). The dev row keeps
   its own behaviour.
5. `prd` is now the main link. Reminders already send only through `prd`
   (`hub:src/server/services/reminder-egress.ts:71-78`), so …663 becomes a usable reminder sender.

## 2. What replaces "one gateway holds the number"

**AS-IS.** `whatsapp_number_claims.number` is the primary key: one row, one gateway
(`hub:supabase/migrations/20261204120000_whatsapp_number_claims.sql:9-14`). A second ordinary claim
gets `claimed: false` (`claim/+server.ts:214-244`). The dev copy is a second table that only a `dev`
gateway may enter, and only after a `prd` claim exists
(`hub:src/server/services/whatsapp-dev-copy.service.ts:40-57`).

**Existing things checked before adding anything:**

| Candidate | Verdict |
|---|---|
| `whatsapp_number_claims` | **Reuse.** Add one column, change the key. The release and the pairing rename already match on `(number, gateway_id, account_id)` (`claim/+server.ts:179-186,214-221`). |
| `whatsapp_dev_copy_claims` | Reject. It is `dev`-only, and its `account_id` check forces a `dev-copy-<uuid>` slot (`20261209080000_whatsapp_dev_copies.sql:3-9`). A `prd` link added second cannot live in it. Removed in S4. |
| A new links table | Reject. It would be a second claim store beside `whatsapp_number_claims`. |
| A stored "main" flag | Reject. "Production is always the main one" follows from the gateway channel, so a flag could only disagree with it. |

**TO-BE (S1, hub only).**

- Migration: add `channel text not null check (channel in ('dev','prd'))` to
  `whatsapp_number_claims`. Backfill it from `gateway.channel`, read as `prd` when null, the same
  rule as `hub:src/server/services/gateway.pg.service.ts:79`. Replace the primary key `(number)`
  with `(number, channel)`. There is one row per side and never two on one side.
- Claim rule. Under `pg_advisory_xact_lock` on the number, grant `(number, this gateway's channel)`
  only when all of the following hold:
  1. no row exists for this number on this channel;
  2. every other row for this number is on a gateway with the caller's `org_id` (same organisation
     only; the cross-org answer and alerts stay as they are, `claim/+server.ts:188-209,234-240`);
  3. the caller's `accountId` equals the other row's `account_id`, which keeps one stored chat
     (see section 3).

  The lock is needed because two empty sides cannot be locked by row.
- Who may add the second link: any gateway of the same organisation on the free channel, in
  either order. Pairing it needs `channels:manage`, as pairing does today.
- **Main** = the `prd` row when one exists, else the only row. Computed on read. Main decides:
  - which link sends reminders and reconfirm messages. This is already `prd` only
    (`reminder-egress.ts:71-78`); nothing changes;
  - the "Main" badge on the channel card (S2).

  Main does not decide replies (each link's own row does) or which link a person sends from (the
  build does, section 5).
- The gateway needs no change for S1. It already starts on `claimed` and stops on `held`
  (`number-claim-gate.ts:46-61`).

## 3. One stored chat

**Proof from code (today, if two devices ran the same number with equal account ids):**

| Path | Row identity | Result |
|---|---|---|
| Live inbound on both devices | `clientId = whatsapp:<accountId>:<messageId>` (`message-ledger-types.ts:91-98,118-120`; recorded at `gw:src/web/inbound/monitor.ts:287-299`) | Same `clientId` → `on conflict (org_id, client_id) do update` (`messages.service.ts:105-118,245`) → **one row**. |
| Unique `(org_id, channel, account_id, message_id) where message_id is not null` (`meta:supabase/migrations/20260603074413_messages_rls.sql:17-19`) | Same values as the row being updated | Does not fire, because the conflicting row is the same row. |
| Outbound sent by gateway A | `deliver.ts` records `messageId: sent.messageId` (`gw:src/infra/outbound/deliver.ts:1024-1035`) | Row keyed `whatsapp:<accountId>:<id>`. |
| Its echo on device B, live | A `fromMe` DM is refused before recording (`gw:src/web/inbound/access-control.ts:161-169`; refusal skips the record, `monitor.ts:469-484`) | No row. |
| Its echo on device B, history backfill | `historyMessageToLedgerRow` → `outbound`, same `messageId` (`gw:src/web/inbound/history-messages.ts:51-64`) | Same `clientId` → merges into A's row. |
| History import from both devices | Same function on both, keyed by account id | Merges row by row. Contact shells use `wa-import:<accountId>:<e164>` (`gw:src/web/inbound/history-import.ts:138`) and merge the same way. |
| `messages.gateway_id` | Stamped at ingest from the token (`hub:src/server/auth/resolve-identity.ts:152`); not in the conflict `set` | The first device to deliver keeps the stamp. Reads must not depend on it (section 5). |

**Must change (S1):**

1. **History from the second device erases routing.** The conflict `set` overwrites `agent_id`,
   `session_key`, `success` and `error` with the newcomer's values (`messages.service.ts:109-113`).
   History rows carry none of them (`history-messages.ts:51-64`). The second link's first history
   sync would therefore null the routing on every row the first link already recorded. Change each
   to `coalesce(excluded.x, messages.x)`, as `sender_name` already does (`:114-116`). Routing
   patches use their own `UPDATE` (`applyRoutingPatches`) and are not affected.
2. **The same account id on both sides.** Equal ids hold today only because both gateways re-key
   to the phone (`pairing.ts:307-339`). Claim condition 3 (section 2) enforces it. Without it, the
   two devices write two `clientId`s and produce two rows per message.

**Must change (S2): hub-mirrored sends.** The compose path mirrors its send as
`omni-send:<chat>:<ms>` with `message_id = null` (`hub:src/server/services/crm-send.service.ts:143-174`).
The next history import of that message, from either device, adds a second row keyed by
`whatsapp:<acct>:<id>`. One device already shows this today; a second link's history sync makes it
certain for every hub-sent message in the sync window. Fix: when `channels.send` returns a message
id, mirror under `whatsapp:<accountId>:<messageId>`. `reminder-egress.ts:105` already reads it.

**Pre-existing risk, unchanged.** A row that violates the `message_id` index under a different
`clientId` fails the bulk insert. The per-row fallback rejects it (`messages.service.ts:254-271`),
and the gateway retries it every 60 s or less, forever (`gw:src/infra/message-ledger.ts:253-261`,
`gw:src/infra/message-ledger-flusher.ts:122-127`).

## 4. Reply behaviour per link

**Where it lives today.** One `channels` row per `(tenant_id, gateway_id, type, account_id)`
(`meta:packages/db/src/pg/schema/channels.ts:91`). The gateway reads it through the DB mirror
(`gw:src/channels/whatsapp/accounts.ts:34,166`).

| Behaviour | Stored as | Enforced at |
|---|---|---|
| Receive-only | `replies = 'none'` (column default, `channels.ts:62`) | `access-control.ts:85-93` refuses before every other rule |
| Allow-list | `replies = 'bound'`, `allow_from` = the senders (`channels.ts:65-66`) | `access-control.ts:193-235` |
| Open | `replies = 'bound'`, `allow_from` contains `'*'` | `deriveDmOpen`, `access-control.ts:104-107`; written by `channel-sync.service.ts:144` |

**Finding: a refused message is not stored live.** Access control runs before the debouncer, and a
refusal `continue`s (`monitor.ts:469-484`). The ledger row is written only in the debouncer's flush
(`monitor.ts:252-299`). A Receive-only link, and an allow-list link for a sender not on the list,
therefore record no live inbound row. Those messages reach the hub only through history backfill.
This was read from source and is not proven by a test; the only ledger test uses an open account
(`gw:src/web/inbound/monitor.ledger-entitlement.test.ts:31-56`). Spec 168 states the opposite
("blocks the inbound auto-reply path only", PR #1269 `spec.md:92`). With a link this matters: if
both links are Receive-only, as in the …663 example after S1, the stored chat gets no live inbound
rows. S3 fixes it.

**Default for a newly added second link: Receive-only.** No code is needed. Channel sync writes
`replies = 'none'` for an account with no agent binding (`channel-sync.service.ts:139-142`).

**Both links would answer the same sender: allow it, and warn on both cards (S2).** The warning
shows when both rows have `replies = 'bound'` and their `allow_from` lists overlap, or either list
holds `'*'`. Text: "Also answers on the <Dev|Production> gateway. A sender allowed on both gets two
replies." The hub refuses nothing, because the owner chose "Both".

**System sends.** Reminders and reconfirm go through the main (`prd`) link only
(`reminder-egress.ts:71-109`); the sender must be linked there (`:100-103`). The other
`channels.send` callers (`hub:src/routes/api/finances/sync/daily/+server.ts:48`,
`hub:src/routes/api/gateway/actions/notify-user/+server.ts:67`,
`hub:src/routes/api/users/[id]/identities/verify-request/+server.ts:38`,
`hub:src/server/services/notif.service.ts:293`) keep their own resolution; this proposal does not
change them.

## 5. What the hub shows

- **Same chat list and thread on DEV and PRD.** The dock and CRM reads have no gateway predicate,
  so they already show the same rows on both builds. Only spec 168's page scopes by `gateway_id`.
- **The one rule for spec 168 (FR-02):** *for an account whose number has claim rows on both of the
  organisation's gateways, the list and thread match on `(org_id, account_id)` and drop the
  `gateway_id in (…)` predicate.* All other accounts keep the gateway scope, and SC-02a still holds
  for them. The account set (FR-03) already joins `channels` on the target gateway, so a linked
  account appears on both builds without further change.
- **Which device a reply leaves from:** the current build's gateway. DEV sends from the dev link
  and PRD from the `prd` link (`hub:src/lib/server/gateway-rpc.ts:337-343`). Spec 168's composer
  line "Sending from <label> · …<last three>" gains "(Dev)" or "(Production)" when the number is
  linked on both.
- **Channel card (S2):** each side's card shows "Also linked on <other> gateway" and "Main" on the
  `prd` side. It replaces the "WhatsApp dev copies" box (`hub:src/lib/components/channels/WhatsAppDevCopies.svelte`).

## 6. The dev copy: remove

The link covers everything a dev copy did, and does more: either order, chats readable, the same
reply rules. The dev copy reads no chats and needs `prd` first. Production holds zero dev copy rows
(brief). Removed in S4:

- Hub: the dev actions in `claim/+server.ts:104-177`, `whatsapp-dev-copy.service.ts`,
  `src/routes/api/servers/[id]/channels/whatsapp-dev-copies/+server.ts`, `WhatsAppDevCopies.svelte`
  and its mount in `ChannelsTab.svelte:18,376-379`, and the tables `whatsapp_dev_copy_claims` and
  `whatsapp_dev_copy_sends` (drop; zero rows).
- Gateway: `extensions/whatsapp/src/dev-copy-rpcs.ts`, `src/web/dev-copy-identity.ts`, the
  dev-copy branches in `extensions/whatsapp/src/channel.ts:92,483,524-545,636-661`,
  `src/gateway/server-core/server-channels.ts:304,604` and `src/gateway/channel-health-monitor.ts:96`.
- Kept until no deployed gateway runs dev-copy code: the ingest drop of `dev-copy-` slot rows
  (`hub:src/routes/api/messages/ingest/+server.ts:26-33`). It guards against late outbox retries
  only, and is removed with the last such gateway.
- Spec 199 is marked superseded by this proposal. Its same-organisation amendment (meta PR #1273)
  and the hub fix in progress keep the same rule as the link; the pick is to merge both, because dev
  copies stay live until S4.

## 7. Failure and removal

| Event | Result |
|---|---|
| One side logged out from the phone | That link's socket ends. Its claim row stays, because only the hub's "Remove account" releases it (migration comment, `20261204120000…sql:16-17`). The other link keeps running. If the `prd` side is down, reminders fail with "disabled or not linked" (`reminder-egress.ts:100-103`) instead of falling back to dev. |
| One side removed from the hub | `release` deletes that gateway's row only (`claim/+server.ts:179-186`). The other row stays. If `prd` was removed, dev becomes main by derivation, and reminders stop because they need a `prd` link (already the case for a dev-only number). |
| A gateway row deleted | `on delete cascade` drops its claim (`20261204120000…sql:11`). The other side stays. |
| The organisation's gateway moved (lease failover to another candidate on the same channel) | The new holder's claim on that channel is refused while the old row exists, the same answer as today. Failover moves service, not sessions (`hub:src/server/services/gateway-lease.service.ts`, `revalidateChannelLease` comment). |
| `gateway.channel` changed | The hub has no path that changes it: `updateGatewayForOrgByServerId` writes only name, URL, token and last-connected time (`gateway.pg.service.ts:187-217`). The claim rule compares the stored `channel` with `gateway.channel` and refuses a mismatch. |
| Number re-registered on a different phone | WhatsApp is expected to unlink every companion device (not verified here). Both links log out and keep their claims. Re-pairing each side re-keys to the same phone, so new rows keep the same `clientId` form. |
| Both links Receive-only, before S3 | No live inbound rows (section 4). The page shows history only. |

## 8. Slices, smallest first

| Slice | Repos | After it, a person can… | Undo |
|---|---|---|---|
| **S1 Link admitted** | hub | Pair a number on the other gateway of the same organisation, in either order. The new link starts with Receive-only, writes to the same ledger, and becomes main when it is `prd`. **Additive:** a number on one gateway gets the same claim answers as today. The upsert change only stops a later copy from nulling non-null routing fields. | Remove one side in the hub, then run the down migration. It restores the primary key `(number)` and refuses to run while any number still has two rows. Revert the upsert change. |
| **S2 Visible link** | hub, meta (spec 168) | See "Also linked on …" and "Main" on both cards. See the double-reply warning. Read the same list and thread on DEV and PRD on the spec 168 page. Hub-sent messages stop duplicating on history import. | Revert. No data written except mirror rows, which keep their `clientId`. |
| **S3 Store every inbound** | gateway | Receive a stored row for every inbound message, including Receive-only links and senders outside the allow list. Record before access control, extending spec 043's rule that the ledger is not gated by the AI entitlement (`gw:src/web/inbound/monitor.ledger-entitlement.test.ts:12-14`). A `fromMe` message is stored as `outbound`. **Changes every Receive-only account in every organisation; owner gate.** | Revert the gateway; rows already stored stay. |
| **S4 Dev copy removed** | hub, gateway, meta | Nothing new; one mechanism remains. Spec 199 is marked superseded. | Revert the code. The dropped tables are recreated empty by re-running `20261209080000_whatsapp_dev_copies.sql`. |

## 9. Not covered, and open questions

**Not covered:** more than one link per side; links across organisations (refused); WhatsApp
Cloud API numbers; Telegram and Discord; group chats on the spec 168 page; moving a WhatsApp
session to a failover gateway; the `channels.send` callers listed in section 4 other than
reminders.

| # | Question | Pick |
|---|---|---|
| Q1 | Ship S3? It makes every Receive-only account in every organisation store live inbound rows. | Yes, as its own slice with owner approval. Without it, the …663 example shows no live chat. |
| Q2 | Does the second link inherit "personal" (`owner_profile_id`) from the first link's row? …663 is personal on dev (spec 168 `spec.md:94`). | Yes: channel sync copies `owner_profile_id` from the other side's row in the same organisation. |
| Q3 | The second link's account id differs from the first (for example, an older gateway that did not re-key). | Refuse the link, and have the card say why. Two ids mean two rows per message. |
| Q4 | A dev gateway now writes into the organisation's real ledger, which the dev copy prevented (`ingest/+server.ts:26-33`). | Accept it; that is what a link means. Receive-only limits replies, not rows. |
| Q5 | The `prd` link is logged out: should reminders fall back to dev? | No. Fail visibly, as today. |
| Q6 | FACES has only a `prd` gateway. How does "co-exist with FACES on a local dev server" work? | Register the local server as FACES's `dev` gateway. A gateway row in another organisation is refused ("same organisation only"). |
| Q7 | Merge the in-progress dev-copy same-organisation fix and meta PR #1273, given S4 removes dev copies? | Yes. Dev copies stay live until S4. |

**Not verified here:**

- That WhatsApp gives every companion device the same message `key.id`, for inbound messages and
  for echoes of its own sends. The whole merge depends on it; S1's acceptance test must prove it
  with two real devices.
- That PINONITE's dev gateway ingests into the production hub, and the exact `account_id` of the
  …663 row on `protopi-dev`.
- That pairing adds no agent binding, which would make a new link `bound` instead of Receive-only.
- The section 4 finding that Receive-only stores nothing live. It was read from source, not run.
