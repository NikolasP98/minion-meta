---
id: 2026-12-10-whatsapp-page-s1-open-ends
title: "WhatsApp page S1: open ends — unscoped readers see page sends, account changes show 30 s late, no pending sweeper, S2 account input"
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

## Out of scope

S2–S4 of spec 168 (door follow-up `held`, CRM timeline account, connection limit,
gateway idempotency).

## Definition of done

Items 1 and 2 have their tests green in hub CI; item 3 is answered (the reply refusal is
built in hub #850 with a test); item 4 has a sweeper with a test or a recorded decision not
to build one; item 5 is carried into the S2 spec.
