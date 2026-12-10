# Data model: spec 168

The pinned sources are hub `40f9ca8f` and gateway `DEV` `1e0420dd`. This model adds no new table and no new column. Its only schema change is one expand-only index.

## Conversation key

`(org_id, gateway, account_id, channel, chat_id)`, where `chat_id` is the peer. The browser carries it as an object `{ gatewayId, accountId, channel, chatId }`, never as a joined string. The existing dock key `${channel}:${chatId}` (`OmnichatDock.svelte:28`) stays unchanged until S2. In S2 the dock key becomes the object, and its string form for maps is `JSON.stringify` of the four fields.

## Scope predicate (page reads, S1)

The server resolves `target = resolveOrgChannelTarget(org, currentBuildChannel())` once per request. This is the same resolution `resolveOrgGatewayRpc` uses. `accounts` is the usable set from FR-03.

```sql
m.org_id     = $org
and m.channel    = 'whatsapp'
and m.gateway_id in ($target_gateway_uuid, $target_server_id)   -- both stamped forms
and m.account_id = any($accounts)                                -- never empty: empty set ⇒ no query
and m.chat_id is not null
and coalesce(m.is_group, false) = false                          -- S1 lists no groups
```

The predicate has two `gateway_id` forms because ingest writes `legacy_server_id ?? id` (`src/server/auth/resolve-identity.ts:152`), while Hub sends write the gateway uuid (`src/server/services/crm-send.service.ts:100,153`). A candidate exposes both: `gatewayId` and `serverId = legacy_server_id ?? id` (`src/server/services/gateway.pg.service.ts:331-358`).

Rows outside the predicate:

| Rows | On the page | In the dock and CRM |
|---|---|---|
| `gateway_id` null (7 in production) | Not shown | Unchanged (shown, as today) |
| `account_id` null (4 in production) | Not shown | Unchanged |
| The same account ID under two gateways (one pair in production) | Each gateway's rows show only on its own build channel | Unchanged (mixed, as today) |
| Rows of a dev-copy slot | Never present: ingest drops them (`src/routes/api/messages/ingest/+server.ts:26-31`) | — |

The scope parameters `gatewayIds?: string[]` and `accountIds?: string[]` are optional on `listRecentConversations` and `listThreadMessages`. When both are absent, the SQL and cache keys are byte-identical to today's. A test pins this.

## Cache keys

| Read | Today (`messages.service.ts`) | Scoped (S1) |
|---|---|---|
| List | `keys.hub('omnichat-convos', {t: org, d: {n, o}})` (`:403`) | `{t: org, d: {n, o, g: target_gateway_uuid, a: sortedAccounts}}` |
| Thread | `omnichat-thread {t, c, id, n}` (`:502`) | `{t, c, id, n, g, a: accountId}` |

The tag invalidation is unchanged: the `messages` tenant tag drops both shapes.

## Index

No current index leads with, or includes, `gateway_id` (Kip, production read, 10 Dec). The list's index-only scan of `messages_org_chat_idx` (`messages.service.ts:409-416`) would turn into heap reads for the new filters.

```sql
-- operator, production, before the S1 merge (owner-approved step):
create index concurrently if not exists messages_org_wa_scope_idx
  on public.messages (org_id, channel, gateway_id, account_id, chat_id, occurred_at)
  where chat_id is not null;

-- hub migration supabase/migrations/<ts>_messages_org_wa_scope_idx.sql (no-op where present):
create index if not exists messages_org_wa_scope_idx
  on public.messages (org_id, channel, gateway_id, account_id, chat_id, occurred_at)
  where chat_id is not null;
```

- **Precedent:** `supabase/migrations/20260822233000_messages_crm_agg_covering_idx.sql`.
- **Label:** the PR carries `seed-unaffected`, because the seed writes no `messages` rows the index changes.
- **Lock:** the migration runs under the repo's 5 s `lock_timeout`. Production already has the index by then, so the statement is a no-op there.
- **Gate (SC-02c):** on the disposable Postgres lane, with 50,000 fixture rows across two gateways, `EXPLAIN (costs off)` of the scoped list shows `Index Only Scan using messages_org_wa_scope_idx`.
- **Rollback:** revert the PR. The index stays (harmless). Dropping it is a separate contract step.

## Send state on the ledger row

The row is the existing `messages` row, unique on `(org_id, client_id)`. It has no new column.

| Field | Claim (before dispatch) | Finalize |
|---|---|---|
| `success` | `null` | `true` (accepted), `false` (refused); stays `null` (unknown) |
| `metadata.sendState` | `'pending'` | `'sent' \| 'failed' \| 'unknown'` |
| `metadata.claimedAt` | ISO time | — |
| `message_id` | `null` | stays `null` (keeps `messages_org_channel_account_msg_uniq` out of play) |
| `account_id`, `gateway_id` | the resolved account and the gateway uuid | — |
| `sender_name`, `agent_id` | as `buildOutboundRow` today | — |

- **Claim:** `insert … on conflict (org_id, client_id) do nothing returning id`. When no row is returned, read the stored row:
  - `failed`: re-claim with `update … set metadata = jsonb_set(…,'pending'), success = null where sendState = 'failed' returning id`, then dispatch;
  - `pending` younger than 60 s: return `unknown`, no dispatch;
  - anything else: return the stored outcome, no dispatch.
- **Finalize:** a plain `update … where org_id = $org and client_id = $cid`.
- **Hints:** the insert fires `message.committed` (statement trigger on insert). The update fires none (`supabase/migrations/20261209120000_crm_message_broadcast.sql:84-118`).
- **Readers that must ignore failed rows** (`metadata->>'sendState' is distinct from 'failed'`):
  - `doors-followup.service.ts:136`
  - `doors-faq-draft.service.ts:58`
  - `reconfirm.service.ts:465`
  - `reminders.service.ts:617`
  - `crm-journey.service.ts:224`

  Pending and unknown rows count as sent.

## Connection count (S3)

```sql
select count(distinct regexp_replace(c.account_id, '\D', '', 'g'))
from channels c
where c.tenant_id = $org and c.type = 'whatsapp'
  and c.account_id is not null and c.account_id <> ''
```

- Dev copies are not `channels` rows (`whatsapp_dev_copy_claims`), so they need no exclusion. A row whose account is a dev-copy slot by `isDevCopySlot` is skipped in code as a guard.
- The count runs under `pg_advisory_xact_lock(hashtext('wa-connections:' || $org))` in the same transaction as the insert in `createChannel`.
