---
id: 2026-12-09-hub-whatsapp-crm-read-boundary
title: Restrict Hub message reads and live hints to CRM readers
stage: spec
status: review
pass: 1
created: 2026-12-09
updated: 2026-12-09
repos: [minion_hub]
proposal: 2026-12-08-whatsapp-persistent-hub-inbox
verdict: pending
type: fix
tags: [security, data, logic, test]
---

# Restrict Hub message reads and live hints to CRM readers

## 0. Product

The owner's 9 December decision was yes to restricting home dock chats and their live signal to people with the view-CRM permission, as its own change. Ana's custom role lacks `crm:view`. The home dock no longer offers chats to her, a direct message read returns 403, and no message signal reaches her browser. The five standard roles keep their default access. An organization's explicit overrides still govern access. Production custom-role counts are unknown and are not part of the work.

## 1. AS-IS

[Hub #832](https://github.com/NikolasP98/minion_hub/pull/832) adds the shared refresh lifecycle without changing access. The following source locations are relative to Hub unless otherwise noted.

- `supabase/migrations/20260725223000_messages_realtime_broadcast.sql` admits members to `org:<orgId>:events`. The function revision in `20260913200000_security_hardening.sql` broadcasts message, client, account and chat IDs. Supabase caches Broadcast receive policy at join and JWT refresh, so replacing the policy on that same topic does not evict a previously admitted connection. [Supabase Realtime authorization](https://supabase.com/docs/guides/realtime/authorization#updating-rls-policies)
- `src/routes/api/messages/+server.ts` admits tenant context but does not check `crm:view`. In checked-in consumers, `OmnichatDock.svelte` is the only runtime caller of that exact GET path. It reads the conversation list (including pagination) and selected thread. `messages-realtime-broadcast-migration.test.ts` invokes that handler directly.
- CRM contact chat reads its `+page.server.ts` timeline through the existing CRM dataset boundary. The assistant has no exact GET caller and does not use these ledger list services. The Gateway's flusher and migration script use `POST /api/messages/ingest` with a gateway credential. `GET /api/messages/stats` (sync status) and `POST /api/messages/send` (dock reply) are separate routes. The Gateway's Microsoft Teams `/api/messages` webhook is a separate service.

## 2. TO-BE

Require `crm:view` on the exact GET route using Hub's existing CRM capability enforcement. Apply the existing client capability pattern to hide the home chat dock and its menu option. Keep Notes and all separately authorized routes unchanged. Keep the existing CRM contact load and apply no new record- or field-level policy in this slice.

Send an empty JSON object as the private `message.committed` payload on a new organization-and-profile-specific topic. Authorize its receive policy against the principal identified by `auth.uid()`, active membership and the effective `crm:view` grant. Use the same SQL audience rule to choose recipients at send time, so a socket admitted earlier receives nothing from a later write after that profile's grant is revoked. Prior already-admitted HTTP responses or already-queued signals cannot be recalled. Preserve default and override precedence, multi-role OR, organization-local role validation, legacy fallback and the existing active-member platform-admin convention. Do not expose an audience-list RPC.

Retire writes to the old topic in the same migration so cached old joins receive no new signals. Preserve the ledger schema and Gateway ingest contract. The versioned topic and envelope do not route new events to old clients. Old open #832 tabs need a reload at cutover to use live refresh again. Do not merge or deploy as part of this spec or its implementation draft.

## 3. DELTA and proof

| Transition | Expected evidence |
| --- | --- |
| Gate the exact message read and dock | API fixtures prove deny, 401 for no session, and successful tenant-scoped reads for a member with the grant. Mounted fixtures prove the dock does not render, fetch or subscribe without it. The Gateway ingest method and sibling read and send routes remain unchanged. |
| Replace the legacy signal | Run the real migrations against synthetic PostgreSQL fixtures. Assert no rows after rollback or an idempotent retry, no new old-topic signal and an exact empty object on private topics addressed only to eligible recipients in the inserted organization. Verify a role revoke prevents publication to the old recipient topic without relying on socket reauthentication. |
| Preserve effective-role semantics | Compare SQL admission with Hub's capability resolver over the five standard roles, explicit denials, local and unknown custom roles, multi-role OR, both role models, platform admin, revoked membership and cross-organization attempts. Resolve recipients once per inserted organization per statement rather than once per ledger row. |
| Keep authorized clients live | Mounted dock and CRM tests prove one coalesced refetch per burst, no healthy polling, catch-up on rejoin and visibility, and unchanged HTTP-rendered data. The ID-free signal cannot filter by contact, so an open CRM timeline refetches on a burst in its active organization. |

## 4. Out of scope

The two-pane inbox, account-aware grouping, delivery and unread state, Gateway contract changes, record and field policy for the dock, and production access or counting are out of scope. Human review of this security and data change and human merge approval remain required. A draft implementation does not approve the spec or authorize rollout.

## 5. Verification

Run the Hub message migration, dock, CRM contact, authorization and Gateway ingest tests against synthetic fixtures. Run the migration/seed and compatibility checks and both design gates. The stacked PR must run equivalent full CI on its exact head without committing changes to the held base branch. Review the recipient selection and legacy-client cutover separately before authorizing a release.
