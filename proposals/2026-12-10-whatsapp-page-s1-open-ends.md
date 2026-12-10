---
id: 2026-12-10-whatsapp-page-s1-open-ends
title: "WhatsApp page S1: open ends — unscoped readers see page sends, account changes show 30 s late, no pending sweeper, S2 account input, list budget index, bare trunk zero"
status: draft
created: 2026-12-10
updated: 2026-12-10
repos: [minion_hub]
source: specs/168-whatsapp-chat-plugin
effort: S
---

# WhatsApp page S1: open ends

Spec 168 slice S1 shipped as hub #850 (server side) and #851 (the page). These are the
ends it leaves open. Each has a `TODO(handoff)` at the site.

## 1. Readers that ignore `chat_id` see page sends

**AS-IS.** A page send writes its `messages` row before dispatch with `chat_id` null
(`src/server/services/whatsapp-send-ledger.ts`, `claimPageSend`). Chat-keyed readers (dock,
CRM timeline, the page, the reminder and reconfirm outbound windows) do not see it until
finalize sets `chat_id`. Readers that do not filter on `chat_id` see the pending row, and
see a finalized `sent` or `unknown` row as a plain sent message. The spec marks this
"Not covered" (spec 168 FR-06, "Unscoped readers").

**TO-BE.** Every reader that lists outbound WhatsApp messages either filters on
`chat_id is not null` or reads `metadata->>'sendState'` and treats `pending`/`refused`
as not sent, and `unknown` as not confirmed.

**DELTA.** Inventory the readers of `messages` that do not key on `chat_id` (grep
`from messages` / `messages.` in `src/server`); add the filter or the state read to each;
one test per reader with a pending claim row in the fixture.

## 2. Account link and unlink show on the page up to 30 s late

**AS-IS.** `usableWhatsAppAccounts` (`src/server/services/crm-channels.service.ts`) caches
the account set for 30 s by TTL only, so that message ingest does not drop it on every
live refresh. Linking or unlinking a number shows on the page (and on the
"Account not linked" banner) up to 30 s later.

**TO-BE.** A link, unlink or replies change busts the entry at once; ingest still does not.

**DELTA.** Give the entry its own tag (for example `tenantDomain(org, 'wa-accounts')`) and
call `invalidateTags` from the channel link, unlink and replies-mode writers. Test: a
replies change followed by a read returns the new set without waiting.

## 3. Owner decisions on the S1 questions (answered 2026-12-10)

- **Plugin switch on replies: answered, built.** When the WhatsApp plugin is off for the
  organisation, the page's send is refused for replies too (404 `plugin_disabled`), not
  only for New chat. "Off means off." The dock and CRM send paths are unchanged (additive
  rule). Hub #850, `crm-send.service.ts` `sendFromPage`, with a test.
- **Non-sendable accounts: answered, no code change.** The gateway stays the one that
  refuses a send from an account the catalog marks `sendable: false`. The hub's account
  set can be 30 s stale (item 2), so a hub check would wrongly refuse an account that was
  just linked. The page's note for that refusal (`no_listener`) says the account is not
  linked or is switched off (hub #851).

## 4. No sweeper for a page send left `pending` (follow-up, not built)

After the gateway accepts a send, `sendFromPage` finalizes the `chat_messages` row. If
the finalize fails, it now retries once in-process. If both attempts fail, the row stays
`pending` although the message was delivered, and nothing finalizes it later. The answer
is 200 with `recorded: false`, so the page shows it sent.

- **Follow-up:** a sweeper that finalizes rows still `pending` more than one minute after
  their send, or marks them `unconfirmed`.
- **Site:** `TODO(handoff)` in `src/server/services/crm-send.service.ts` (`sendFromPage`,
  finalize loop).

## 5. Input for slice S2: replies can leave from the page's account (review m5)

After a page send from account B, a dock or CRM reply on the same chat can leave from B.
Those paths take the sending account from the chat's latest row, and the page send made
B the latest. The owner's words for S2: "It should be very clear what account the message
is being sent from." S2 (CRM timeline account) should show the sending account on the dock
and CRM reply paths, and should not pick it silently from the latest row.

## 6. List budget red on the interleaved fixture: index awaiting a decision (review M2)

The review asked for the budget test to hold other organisations' rows interleaved with
this one's. The fixture now has 725,506 heap rows (120,000 of this organisation's, every
sixth row, same ~1.8 KB width). On the CI native lane (hub #850 run 48529940362):

- median **452.0 ms** (runs 452.0, 479.5, 468.6, 449.7, 447.5), 2 parallel workers launched;
- without parallel workers: median **918.6 ms**;
- budget: 250 ms. No index was added (the review said to stop here).

**Plan.** A Parallel Bitmap Heap Scan driven by `messages_org_agent_idx` (`org_id` only):
125,506 index rows, then 120,182 heap pages read (24,735 lossy blocks), filtering
`channel`, `account_id`, `gateway_id`, `chat_id`, `is_group` on the heap, then sorting and
aggregating 120,000 rows by `chat_id`. The two per-chat lookups (`messages_org_chat_idx`)
cost under 10 ms in total.

**Index I would add** (needs a decision: it is a production migration on `messages`,
built `concurrently`):

```sql
create index concurrently messages_org_wa_account_chat_idx
  on messages (org_id, channel, account_id, chat_id)
  include (gateway_id, occurred_at)
  where chat_id is not null and is_group is not true;
```

It lets the aggregate read only this account's index entries, already grouped by `chat_id`,
without touching the heap. That is about 120,000 narrow index tuples instead of 120,000 wide
heap pages.

- **Site:** `TODO(handoff)` at the budget assertion in
  `src/server/services/messages-wa-scope.sql.integration.test.ts`.

## 7. A trunk zero typed without parentheses is kept (review r2)

`parseWhatsAppRecipient` refuses `+44 (0)7700 900123` but accepts `+44 07700 900123` and
writes to `+4407700900123`, which is not the person's number. Refusing it needs a
per-country trunk-prefix table, which is out of scope for S1. What S1 does instead: New
chat's empty thread says "New chat with +4407700900123" before the first message can be
sent, so the person sees the number that will be written to (hub #851, page test).

- **Follow-up:** a per-country rule (or a libphonenumber-style check) that refuses or
  strips a national trunk prefix after the country code.
- **Site:** `TODO(handoff)` above `parseWhatsAppRecipient` in `src/lib/whatsapp/recipient.ts`.

## Out of scope

S2–S4 of spec 168 (door follow-up `held`, CRM timeline account, connection limit,
gateway idempotency).

## Definition of done

Items 1 and 2 have their tests green in hub CI; item 3 is answered (the reply refusal is
built in hub #850 with a test); item 4 has a sweeper with a test or a recorded decision not
to build one; item 5 is carried into the S2 spec; item 6 has a decided index (or another
plan) and the budget test green on the interleaved fixture; item 7 has a trunk-prefix
rule with tests, or a recorded decision to keep the visible number only.
