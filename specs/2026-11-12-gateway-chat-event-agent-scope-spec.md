---
id: 2026-11-12-gateway-chat-event-agent-scope-spec
title: Each person's chats are their own
stage: spec
status: review
verdict: pending
pass: 4
created: 2026-11-12
updated: 2026-12-06
repos: [minion, minion_hub]
type: fix
tags: [security, permissions, test]
---

# Each person's chats are their own

Board stub. The Spec Kit artifacts are the source of truth:
[`specs/117-gateway-chat-event-agent-scope/`](117-gateway-chat-event-agent-scope/spec.md).
No proposal preceded this spec: the finding came out of the audit the owner requested on
2026-11-11 and the owner asked for specs on 2026-11-12. Tagged `security`: owner approves
before merge and merges.

## 0. Product

A member sees only their own chats. Any organization admin, including the owner, may read
member chats in that organization through the hub and gateway. The exception does not permit
mutating someone else's chats or reading another organization's chats. Do not add chat-read logging.

## 0.1 Review outcome

On 2026-12-06 the owner decided “actually, any admin can read. No logging for reads required.”
This supersedes the earlier answer. The four pass-3 code drafts do not yet implement the
admin exception. Pass 4 requires an organization-scoped authorization path, not a gateway
admin bypass. Keep the security approval and merge gates with the owner.

## AS-IS

The hub emits the gateway `user` role for organization admins and reserves `admin` for
platform admins. The gateway does not scope transcript listing to the caller's organization.
See the December audit and historical baseline in [spec.md](117-gateway-chat-event-agent-scope/spec.md).

## TO-BE

Enforce the owner and organization rules on stored rows, gateway requests and live chat
events. Retain current machine and platform privileges without extending them to org admins.

## DELTA

The [plan](117-gateway-chat-event-agent-scope/plan.md) specifies the trusted org claim,
separate read and mutation decisions, list filtering before transcript reads, and the
same event rule for general and targeted broadcasts.

## 2. Slices

S1 hub token names the assistant · S2 hub stored rows per person · S3 gateway request gate ·
S4 gateway delivery filter. One draft PR each; see [`tasks.md`](117-gateway-chat-event-agent-scope/tasks.md).

**Topics:** `security`, `permissions`, `test`

## 3. Out of scope

Launching spec 045; per-person chats on shared agents; filling `user_agents`; node and device
delivery; shared agent memory; the other gateway audit findings.

## 4. Verification

Run the named tests and repo gates per slice. End-to-end verification with member, same-org
admin and foreign-org admin personas is open on a local/dev gateway. All slices must be
deployed and verified before spec 045 step T051.
