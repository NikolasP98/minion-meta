# Data model: spec 168, S1

**Pinned sources**: hub `40f9ca8f`, gateway `DEV` `1e0420dd`.
**Schema changes**: none. No table, column, index or grant change.

## Conversation key

`(org_id, gateway, account_id, chat_id)` on channel `whatsapp`, where `chat_id` is the peer. The page carries it as `{ accountId, chatId }`; the gateway is implied by the build channel. The dock's key `${channel}:${chatId}` (`OmnichatDock.svelte:28`) does not change in S1.

## Scope parameters

The server resolves `gateway = resolveOrgGatewayRpc(org)` once per request and uses it for both the reads and the send (`src/lib/server/gateway-rpc.ts:332-351`). S1 adds `serverId` to the returned `OrgGatewayRpc` (the target already has it, `src/server/services/gateway-lease.service.ts:316-322`). `$gw_uuid = gateway.gatewayId`, `$gw_server = gateway.serverId` (`legacy_server_id ?? id`). `$accounts` is the person's usable set (spec FR-03), narrowed to one account when the filter is set. An empty set returns `[]` without a query.

## Scoped list

New function `listScopedWhatsAppConversations(orgId, scope, limit, offset)` in `src/server/services/messages.service.ts`.

```sql
with threads as (
  select account_id, chat_id, max(occurred_at) as last_at
  from messages m
  where m.org_id = $org
    and m.channel = 'whatsapp'
    and m.gateway_id in ($gw_uuid, $gw_server)
    and m.account_id = any($accounts)
    and m.chat_id is not null
    and m.is_group is not true
  group by account_id, chat_id
  order by max(occurred_at) desc nulls last
  limit least($limit, 100) offset greatest($offset, 0)
)
select t.account_id, t.chat_id, t.last_at as occurred_at,
       l.direction, l.content, l.send_state,
       n.sender_name, n.sender_handle
from threads t
left join lateral (
  select direction, content, metadata->>'sendState' as send_state
  from messages m
  where m.org_id = $org and m.channel = 'whatsapp'
    and m.account_id = t.account_id and m.chat_id = t.chat_id
    and m.gateway_id in ($gw_uuid, $gw_server)
    and m.is_group is not true
    and m.content is not null and m.content <> ''
  order by m.occurred_at desc nulls last limit 1
) l on true
left join lateral (
  select sender_name, sender_handle
  from messages m
  where m.org_id = $org and m.channel = 'whatsapp'
    and m.account_id = t.account_id and m.chat_id = t.chat_id
    and m.gateway_id in ($gw_uuid, $gw_server)
    and m.is_group is not true
    and m.direction = 'inbound' and m.sender_name is not null
  order by m.occurred_at desc nulls last limit 1
) n on true
order by t.last_at desc nulls last
```

- **Grouping:** by `(account_id, chat_id)`, not by gateway, so one thread is not split between the two stamped forms.
- **Defaults:** `limit` defaults to 25; `offset` defaults to 0.

## Scoped thread

New function `listScopedWhatsAppThread(orgId, scope, accountId, chatId, limit)`, which returns the newest `limit` rows (default 60, max 200):

```sql
select * from messages m
where m.org_id = $org and m.channel = 'whatsapp'
  and m.account_id = $account and m.chat_id = $chat
  and m.gateway_id in ($gw_uuid, $gw_server)
  and m.is_group is not true
order by m.occurred_at desc nulls last
limit least($limit, 200)
```

- **Reminder and reconfirm mirrors:** they never show. They have a null `chat_id` (`reminders.service.ts:296-304`, `reconfirm.service.ts:605-613`), as in the dock today, and S1 does not change them.
- **Rows outside the scope:**
  - rows with a null `account_id` (4 in production) never show on the page;
  - rows of a dev-copy slot never exist (ingest drops them, `src/routes/api/messages/ingest/+server.ts:26-31`).

## Cache keys

The tag stays `messages`, so ingest and finalize drop both shapes.

| Read | Key | TTL |
|---|---|---|
| Scoped list | `keys.hub('wa-convos', {t: org, d: {g: $gw_uuid, a: sortedAccounts, n, o}})` | 2 min, swr 30 s |
| Scoped thread | `keys.hub('wa-thread', {t: org, d: {g: $gw_uuid, a: accountId, id: chatId, n}})` | 2 min, swr 30 s |
| Usable accounts | `keys.hub('wa-accounts', {t: org, d: {g: $gw_uuid, p: profileId}})` | 30 s, catalog failures not cached |

A `cache-control: no-cache` request skips the cache, as the dock's reads do today (`src/routes/api/messages/+server.ts:21-25`).

## Budget, not index

S1 adds no index. The scoped list runs on `messages_org_chat_idx (org_id, channel, chat_id, occurred_at)` plus heap filtering.

**Budget test** `src/server/services/messages-wa-scope.sql.integration.test.ts` (native lane):
- **Fixture:** in one organisation, 120,000 WhatsApp rows under one account and one gateway, spread over 2,000 chats at 60 rows each and split across both gateway forms. Each row is about 2 KB wide (content and metadata padded with incompressible random text; the test asserts the average row width), as production rows average (1.6 GB over 749,000 rows): the list must heap-fetch every WhatsApp row of the organisation, because `gateway_id`, `account_id` and `is_group` are not in `messages_org_chat_idx`. It also has 5,000 rows of a second gateway, 500 group rows, rows with a null gateway and rows with a null account.
- **Setup:** `vacuum analyze messages`, then one warm-up run.
- **Assertion:** the median of 5 runs of the scoped list (limit 25, offset 0) is **≤ 250 ms**. The test also asserts the row correctness of SC-02a and the exclusions.
- **Plan output:** the test prints `explain (analyze, buffers)` for the record and asserts nothing about plan nodes.

### If the budget fails

S1 does not merge. A separate change adds this index, with the guard copied from `supabase/migrations/20260825170000_crm_insights_cold_path_indexes.sql` (statement timeout; raise unless the index is valid and ready). It follows that change's own operator step before any build runs migrations on the shared database:

```sql
create index concurrently messages_org_wa_scope_idx
  on public.messages (org_id, channel, account_id, chat_id, occurred_at)
  include (gateway_id)
  where chat_id is not null and is_group is not true;
```

## The claim row

It uses the existing `messages` row (unique `(org_id, client_id)`), written through `withOrg` as `app_ledger`. That role may select, insert and update but not delete (`meta:supabase/migrations/20260603074413_messages_rls.sql:14`). Visibility is therefore controlled through `chat_id`: chat-keyed readers (dock list and thread, CRM timeline view, the page) skip a null `chat_id`. The reminder and reconfirm outbound windows also match on `sender_id` digits (`reminders.service.ts:616-623`, `reconfirm.service.ts:464-468`); `sender_id = account_id` keeps a claim from reading as “staff wrote to this customer”. Readers that ignore `chat_id` (generic `GET /api/messages`, `/api/messages/stats`, `listLedgerAccounts`) see claim rows; the spec lists them under Not covered.

| Field | Claim | Finalize `sent` | Finalize `unknown` | Finalize `refused` |
|---|---|---|---|---|
| `chat_id` | `null` | `metadata.chatId` | `metadata.chatId` | stays `null` |
| `success` | `null` | `true` | `null` | `false` |
| `error` | `null` | `null` | `'send_unconfirmed'` | the refusal code (`refused:no_listener`, `refused:invalid`, `refused:empty_text`, `refused:connect`) |
| `metadata.sendState` | `'pending'` | `'sent'` | `'unknown'` | `'refused'` |
| `metadata.chatId` | `+digits` or the thread's chat ID | — | — | — |
| `metadata.claimedAt` | ISO time | — | — | — |
| `metadata.sentBy` | `ctx.profileId` | — | — | — |
| `metadata.source` | `'whatsapp-page'` | — | — | — |
| `account_id`, `gateway_id` | the resolved account, `$gw_uuid` | — | — | — |
| `direction`, `content`, `occurred_at`, `is_group` | `outbound`, the text, now, `false` | — | — | — |
| `sender_id`, `is_bot` | the account ID, `false` (as `buildOutboundRow`, `crm-send.service.ts:36-39`) | — | — | — |
| `message_id`, `sender_name` | `null` | — | — | — |

**Statements:**
- **Claim:** `insert … on conflict (org_id, client_id) do nothing returning id`. When no row comes back, read the stored row and apply the [repeat table](contracts/routes.md#repeats).
- **Re-claim a `refused` row:**

  ```sql
  update messages
  set metadata = metadata || jsonb_build_object('sendState','pending','claimedAt', now()),
      success = null, error = null, occurred_at = now()
  where org_id = $org and client_id = $cid and account_id = $account
    and metadata->>'sendState' = 'refused'
  returning id
  ```

  `occurred_at = now()` makes a retry sort at its own time. No row back means another request won the race; return `unknown`.
- **Finalize a stale `pending` (repeat only):** a repeat that finds `pending` with `claimedAt` 60 s or older runs one update that sets `chat_id = metadata->>'chatId'`, `error = 'send_unconfirmed'` and `sendState = 'unknown'`, guarded by `metadata->>'sendState' = 'pending'`, then answers 202 `unknown`. No read path does this.
- **Finalize:** one `update … where org_id = $org and client_id = $cid` (for `refused`, also `and metadata->>'sendState' = 'pending'`), followed by `bustMessageCaches(org)`. Only `sent` then calls `enqueueConversationBrainChanges` with the row.
  - **Contact stats:** setting `chat_id` fires `crm_contact_activity_message_change` (`supabase/migrations/20260825100000_crm_contact_activity_rollup.sql:270-273`), which rebuilds the contact's stats under `app_ledger`. Finalize is the first Hub statement that updates `chat_id`, so T109 asserts the rebuilt stats.
  - **Broadcast:** the update fires none; the trigger fires once per insert statement (`20261209120000_crm_message_broadcast.sql:115-118`), at the claim, while the row is invisible. Other viewers see the row at the next insert in the organisation or on reload.
