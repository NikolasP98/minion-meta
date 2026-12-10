# Implementation plan: spec 168, S1 (WhatsApp page)

**Spec**: [168](spec.md) · [data model](data-model.md) · [contracts](contracts/routes.md) · [tasks](tasks.md)
**Scope**: S1 only. S2, S3 and S4 each get their own plan after S1 merges.
**Branch**: one `minion_hub` branch from a fresh `origin/master`, PR base `master`. Never commit to `master`. No gateway change.

## Technical context

- **Stack:** SvelteKit 2, Svelte 5, Bun.
- **Reused:**
  - `resolveOrgGatewayRpc` (gains `serverId`);
  - `readOrgChannelCatalog` and `isDevCopySlot`;
  - `cached` / `keys` / `tags` from `@minion-stack/cache`;
  - `withOrg`, `bustMessageCaches` (exported for the send service) and `enqueueConversationBrainChanges`;
  - `normalizeChannelUserId`;
  - `watchMessageChanges` (extended);
  - not reused: the dock's `mergeServerThread` (`omnichat-thread-cache.ts:12-22`) keeps only local `pending` or `failed` bubbles, so it would drop an `unconfirmed` bubble or a `sent` one with `recorded: false`. The page has its own merge (below); the dock's helper stays untouched.
- **Schema:** no change, no migration, no production operator step.
- **UI:** shared primitives and semantic tokens only (`ui-design-governance`), Paraglide text (EN and ES), keyboard and focus for both panes. Storybook first, per the owner's rule for UI changes.
- **Data:** synthetic organisations, a mocked gateway RPC and the disposable Postgres lane only.

## Page and component design

### `src/routes/(app)/channels/whatsapp/+page.server.ts`

```ts
return {
  gateway: { channel: 'dev' | 'prd'; label: string } | null,
  pluginDisabled: false,           // true never returns: the load throws 404 instead
  canSend: boolean,                // CRM write
  canDiagnostics: boolean,         // canViewPath('/channels/whatsapp/diagnostics')
  selection: { accountId: string | null; chatId: string | null },  // from ?account=&chat=
};
```

- **Server load:** it resolves the gateway and the plugin switch only. Accounts, list and thread are fetched by the page from `GET /api/messages`, so live refreshes reuse one path.
- **URL:** the selected account and chat live in the URL (`?account=…&chat=…`), so a reload or link keeps the view. An account not in the set is dropped silently.

### `+page.svelte` (owner of state)

- **Data it holds:**
  - the account set (`view=accounts`);
  - the list (`view=conversations&scope=whatsapp`), loaded 25 at a time with **Load more**, `offset` += 25;
  - the selected thread.
- **Live state:** one `watchMessageChanges({ orgId, profileId, fallbackMs: 15000, refresh, onStatus, onRefreshError })`. The banner follows spec FR-08 (“Updates every 15 s” when there is no subscription).
- **Thread cache:** owned by the page, keyed by `${accountId}|${chatId}`.
- **Thread merge:** `mergePageThread(server, local)` in `src/routes/(app)/channels/whatsapp/thread-merge.ts` returns the server rows plus every local bubble with no server row of the same `clientId`, whatever its state. Where both exist, the server row is shown and its state follows the FR-07 precedence.
- **After a send settles:** the page refetches the list and the open thread with `cache-control: no-cache`, as the dock does (`OmnichatDock.svelte:300`).
- **Scope changes:** each request carries a sequence number; a response for an older scope is dropped.
- **New chat:** a dialog with the number field and the “from” account. On submit it normalizes the number and checks the loaded list for `(accountId, '+digits')`. If found, it opens that thread; otherwise it opens an empty thread and sends with `to`. The server repeats the check (contract 2).
- **Labels:** `channels.label`, else the catalog name, else “WhatsApp” (server side).

### `src/lib/components/conversation/ConversationThread.svelte` (presentational)

```ts
interface ThreadMessage {
  clientId: string;                   // the row's client ID, or the local bubble's UUID
  direction: 'inbound' | 'outbound';
  content: string;
  occurredAt: string;                 // ISO time
  accountId: string;
  senderName: string | null;
  state: 'pending' | 'sent' | 'failed' | 'unconfirmed' | null;  // null for inbound; server 'unknown' → 'unconfirmed'
  local: boolean;                     // true while no server row has this clientId
}

interface Props {
  messages: ThreadMessage[];          // server rows merged with local bubbles by the host
  account: { label: string; masked: string; receiveOnly: boolean; linked: boolean | null } | null;
  canSend: boolean;
  sending?: boolean;
  onsend: (text: string) => void;     // host creates clientId, bubble and request
  onretry: (clientId: string) => void;
  onsendagain: (clientId: string) => void;
  emptyText?: string;
}
```

- **No fetching, cache or account set inside.** The host owns them, so S2 can mount the same component in the dock and the CRM card.
- **Bubbles:** the four FR-07 states, each with its account line.
- **Account line:** shown above the composer only when `account` is set.

### Route registrations

- `route-access-registry.ts`: `['/channels/whatsapp', 'crm:view']`, `['/channels/whatsapp/diagnostics', 'channels:view']`.
- `route-design-manifest.ts`:
  - `screen('/channels/whatsapp', 'WhatsApp', 'business-operations', 'master-detail')`;
  - `screen('/channels/whatsapp/diagnostics', 'WhatsApp diagnostics', 'platform-reliability', 'record-detail', { fixtureId: 'plugin-channel-detail', states: MUTATING_DETAIL_STATES })`.
- `docs/artifacts/UI-ROUTE-CONTRACT.md`: both routes.
- `channel-href.ts` and its test: `canChat` becomes a required third argument. All three call sites pass it: `ChannelsNav.svelte:20`, `src/routes/(app)/channels/+page.svelte:16` (the admin-only filter) and `:76` (the card link).
- `platform-admin-methods.ts:163`: the `/channels/<x>` rule exempts exactly `/channels/whatsapp`; `admin-surfaces.test.ts` lists it among the pages that are never hidden.
- `OmnichatDock.svelte`: the **Open WhatsApp** header link only.

## Gates

Each commit runs its focused tests. The final head runs:
- `bun run check` (zero errors);
- `bun run lint:design` and `bun run lint:tokens`;
- `bun run i18n:compile`;
- `bun run a11y`;
- every focused file named in [tasks](tasks.md);
- the native lane `bun x vitest run --config vitest.qa-native-postgres.config.ts <files>`, after the disposable preflight in [spec 163 quickstart](../163-hub-module-slots/quickstart.md). New native files are registered in `scripts/qc/native-postgres-manifest.ts` (lane `qa-native`, with `minimumAssertions` and `requiredBehaviors`).

Never run the full `bun run test` with an app `.env` present.

## Constitution check

| Gate | How it applies |
|---|---|
| Spec before code | Spec 168 with pinned anchors, acceptance lines, a test per transition, contracts and a data model. |
| Slice-scoped PR | One Hub PR for S1. |
| RBAC, i18n, lint | Two route-access entries; no API RBAC change; localized text; all gates. |
| Security and data | No schema change. The dock and CRM send paths are pinned unchanged. The owner reviews before merge (Kip asks); every organisation with the plugin gets the page. |

## Implementation PR description template

```
Spec 168 · S1 · FR-xx … · Tasks T1xx–T1xx
Production effect at merge: the WhatsApp page for every organisation with the plugin enabled; dock, CRM, reminders and reconfirm unchanged.
Undo: revert the PR.
Budget: scoped list median <n> ms on 120,000 rows (≤ 250 ms).
Gates on head <sha>: check · lint:design · lint:tokens · i18n:compile · a11y · focused vitest <files> · native-postgres <files>
Not verified: <list>
```
