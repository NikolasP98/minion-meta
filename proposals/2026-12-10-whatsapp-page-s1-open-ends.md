---
id: 2026-12-10-whatsapp-page-s1-open-ends
title: "WhatsApp page S1: open ends — unscoped readers see page sends, account changes show 30 s late, owner questions"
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

## 3. Owner questions raised during S1 (behaviour kept as the spec wrote it)

- **Plugin switch on replies.** `sendFromPage` checks the per-org WhatsApp plugin switch
  only for a New-chat send (`to`), as spec contract 2 says. The page and its reads already
  return 404 when the switch is off. Should a reply (`chatId`) through the API also be
  refused when the switch is off?
- **Non-sendable accounts.** `sendFromPage` lets the gateway refuse a send from an account
  the catalog marks disabled or not linked, instead of refusing it in the hub (the spec lets
  a Receive-only account send). Should the hub refuse `sendable: false` accounts up front
  with 403?

## Out of scope

S2–S4 of spec 168 (door follow-up `held`, CRM timeline account, connection limit,
gateway idempotency).

## Definition of done

Items 1 and 2 have their tests green in hub CI; item 3 has an owner answer recorded here
and, if it changes behaviour, a hub PR with a test.
