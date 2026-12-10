---
id: 2026-12-10-whatsapp-chat-plugin-spec
title: "WhatsApp chat in the WhatsApp plugin"
stage: spec
status: draft
pass: 3
created: 2026-12-10
updated: 2026-12-10
repos: [minion_hub, minion, minion-meta]
tags: [ui, logic, security, data, test]
type: feature
proposal: 2026-12-08-whatsapp-persistent-hub-inbox
related: [2026-12-09-hub-module-slots-spec, 2026-12-09-cordis-gateway-pilot-spec]
verdict: pending
---

# WhatsApp chat in the WhatsApp plugin

## 0. Product

This spec builds **S1**, the WhatsApp page in the plugin (Channels → WhatsApp). It has:
- an account filter;
- the chats of the current build channel's gateway only;
- the thread, with live updates;
- reply, with “Sending from <account> · …last three digits” always visible;
- **New chat** with a chosen “from” account.

S1 is additive. The Home dock and the CRM chat keep today's behaviour; the dock header only gains an **Open WhatsApp** link. S2 (CRM and Home on the shared component), S3 (one WhatsApp connection per organisation, unlimited for premium) and S4 (gateway `channels.send` hardening) are recorded as decisions and open findings; each needs its own plan, tasks and review before it is built.

The [Spec Kit feature](168-whatsapp-chat-plugin/spec.md) holds the AS-IS anchors, the owner's decisions, the state tables, the [data model](168-whatsapp-chat-plugin/data-model.md), the [route contracts](168-whatsapp-chat-plugin/contracts/routes.md) and the S1 tasks.

**AS-IS.** There are two reply-only chats (the CRM card and the Home dock). Neither can start a new chat or show which account sends. A reply with no known account leaves from `default` or fails, and every failure is a 502 that carries gateway text.

**TO-BE.** The page reads and sends only on the current build channel's gateway. A page send first claims its ledger row and then returns a typed outcome. It never switches to another number; a refused send never appears as sent.

**DELTA.** One Hub PR for S1, with no schema change: new reads and an opt-in send branch, plus a 250 ms list budget on existing indexes as a merge gate. This is proposal slice 7 without per-staff unread and the assistant pause.

## Out of scope

This PR contains no code, no production data, no gateway or WhatsApp action and no deployment. It does not build S2, S3 or S4.

## Verification

S1 is proven without a real WhatsApp account: synthetic organisations, a mocked gateway RPC and the disposable Postgres lane, including the budget test. The Hub PR runs the type, design, token, i18n, a11y and route-contract gates. After deployment the owner runs the walk-through on PINONITE, on DEV and on PRD.
