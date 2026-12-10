# Route contracts: spec 168, S1

**Pinned source**: hub `40f9ca8f`.

**Errors:** every new error body has the form `{ code, message }`, where `message` is fixed Hub copy, never gateway text. Error bodies and Hub logs carry no full account number; masks are `…` plus the last three digits.

**Numbers in responses:**
- `accountId` appears only in `view=accounts` rows, because the page must send it back.
- Chat IDs in list and thread rows are the customer's number, as in the dock today.

## 1. `GET /api/messages` (extended)

- **Permission:** `crm:view`, checked in the handler (`src/routes/api/messages/+server.ts:13-14`). No route in this contract is in the `apiReadCapability` prefix table (`src/server/services/rbac.service.ts:971-1010`), so the handler checks are the gate.
- **Existing views:** unchanged when `scope` is absent.
- **Plugin switch:** when it is off for (organisation, target gateway), all three new forms return 404 `plugin_disabled`.

### `view=accounts&channel=whatsapp`

```ts
200 {
  gateway: { channel: 'dev' | 'prd'; label: string } | null;  // null: no gateway for the build channel; accounts = []
  catalog: 'ok' | 'unavailable';                              // 'unavailable': rows come from the channels table, none sendable
  accounts: Array<{
    accountId: string;
    label: string;          // channels.label, else the catalog name, else 'WhatsApp'
    masked: string;         // '…' + last three digits
    personal: boolean;      // only the caller's own personal accounts are listed
    receiveOnly: boolean;   // channels.replies === 'none'
    linked: boolean | null;
    sendable: boolean;      // catalog 'ok' && enabled && linked !== false
  }>;
}
```

### `view=conversations&scope=whatsapp[&accountId=…][&limit=25][&offset=0]`

- `200 { gateway, catalog, conversations: Array<{ accountId, chatId, direction, content, occurredAt, senderName, senderHandle, sendState }> }`
- `sendState` is the snippet row's `metadata.sendState`, or `'sent'` for an outbound row without it and `null` for inbound.
- With no gateway: `{ gateway: null, catalog: 'ok', conversations: [] }`.
- With the catalog unavailable: the fallback set (spec FR-03) and `catalog: 'unavailable'`.
- An `accountId` outside the set gets 403 `account_not_usable`.
- `limit` is capped at 100.

### `view=thread&scope=whatsapp&accountId=…&chatId=…[&limit=60]`

- `200 { messages: Array<{ clientId, direction, content, occurredAt, accountId, senderName, sendState }> }`
- `sendState` is as above. A `pending` row is never returned: its `chat_id` is null.
- Whole rows are not returned, so the `error` and `metadata` columns stay on the server.
- An `accountId` outside the set gets 403. `limit` is capped at 200.

## 2. `POST /api/messages/send` (extended)

- **Permission:** CRM write, central (`rbac.service.ts:872`).

### Request

```ts
// Today's body (dock, unchanged path):
{ channel: string; chatId: string; text: string; clientId?: string }

// Page body (new path, selected by the presence of accountId):
{
  channel: 'whatsapp';
  accountId: string;            // required for the new path
  chatId?: string;              // reply; exactly one of chatId | to
  to?: string;                  // New chat
  text: string;                 // 1..20000
  clientId: string;             // UUID v4, required
}
```

- **Without `accountId`:** the request goes to `sendConversationMessage` exactly as today: the same zod schema, the same 502 mapping, no claim. A pinned test asserts this (SC-06d).
- **With `accountId`:** the new schema applies. A body with `to` but no `accountId` is a 400.

### Responses (new path)

| Status | Body | When |
|---|---|---|
| 200 | `{ outcome: 'accepted', clientId, account: { label, masked } }` | finalize `sent` |
| 200 | `{ outcome: 'accepted', clientId, account, recorded: false }` | the gateway accepted, but the finalize update failed |
| 202 | `{ outcome: 'unknown', clientId, account }` | classification `unknown`, or a repeat (see [Repeats](#repeats)) |
| 400 | `invalid_request` | schema failure; both or neither of `chatId`/`to`; `clientId` not a UUID |
| 403 | `account_not_usable` | the named account, or the thread's own account, is not usable by this person |
| 404 | `plugin_disabled` | a `to` send while the plugin is off |
| 404 | `unknown_conversation` | `chatId` with no row in scope for that account |
| 409 | `client_id_conflict` | a repeat `clientId` with another account, chat or text |
| 422 | `invalid_recipient` | `to` does not start with `+`, or fails `^\d{8,15}$` after `normalizeChannelUserId` |
| 422 | `refused` | classification `refused` (body `{ code: 'refused', reason: 'no_listener' \| 'invalid' \| 'empty_text' }`) |
| 503 | `accounts_unavailable` | the catalog read failed |
| 503 | `gateway_unavailable` | no gateway is assigned (before the claim, no row), or classification `refused` with reason `connect` |

These checks run before the claim, and a failure there writes no row:
- the schema and the recipient, which need no gateway;
- the gateway resolution (`resolveOrgGatewayRpc`; `No gateway is assigned…` at `gateway-rpc.ts:344-345` answers 503 `gateway_unavailable`);
- the plugin switch, which needs the gateway ID;
- account usability, which reads the catalog through `channels.status` (2.5 s);
- the existing-thread lookup.

Because the gateway is resolved before the claim, no row is ever written with `refused:no_gateway`.

### Classification

The rules are applied in order to the result or error of `gateway.call('channels.send', …, { timeoutMs: 15000 })`, after the claim. S1 changes `gateway-rpc.ts:200` to append ` (request sent)` when `requestId` is set, as timeout and close already do (`:194-203`). After that change, every failure after dispatch carries either that marker or the `gateway channels.send failed:` prefix (`:273-277`).

| # | Match | Outcome | Reason |
|---|---|---|---|
| 1 | message contains `(request sent)` | unknown | — |
| 2 | any other error whose message does not start `gateway channels.send failed:` (connect refusal `gateway connect failed:` at `:257`, timeout or close before dispatch, a socket error before dispatch) | refused | `connect` |
| 3 | message starts `gateway channels.send failed:`; the JSON after it parses as `{ code, message }` with `code` `INVALID_REQUEST` or `FORBIDDEN` (checks before the handler or before dispatch, `gw:src/gateway/server-methods/channels.ts:269-275`, `gw:src/gateway/server-core/server-methods.ts:288-393`) | refused | `invalid` |
| 4 | as 3, `code` `UNAVAILABLE` and `message` contains `No active WhatsApp Web listener` (`gw:src/web/active-listener.ts:57-59`, checked before sending at `gw:src/web/outbound.ts:31`) or `cannot send messages on this gateway` (`channels.ts:280-287`) | refused | `no_listener` |
| 5 | success with `messageId === ''` (empty text after sanitising, nothing sent, `gw:src/web/outbound.ts:47`) | refused | `empty_text` |
| 6 | success otherwise | accepted | — |
| 7 | any other `ok:false` answer (`gateway channels.send failed:` with another code or message, or JSON that does not parse) | unknown | — |

The refusal reason goes into the `error` column (`refused:<reason>`). The gateway text is logged with the account masked and never returned.

### Repeats

These apply when the claim insert conflicts on `(org_id, client_id)`.

| Stored row | Response |
|---|---|
| another `account_id`, `metadata.chatId` or `content` | 409 `client_id_conflict` |
| `sent` | 200 `{ outcome: 'accepted', clientId, account }` |
| `unknown` | 202 `{ outcome: 'unknown', … }` |
| `pending`, younger than 60 s | 202 `{ outcome: 'unknown', … }` (still in flight; no dispatch) |
| `pending`, 60 s or older | finalize as `unknown` (one update that sets `chat_id`, as in the data model), then 202 `{ outcome: 'unknown', … }` |
| `refused` | re-claim (data model), then dispatch; a lost race → 202 `unknown` |
| a row without `metadata.sendState` (written by another path) | 409 `client_id_conflict` |
