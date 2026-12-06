# Feature Specification: Each person's chats are their own

**Feature Branch**: `spec/116-pos-booking-state-hardening` (meta, shared with spec 116); hub code on its own branches (PR base `master`), gateway code on its own branches (PR base `DEV`)

**Created**: 2026-11-12 · **Pass 5**: 2026-12-06 (organization-admin reads include legacy chats)

**Status**: Draft, pass 5. The owner decided the read policy and included old chats. The legacy attribution, implementation and rollout gates below remain open. Security approval and merge are still owner gates.

**Input**: Found during the implicit-state-machine audit the owner requested on 2026-11-11. Owner 2026-11-14, on the isolation model: "right, each person has their own chats, not shared." Owner 2026-11-14: "begin implementation using egm + speckit (opus 5.5 for writing code)".

**Repos**: `minion` (gateway), `minion_hub`. **Tags**: `security`, `permissions`, `test`. The owner approves this spec before code is merged and merges every PR.

## Release dependency: spec 045

When a browser uses the shared gateway token, it connects as a gateway admin, not as the signed-in member. Gateway privacy cannot be enforced on that path. The 2026-11-15 config read found no `multiTenant.oidcIssuers`. A 2026-11-20 handover recheck found issuers configured on both gateways but did not establish whether browsers could still use the shared token. The 2026-12-06 audit did not check production.

Spec 045 supplies per-gateway user tokens. **Deploy all four slices and pass the dev-gateway checks before spec 045 step T051** (hub shared-token flag off). The hub's stored-row checks take effect at hub deploy independently of gateway token cutover. Do not claim end-to-end privacy until the browser no longer uses the shared token.

## Why this exists

Once browsers connect with their own token, the gateway still does not know which person a conversation belongs to. A member could:

- receive the text of every assistant conversation as it is written (`chat` and `agent` events go to every client);
- read any conversation on request (`chat.history`, `sessions.preview`, `sessions.list` with last message);
- write into any conversation (`chat.send`, `chat.abort`);
- read stored chat rows from four hub routes that check only organisation membership.

## The rule

**A member sees only their own chats. An organization admin can read every chat of that organization for auditing, including old shared-agent chats.** The owner decided on 2026-12-06: “actually, any admin can read. No logging for reads required.” The later decision that day was “org admins can view chats for auditing, also include all old chats.” Do not add chat-read audit logging.

- A **member** here is a signed-in organization member without the admin read exception. At the gateway this must be a validated human JWT. Existing platform/gateway administrator and machine credentials keep their current access. Do not grant those credentials or scopes to organization admins.
- An **organization admin** is a signed-in human with a current built-in admin or owner membership in the target organization. Platform role, cached UI state and a client-supplied organization ID do not establish that membership.
- An **owned session** in this slice belongs to the caller's stored personal assistant and current organization. Resolve and normalize the canonical key `agent:<agentId>:…` before checking it. Explicit assignment to an agent does not by itself make the assignee the owner.
- The hub must use the stored assistant id when issuing tokens. The November audit found legacy ids that cannot be derived as `personal-<user id>`.

For members, ownership gates reading, live delivery, and mutation. For org admins, the exception covers history, previews, session listing and live chat/session events for member chats whose organization is established by a trusted server-side binding. It does not grant sending, aborting, editing, deleting, cancelling, other members' agents, unrelated events or administrative capabilities. An unknown person does not block audit reads when the organization is proven. An unknown organization always blocks the exception. Do not treat an unscoped agent, shared audience or gateway association alone as proof that a chat belongs to the admin's organization.

## Existing chats and attribution

Gateway session entries store a session ID and transcript path, not the originating organization or signed-in profile. A shared-agent key can be reused by several people or organizations. Hub `gateway.org_id` is a mutable assignment and multiple organization rows can share a URL (Hub `supabase/migrations/20260719210000_gateway_channel_lease.sql`). A live lease or roster does not prove historical custody. The earlier volume-split design also allowed copies of some historical data and required human review to map agents to organizations ([volume tenancy §6](../2026-07-10-per-org-volume-tenancy.md)). The current volume name is not proof of exclusive origin.

| Existing chat | Organization and person evidence | What a member sees | What an organization admin sees |
|---|---|---|---|
| Hub stored personal chat | Its tenant-scoped row establishes the Hub copy's organization. The canonical `personal_agents` stored agent ID, gateway binding and profile establish the owner where they agree with the row and key. This includes legacy stored agent IDs. | The owner can read and write. Other members cannot. | Same-org admin reads; only the owner can write under organization roles. |
| Hub stored shared-agent chat or workshop run | Use the stored tenant scope. Use a trustworthy persisted creator where the schema has one, such as a workshop run. Never pick an owner from the agent roster, an assignment, or a request parameter. | An unowned chat gives no member a new read or write. A workshop run with a known creator remains creator-scoped. | Same-org admin reads, including old rows with no creator. No new write access. |
| Gateway old personal-assistant chat | Match its canonical key and transcript/session identity to verified historical organization evidence and the canonical personal-assistant owner. A current assistant assignment is not evidence that an old transcript stayed in that organization. | The proven owner can read and write while an active member of that org. Others cannot. | The proven org's admin can read only. |
| Gateway old shared-agent chat with provable organization | Attest its exact transcript/session identity using a trusted historical record or proven exclusive custody of that transcript. Leave person ownership empty unless there is trustworthy per-person evidence. | No new access for an unowned chat. | The proven org's admin can read only. |
| Gateway old mixed-org or unattributed chat | Preserve the original. No permission follows from its current path, audience, or holding organization. A mixed transcript needs a separately qualified partition with message-level provenance before it can be exposed as org-only history. | No newly granted access. | No access through the organization-admin exception until provenance is resolved. Existing platform access is unchanged. |

The rollout must reconcile all legacy chats, including historical records the active session lists do not enumerate. Report recognized, unknown, conflicting, mixed and archived items separately. Unknown or mixed items are a coverage gap, not a successful backfill. No broad fallback or per-person claims from legacy request bodies. Do not declare the “all old chats” requirement met while any attributable history is omitted or any remaining cases lack an owner-approved resolution. The implementer must not query production to reconcile these records before merge.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Members cannot read or write one another's chats (Priority: P1)

**Independent Test**: use two members, a same-organization admin and an admin of another organization. Only the chat owner and the same-organization admin can read the chat. Only the owner can mutate it among these human organization roles.

**Acceptance Scenarios**:

1. A member's request for someone else's session is refused with `FORBIDDEN` before the handler runs. Requests for their own chats work as before.
2. A member's `sessions.list` returns only their own sessions. The handler filters before opening transcripts.
3. An org admin can list, read history and preview member chats in their organization, without creating a chat-read audit record. A foreign-org admin cannot list or read those chats. Neither admin can act on another member's chat.
4. A human org client calling `agent` without an owned key, or a method that implicitly acts on a foreign session, is refused.
5. An existing platform/gateway administrator or machine credential behaves as before.

### User Story 2 - Live events follow the same read rule (Priority: P1)

**Independent Test**: broadcast `chat` (delta, final, error, aborted) and `agent` events for B's session. B and a same-org admin are eligible to receive them. An unrelated member and a foreign-org admin receive nothing. The read exception never expands the recipient set of a targeted event.

**Acceptance Scenarios**:

1. When a session event can be attributed to a member chat, only human clients with read access under the rule are eligible for delivery.
2. If a content-bearing event has no session key or no provable session scope, withhold it from human organization clients. `health` and `heartbeat` are not safe events.
3. Delivery for events on the reviewed no-content list is unchanged.
4. Targeted events go only to the intended recipients who also pass the read rule.
5. Unknown event names are withheld from human organization clients. The inventory test fails until the event is classified.

### User Story 3 - The hub's stored chat rows follow the same rule (Priority: P1)

**Independent Test**: exercise sessions, stored messages, chat history and workshop group run reads with the owner, another member, a same-org admin and a foreign-org admin.

**Acceptance Scenarios**:

1. A foreign session read or write by a member is refused with the hub's permission error. The member's list includes only their own sessions.
2. An org admin can read member chats and group runs created by members in their organization. Preserve the tenant predicates on every data read. A foreign-org admin receives no rows or transcript.
3. The admin exception does not authorize writing someone else's stored rows or cancelling their run. Existing platform-admin access stays unchanged.

### User Story 4 - My token names my assistant (Priority: P1)

**Acceptance Scenarios**:

1. **Given** a member with a personal assistant, **When** the hub issues a gateway token, **Then** its agent list contains the assistant's stored id, plus any explicit assignments.
2. **Given** a member without an assistant, **When** a token is issued, **Then** the list is unchanged from today.

### Edge Cases

- Keys are canonicalised the way request handling does it and compared in lower case.
- A present but non-string `sessionKey`, `key` or `keys[]` element is refused for a human organization client.
- Platform-admin impersonation retains its existing semantics. An org admin role must be checked for the effective organization and is never promoted to platform admin.
- `session.scope: global` collapses main sessions into one key and is unsupported for member isolation.
- A member who opens an agent that is not their assistant is refused. The hub shows a clear message.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The gateway MUST authorize from the canonical session key and trusted owner and organization bindings. It MUST distinguish an own-session mutation from an authorized read.
- **FR-002**: For a human organization client, a request carrying `sessionKey` MUST be authorized before its handler runs. Only classified chat reads may use the org-admin exception.
- **FR-003**: Apply the same check to `sessions.preview` (`keys[]`, all keys), `sessions.patch` (`key`) and every `pi-agent.*` method that takes `key`. Do not turn an unknown method into an admin read implicitly.
- **FR-004**: For human organization clients, `agent`, `send` and implicit-session operations still require own-session authorization. Keep `mesh.run`, `mesh.plan.auto`, `mesh.retry`, `pi-agent.spawn`, `pi-agent.orchestrate` and `wake` refused as in the draft. Authorize `pi-agent.subagents.list` against the session it actually reads.
- **FR-005**: For human organization clients, `sessions.list` MUST filter to readable sessions before opening any transcripts.
- **FR-006**: For human organization clients, the broadcaster MUST restrict session events by the read rule and permit other events only on the reviewed no-content list. Targeted delivery MUST enforce both target and read scope.
- **FR-007**: A test MUST fail when an event name is broadcast that is on neither list, and when a READ or WRITE method that takes a session parameter is not covered by FR-002 to FR-004.
- **FR-008**: Existing platform/gateway administrator and machine credentials MUST be unaffected by FR-002 to FR-006. The existing scope guards and agent-assignment checks for other operations remain in force.
- **FR-009**: The hub MUST add the caller's stored personal-assistant id to the token agent list, and to any assignment update it pushes to the gateway.
- **FR-010**: Hub stored-chat and group-run routes MUST enforce owner-only mutations for human organization clients and same-organization admin reads, without relaxing tenant checks. Use the existing permission error on denial.
- **FR-011**: The hub MUST show a clear message when the gateway refuses a chat request with `FORBIDDEN`.
- **FR-012**: The hub MUST derive the org-admin read authority from canonical membership in the requested organization. The gateway MUST bind it to that organization, the intended audience and a proven session organization. It MUST NOT map to `operator.admin` or add chat-read logging.

## AS-IS

The December 6 static audit used hub `master` at `2b9e555297e5eaa0ab4639fb198749367d77d79f` and gateway `DEV` at `798d2f7c95f9d9af7ee769940253c01959c1e0e4`. Hub `issueGatewayJwt` returns `user` for organization owners/admins and reserves `admin` for the platform role (spec 045 I4). The gateway accepts an `org_admin` claim, but its combined session list has no organization filter. The existing roster's `agentVisibleToOrg` allows unscoped/global agents, so it is not, by itself, a transcript check. Hub #679 checks the platform role for its exemption. Gateway #380/#381 group a validated `org_admin` with ordinary members in `isPersonClient`. These gaps need more than dropping a role from that predicate.

Historical baseline below: gateway `4d13f613`, hub `644aa215` and production observations from 2026-11-14/15. The production rows are dated evidence, not current assertions.

| # | Behaviour today | Anchor |
|---|---|---|
| A1 | A session entry has no owner; `chat.send` records the client app id, never `client.userId`. | gateway `src/config/sessions/types.ts:25-148`; `src/gateway/server-methods/chat/handlers.ts:314`, `:333-336` |
| A2 | `chat.history` takes no client; `chat.send` and `chat.abort` never compare the session with the caller. | `chat/handlers.ts:64`, `:129`, `:193` |
| A3 | Request authorisation looks only at a parameter named `agentId` or `agent`. | `src/gateway/server-core/server-methods.ts:331-346` |
| A4 | `sessions.list` and `sessions.preview` receive no client. | `src/gateway/server-methods/sessions.ts:114`, `:129` |
| A5 | `chat` and `agent` payloads carry `sessionKey` and no agent id, so the broadcast filter passes them to everyone; `agent` frames can lack a session key; `heartbeat` carries a message preview with no key. | `src/gateway/server-core/server-chat.ts:247-306`, `:337-342`, `:469`; `server-broadcast.ts:94-118`; `src/infra/heartbeat-events.ts:5-20` |
| A6 | A user token always carries a user id; its agent list comes only from the hub's `user_agents`, which is empty. | gateway `src/gateway/auth/auth-jwt.ts:105-126`; hub `src/server/services/gateway-jwt.service.ts:186-192`; hub Turso `user_agents` = 0 rows |
| A7 | A new personal assistant's id is `personal-<userId>`; an existing row keeps its stored id. Production: 14 assistants, 12 match the owner's profile id, 2 differ. | hub `src/server/services/personal-agent.service.ts:71-72`, `:103`, `:134`; Supabase `personal_agents` |
| A8 | Four hub routes return or accept stored chat rows for any member of the organisation. | hub `src/routes/api/servers/[id]/sessions/[sessionKey]/messages/+server.ts:10-56`; `src/routes/api/servers/[id]/sessions/+server.ts:6-11`; `src/routes/api/chat-history/+server.ts:6-19`; `src/routes/api/workshop/groupchat/[id]/+server.ts:7-13` |
| A9 | Production gateways validate no user tokens and browsers hold the shared token. | faces and default `minion.json`: `auth.mode: token`, no `multiTenant`; hub `src/routes/api/servers/[id]/token/+server.ts:31` |

**Live use (production session stores, keys only, 2026-11-15):** faces has 57 personal-assistant sessions, 55 updated in the last 30 days. Across both gateways, web chats on non-personal agents updated in 30 days: 1 `main` and 5 workshop sessions. Not measured: who opened those six.

## TO-BE (invariants)

- **I1**: A member receives only their own chat frames. An org admin is eligible for the organization's verified chat frames, never other organizations' frames.
- **I2**: Members cannot list, read or mutate foreign sessions. Org admins may list and read current and old same-org chats through Hub and Gateway, with no chat-read log and no expanded write authority.
- **I3**: a new content-bearing event, or a new session-taking method, cannot ship unclassified (FR-007).
- **Unchanged**: existing platform/gateway administrator and machine access, node delivery, the broadcast sequence counter. Reuse existing wire fields if they can safely represent the policy.

## DELTA

| # | Transition | Proving test |
|---|---|---|
| D1 | Ownership and readable organization use trusted bindings | `session-owner.test.ts`: own, explicitly assigned but not owned, same-org member, cross-org member, unknown org, non-personal and malformed keys |
| D2 | Reads and writes are authorized before the handler | `server-methods.test.ts`: `chat.history`, `sessions.preview` with mixed keys, rejected writes by a same-org admin, methods without a key, and all FR-004 cases |
| D3 | `sessions.list` opens transcripts only for readable keys | Handler tests for member and admin lists carrying same-org, foreign and unknown-scope sessions |
| D4 | Events use the same read policy | `server-broadcast.test.ts`: chat states, agent and PI frames, same-/cross-org admin, missing key, safe/unsafe events and targeted delivery |
| D5 | Inventories | tests that list every broadcast event name and every READ/WRITE session-taking method and fail on an unclassified one |
| D6 | Existing platform/gateway administrator and machine access unchanged | Existing tests for those client kinds stay green |
| D7 | Token carries the assistant id | `gateway-jwt.service.test.ts`: matching id, legacy id, no assistant, with an explicit assignment |
| D8 | Hub route reads and mutations enforce owner and org boundaries | Route tests by persona, including same-org admin read, foreign-org denial, and no added read-log write |
| D9 | Gateway authority is tenant- and audience-bound | JWT issue, connect and refresh tests for the canonical target-org role, stale/removed membership, wrong audience and unchanged scopes |

## Success Criteria *(mandatory)*

- **SC-001**: A member and a foreign-org admin receive zero frames and zero transcript bytes for another member's chat. A same-org admin can list and read that chat without a chat-read audit record, but cannot mutate it.
- **SC-002**: Existing gateway and hub tests for platform admins and legacy machine clients pass unchanged.
- **SC-003**: In a local/dev user-token gateway, two members chat simultaneously. Verify new chat and history, both stores, same-org admin reads, cross-org admin denial, foreign-write refusal and targeted delivery.
- **SC-004**: Spec 045's `scripts/qa/gateway-jwt-probe.ts` matrix still passes.

## Consequences the owner accepts by approving

1. **Staff chat only with their own assistant.** A non-admin can no longer chat with an agent shared by the organisation; they get a clear refusal. Production shows one such chat in 30 days. Per-person chats on shared agents are a follow-up (a hub-wide session-key change at about 20 call sites).
2. **Staff lose the gateway's view of everything that is not theirs**: channel conversations with customers, cron runs, other agents' sessions, heartbeats. The hub's Sessions page and pickers show a non-admin only their assistant's sessions.
3. **Old shared-agent chats are in the audit read scope.** A verified organization can audit its old shared-agent chats even when they have no individual owner. This does not enable new member chats on shared agents or transfer ownership of old chats.
4. **Existing gateway admins retain their access.** An organization admin's exception is read-only and confined to verified chats in their organization, including old shared-agent chats.
5. **Gateway privacy depends on spec 045 cutover.** Hub stored-row enforcement does not depend on browser gateway credentials.

## Out of scope (each recorded in the ledger)

- Launching spec 045 (owner steps T050–T055).
- Per-person chats on shared agents; filling `user_agents`; the hub's unused `allowedAgentIds`.
- Node and device delivery; a shared-token client taking the `node` role.
- Agent memory, which is per agent, and the `tools.sessions.visibility` setting.
- The other gateway audit findings.

## Assumptions

- Human claims come from trusted, non-simulated organization membership. Role changes and expiry must follow spec 045's revocation/refresh contract.
- An explicit assignment to another person's personal assistant must not be accepted as ownership. Verify the ownership binding and backfill or fail closed for ambiguous data.

## History

- Pass 1 (2026-11-12): filter `chat` events by agent assignment. Rejected by the 2026-11-14 critique (`egm/critic_report.md`).
- Pass 2 (2026-11-15): owner from the session key, including a `user:<id>` key shape for shared agents and a hub key helper.
- Pass 3 (2026-11-15): reviews in `egm/pass2_reviews.md`. Changes: production has no user-token clients yet; person defined by token role; assistant id comes from the token list (legacy ids); shared-agent chats and the hub key helper dropped; events allowed by a reviewed list instead of passed by default; hub stored-row routes added; `agent.wait` and `exec.approval.request` dropped from the gate.
- Pass 4 (2026-12-06): the owner confirmed the same-organization admin read exception and no read logging. The original review evidence is historical. The admin authorization path and requalification remain open in [the plan](./plan.md).

- Pass 5 (2026-12-06): the owner explicitly included all old chats. Separate organization and person attribution, require reconciliation of legacy and archived transcripts, and do not infer historical tenancy from a current gateway assignment.
