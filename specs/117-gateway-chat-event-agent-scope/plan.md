# Implementation Plan: Each person's chats are their own

**Spec**: [spec.md](./spec.md) (pass 5) | **Date**: 2026-12-06 | **Repos**: `minion_hub` (PR base `master`), `minion` (PR base `DEV`)

## Summary

Keep the four draft PRs in dependency order. Pass 3 implemented the member slices against November bases. Pass 5 includes legacy chats, including shared-agent chats, in the same-organization read exception for organization admins, with no chat-read logging and no expanded mutation or platform permissions. The owner approves this security spec and merges every PR. Deploy all slices and verify on a local/dev user-token gateway before spec 045 step T051.

| Slice | Draft | Pass-5 work |
|---|---|---|
| S1 Hub token | Hub #678 | Preserve the stored assistant-id claim. Add narrowly scoped admin read authority from canonical membership. |
| S2 Hub stored chat | Hub #679, stacked on #678 | Authorize same-org admin reads under tenant-scoped queries. Preserve own-session mutations for human organization clients. |
| S3 Gateway requests | Gateway #380 | Bind claim to target organization and session. Distinguish read versus mutation, and filter lists before transcripts. |
| S4 Gateway delivery | Gateway #381, stacked on #380 | Use the same organization-aware read predicate for session events. Preserve targeted delivery and the event inventory. |

## Rebase and design gate

Use the existing drafts and rebase each stack in order. Resolve catalog conflicts by carrying over only the translated denial key. Keep all drafts open and separate. Do not merge while spec 045 I4, claim semantics or provenance of session organization are incompatible with the planned exception. The current drafts do not prove those boundaries.

Before changing the authorization code, confirm canonical membership and session provenance end to end. Walk audience selection and the legacy shared-audience overlap in spec 045. Walk connect, refresh, role changes, and each handler's actual session resolver. Determine whether a trusted, existing mapping proves a chat belongs to a member of the token's organization. The roster helper alone does not: it treats unscoped agents as global. If no authoritative binding exists for a legacy chat, withhold it from the exception. If active in-scope chats lack a binding, plan the migration/backfill before calling the spec ready to ship.

## Technical plan

### S1 Hub: token ownership and admin read claims

Preserve the caller's stored personal-assistant ID in `issueGatewayJwt` rather than deriving it from the profile ID. Normalize and deduplicate IDs. Treat an unavailable assistant lookup as no own-assistant binding and leave unrelated token issuance functional. Scope the binding to the token's tenant and target gateway. Test legacy IDs, no assistant, unrelated explicit assignments and wrong gateway.

Read the target-org role from canonical current membership, not `profiles.role` or UI state. Use a distinct signed `chatAudit` claim for current built-in owners/admins. Preserve the ordinary `user` role and scopes. A distinct `personalChatAgentId` claim comes from the canonical active personal-agent binding to the exact Gateway registry row. An assigned agent ID never establishes ownership. Reject both claims for the legacy shared audience. The Gateway rechecks the configured audience and expiry at use time, and connect and refresh both install the bound claim. Align spec 045 I4 and test renewal, downgrade, loss of membership and wrong audience. The original draft found no sender for `hub.assignment.changed`; verify that before attempting to update any push path.

### S2 Hub: stored reads and writes

Separate read and mutation policy at `src/server/auth/authorize.ts` and apply it to the actual tenant-scoped reads. Existing platform and service privileges are not used to identify an org admin. Preserve `requireCoreCtx` and underlying tenant/gateway filters.

- `GET /api/chat-history?agentId=` and `GET /api/servers/[id]/sessions/[sessionKey]/messages`: prove canonical membership, then query the owner’s exact gateway and assistant rows or allow the administrator to read tenant-scoped stored rows, including shared chats.
- `GET /api/servers/[id]/sessions`: filter server-side by readable session. Use the same canonical ownership basis for list and detail.
- Sessions and messages `POST`: own session and matching agent, including for org admins as human organization clients.
- `GET /api/workshop/groupchat/[id]`: creator or same-org admin, including runs with no creator. Cancel and advance remain creator-scoped for human organization clients.
- Preserve the existing translated gateway `FORBIDDEN` error surface. Do not create a read-audit event or persistence write.

### S3 Gateway: request and list policy

Split `src/gateway/sessions/session-owner.ts` into distinct own-session and readable-session decisions, or equivalent typed predicates. Use the same canonical resolver as each downstream handler. Bind a foreign chat read to the proven JWT organization, even for an old shared chat with no person owner. Bind writes to the person owner, never `org_admin` status or an unscoped agent. Do not exempt `org_admin` from `isPersonClient` as a shortcut.

In `authorizeGatewayMethod`, classify the supported chat reads and check them before the handler runs. Do not weaken assignment or scope checks for non-chat methods. Check every key for `sessions.preview`, handle alternate key names, and keep mutations and implicit-session methods on their existing own-session/deny branch. Keep denials as `FORBIDDEN` without echoing a key. In `sessions.list`, apply the same read policy before `listSessionsFromStore` can open transcript content. Retain the method inventory and verify new or unclassified methods do not inherit the admin exception.

### S4 Gateway: live delivery

Keep `PERSON_SAFE_EVENTS` and `SESSION_EVENTS` exhaustively classified. For session-bearing events, reuse the S3 read policy in `hasUserEventScope`, for both broadcasts and targeted delivery. Do not expand targeted recipient sets or expose missing-key, unknown-scope or unrelated operational events to org admins. Keep the connect snapshot and other known content routes in the [launch-blocker ledger](../../proposals/2026-11-15-chat-privacy-followups.md).

## Alternatives rejected

- Giving organization admins the platform/gateway admin credential would bypass assignment and expose non-chat actions.
- Letting `org_admin` bypass the member predicate would also bypass protections on writes, unscoped sessions and live events.
- Reusing the roster visibility rule by itself would admit global agents without establishing chat ownership.
- Deriving the assistant id from the profile id breaks legacy IDs.
- Per-person private chats on shared agents require separate keying work. Separate future member conversations on shared agents from the approved audit of their legacy chats.

## Verification and rollout

Run named Vitest suites and repository gates serially on the shared laptop under `systemd-run --user --scope -p MemoryMax=6G`. Do not run a full local Svelte check. Run focused Hub route and JWT tests, design/token lint and i18n compilation where applicable, and focused Gateway auth, request, list, broadcaster and inventory tests. Record fresh CI against full heads.

Use a local/dev gateway and seeded two-organization personas for SC-003 and SC-004. Prove same-org admin reads, cross-org denials, no foreign writes, unchanged machine credentials and no new read-audit writes. Verify the real Hub browser path and token audience via the test matrix before rollout. Do not connect to production data from a worker. Keep the release / shared-token change behind its existing owner gate.

## Legacy backfill and rollback contract

Use an additive, server-owned attribution keyed to the canonical session key and the exact transcript identity. A renamed key, a reused key with a new session ID, or a copied transcript must not inherit a reviewed binding. Treat missing/conflicting bindings as unassigned. New chat attribution must come from a verified identity and the actual server-side session creation path, not a request field. Reconciliation may read an approved offline snapshot or run after merge under a separate production execution gate.

1. Inventory active and archived session metadata without copying transcript content into logs or the report. Build a dry-run candidate from canonical Hub rows and verified historical custody. Do not use current Gateway URL, lease, roster visibility, default agent, or an arbitrary Hub message copy as sole evidence of Gateway ownership. For old shared-agent chats whose organization is proven, leave individual ownership empty unless evidenced.
2. Present counts and a bounded exception list. Require the owner to resolve conflicts or mixed-tenant records without disclosing another organization’s messages. Test stable results on a second dry run. Verify the snapshot is restorable and the exact inputs are versioned before applying.
3. Write only new attribution records. No existing Hub row, original transcript, message, session ID, or creator is rewritten or deleted. Protect the binding from client mutation and reject collisions before publishing it. Rerunning the import must preserve identical records and refuse conflicting records.
4. Roll back by withdrawing the imported attribution and scoped admin read authority. Leave member isolation and immutable transcript originals intact. Never roll back by restoring browser access to a shared Gateway token. Verify that historical results disappear for organization admins without exposing other tenants or losing original transcripts.

### Offline tooling and the remaining archive gate

The Gateway accepts an operator-owned `legacy-chat-bindings.json` under its actual state directory. Keep it out of the browser-readable gateway config and mode 0600. An entry needs the exact canonical session key, session ID and org ID. Omit `ownerProfileId` for known-org shared chats without a verified individual owner. Reject duplicate identity assertions, and do not let an attestation override authenticated creation when the two disagree.

Use `node scripts/plan-legacy-chat-bindings.mjs INVENTORY REVIEWS` from the Gateway checkout for the dry run. Both inputs are JSON arrays. Inventory rows contain `sessionKey`, `sessionId` and `status` (`live` or `archived`). Review rows contain the same identity, an `outcome` (`verified`, `mixed` or `unknown`) and an `evidence` pointer in the approved custody package. Only a verified row has `orgId` and may have `ownerProfileId`. After reviewing counts, pass `--bindings-out PATH` to produce a new private candidate file without overwriting an existing one. Move the reviewed output into place only after approval. To withdraw the legacy grant, remove the manifest or restore the previous version. This does not rewrite history.

The current reader serves legacy chats still indexed by the Gateway's live session store. The tool separately counts verified archived entries and never pretends they are served. Distinguish reset/rotation archives from intentionally deleted transcripts before approving an archive reader. Access to currently archived history, a production inventory, and the full two-organization release rehearsal remain open. Do not claim that deploying the reader reconciles all legacy data.
