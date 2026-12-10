---
id: 2026-12-10-whatsapp-chat-plugin-spec
title: "WhatsApp chat as the WhatsApp plugin"
stage: spec
status: draft
pass: 1
created: 2026-12-10
updated: 2026-12-10
repos: [minion_hub, minion, minion-meta]
tags: [ui, logic, security, data, test]
type: feature
proposal: 2026-12-08-whatsapp-persistent-hub-inbox
related: [2026-12-09-hub-module-slots-spec, 2026-12-09-cordis-gateway-pilot-spec]
verdict: pending
---

# WhatsApp chat as the WhatsApp plugin

## 0. Product

A WhatsApp page in the Hub shows chats per account, replies live, and starts a chat with a new number. One conversation component also serves the CRM Messages card and the Home dock, and every composer shows which account sends. A per-organisation module switch turns the page on; it is off by default. Base organisations can link one WhatsApp number; Premium organisations are unlimited. The [Spec Kit feature](168-whatsapp-chat-plugin/spec.md) holds the AS-IS anchors, owner decisions, state machines, slots in spec 163 terms, and slices.

**AS-IS.** Two separate reply-only chats, no new chat, no visible sending account, sends without an account leave from the gateway `default` slot, and no connection limit.

**TO-BE.** One module-owned chat, PRD reads and sends only with PRD and dev only with dev, never `default`, and a typed gateway send with an organisation check.

**DELTA.** Seven slices (S1 page, S2 shared component, S3 slots after hub #838, S4 new chat, S5 no `default`, S6 gateway send, S7 plan limit), then proposal slices 7–10.

## Out of scope

No code, production data, gateway or WhatsApp action, deployment, or first-release organisation list in this PR.

## Verification

The [slice table](168-whatsapp-chat-plugin/spec.md#slices) gives each slice's proof without a real WhatsApp account. Hub PRs run the type, design, token, i18n and route-contract gates. After deployment the owner runs the walk-through on PINONITE.
