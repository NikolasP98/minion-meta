---
id: 2026-11-15-chat-privacy-followups
title: Chat privacy follow-ups after spec 117
status: draft
created: 2026-11-15
updated: 2026-12-06
repos: [minion, minion_hub]
tags: [security, permissions]
effort: M
---

# Chat privacy follow-ups after spec 117

Open ends left by spec 117 (`specs/117-gateway-chat-event-agent-scope/`), which makes each
person's assistant conversations their own. PRs: hub #678, #679; gateway `minion-ai` #380, #381.
Gateway privacy depends on browsers no longer using the shared gateway token (spec 045,
owner steps T050–T055). Hub stored-chat checks take effect separately at hub deploy.

## AS-IS

Baseline findings from the original drafts. Pass-5 changes are noted where implemented.

**Must be decided before spec 045 step T051 (they break a member's feature once members are "persons"):**

1. **WhatsApp pairing events are withheld from persons.** `channels.whatsapp.qr`, `paired` and
   `pairFailed` are broadcast to every client (`minion` `src/gateway/channel-link-runtime.ts:58`,
   `extensions/whatsapp/src/pairing.ts:274-315`), so spec 117 keeps them off the safe list. A
   member could not pair their own WhatsApp from the hub. Today the QR code reaches every socket.
2. **Live `health`, `channels.status`, `cache.invalidate` and shell events are withheld from
   persons.** `health` carries recent session keys, which embed customer phone numbers
   (`src/gateway/server-core/server-maintenance.ts:46`).

**Leaks to a person that spec 117 does not close:**

3. The connect snapshot used to carry `health` and `presence` to every socket. Pass 5 withholds detailed health from organization users at connect and in the health RPC. Presence still follows its existing policy.
4. `last-heartbeat` returned the heartbeat message preview. Pass 5 refuses it for organization users.
5. `pi-agent.orchestrations.get/list`, `cron.list`, `cron.runs`, `memory.snapshot` and `events.*`
   fall back to the default agent when no `agentId` is given, so the agent-assignment check never runs.
6. `send` with an owned session key can still deliver to any recipient through any channel account.
7. `presence` shows other clients' host and IP to persons.
8. Node and device delivery (`nodeSendToSession`, node `chat.subscribe`) is not filtered, and a
   shared-token client can take the `node` role without a paired device
   (`src/gateway/server/ws-connection/message-handler.ts:564`).
9. Agent memory is per agent, and `tools.sessions.visibility` set to `agent` or `all` lets an
   agent read sibling sessions.

**Hub:**

10. The original draft left `POST /api/workshop/groupchat/[id]/advance` unscoped. Pass 5 adds a persisted creator check before advancing the run.
11. Session task routes (`/api/servers/[id]/sessions/[sessionKey]/tasks`) are not scoped per person.
12. The original Hub draft used different ownership rules for list and open. Pass 5 checks the persisted assistant ID and canonical key in both member paths.
13. `user_agents` is empty and has no assignment UI; `userState.allowedAgentIds` is never filled,
    so a non-admin sees every agent of the organisation in pickers and is refused when they chat.
14. The hub applies `chat` events from any session of an agent when no run is in flight
    (`src/lib/services/gateway.svelte.ts`, `onChatEvent`).

**Product:**

15. Staff cannot chat with an agent shared by the organisation. Private per-person chats on shared
    agents need a `user:<userId>` session-key shape, about 20 hub call sites, and a second
    ownership rule on the gateway.
16. Earlier chats on shared agents under old keys lack a reliable individual owner. The owner
    included these chats in the same-org audit exception on 2026-12-06. Unattributed, conflicting
    and mixed-organization Gateway transcripts need reconciliation before exposure.
    The Gateway loader serves only active-store identities. Reset/rotation archives need
    a qualified reader; intentionally deleted transcripts need an explicit scope decision.
    The offline plan reports archives separately and never emits live bindings for them.
17. The four pass-3 drafts do not implement the 2026-12-06 org-admin read decision. Hub
    `issueGatewayJwt` issues `user` for org admins and Hub #679's exemption is platform-only.
    Gateway #380/#381 treat `org_admin` as a member and have no trusted same-org chat read
    path. Do not remove `org_admin` from that gate to implement the exception.

18. The browser still needs an ordinary Gateway link to get a per-gateway credential.
    Hub's stored-chat audit does not require that link, but an org admin without
    a link cannot yet audit the Gateway transcript copy. Add a purpose-limited
    audit path, not an exception that hands out an ordinary read+write credential.

## TO-BE

- 1: the QR and pairing result go only to the socket that asked for them.
- 2: each event is either split into a person-safe payload or stays admin-only by decision.
- 3 to 9: each closed or accepted in writing, before spec 045 step T051 for 3 to 6.
- 10 to 14: scoped, or accepted.
- 15: retain the current limit for new member chats on shared agents.
- 16: reconcile legacy transcripts using trusted historical organization provenance and document
  uncovered cases. Keep an unknown individual owner empty.
- 17: implement the read-only exception using canonical membership and a trustworthy chat
  organization binding, without read logging. See pass 5 in the spec and tasks T602–T608.
- 18: qualify read-only audit access for unlinked canonical org admins without granting ordinary Gateway access.

## DELTA

Each item is a slice of its own; 1 and 3 to 6 belong in the spec 045 launch checklist.
Proving tests follow spec 117's pattern (`server-broadcast.inventory.test.ts`, the method
classification in `server-methods.test.ts`, hub route tests).

## Out of scope

Launching spec 045 itself.

## Verification

Per item, on a gateway configured for user tokens: two non-admin users, each sees only their own
data in the WebSocket frames and in the method results named above.
