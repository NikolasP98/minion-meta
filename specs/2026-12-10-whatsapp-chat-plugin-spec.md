---
id: 2026-12-10-whatsapp-chat-plugin-spec
title: "WhatsApp chat in the WhatsApp plugin"
stage: spec
status: draft
pass: 2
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

The WhatsApp plugin gets its own Hub page, Channels → WhatsApp. It has these parts:
- an account filter;
- the chats of the current build channel's gateway only;
- the thread, with live updates;
- reply, with “Sending from <account> · …last three digits” always visible;
- **New chat** with a chosen “from” account.

Afterwards the CRM Messages card and the Home dock use the same channel-neutral conversation component, with the account line on WhatsApp replies. A person's WhatsApp send never leaves from the gateway `default` slot. Base organisations can link one WhatsApp number; Premium organisations are unlimited. The gateway's `channels.send` later gains an idempotency key and an organisation check. The [Spec Kit feature](168-whatsapp-chat-plugin/spec.md) holds the AS-IS anchors, owner decisions, state tables, [data model](168-whatsapp-chat-plugin/data-model.md), [route contracts](168-whatsapp-chat-plugin/contracts/routes.md) and slices.

**AS-IS.** Today there are two separate reply-only chats (the CRM card and the Home dock). Neither starts a new chat or shows the sending account. A reply with no known account leaves from `default` or fails, every failure is a 502 carrying gateway text, and there is no connection limit.

**TO-BE.** The chat lives on the plugin's Hub page, with PRD reading and sending only with PRD and dev only with dev (scoped by gateway). Sends are guarded by a ledger claim before dispatch and return typed outcomes. The Hub enforces a connection limit per plan before the QR is shown.

**DELTA.** Four slices:
- S1: the page, scoped reads, one send service and New chat (Hub);
- S2: CRM and Home on the shared component (Hub);
- S3: the connection limit (Hub);
- S4: `channels.send` idempotency and organisation check (gateway, then Hub).

This is proposal slice 7 without per-staff unread and the assistant pause.

## Out of scope

This PR contains no code, no production data, no gateway or WhatsApp action and no deployment. It does not decide which organisations get the page at merge; Kip asks the owner then.

## Verification

Each slice is proven without a real WhatsApp account: synthetic organisations, a mocked gateway RPC and the disposable Postgres lane. Hub PRs run the type, design, token, i18n, a11y and route-contract gates. After deployment the owner runs the walk-through on PINONITE, on DEV and on PRD.
