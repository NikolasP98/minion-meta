# Tasks: WhatsApp chat in the WhatsApp plugin

**Inputs**: [spec 168](spec.md) · [plan and PR template](plan.md) · [data model](data-model.md) · [contracts](contracts/routes.md)

**Rules for every task:**
- One checkbox is one reviewable commit with its test, in one repo.
- Paths are relative to `minion_hub/` unless marked `gw:`.
- Use Bun, not npx, and run focused tests only.
- SQL runs only on the disposable Postgres lane (`vitest.qa-native-postgres.config.ts`, registered in `scripts/qc/native-postgres-manifest.ts`), after the disposable preflight.
- Never touch production.

## S1 · WhatsApp page (Hub)

- [ ] T101 **FR-02 / SC-02a–c.** Scope parameters and index.
  - **Service:** add optional `{ gatewayIds, accountIds, excludeGroups }` to `listRecentConversations` and `listThreadMessages` in `src/server/services/messages.service.ts`, per the [predicate](data-model.md#scope-predicate-page-reads-s1) and [cache keys](data-model.md#cache-keys).
  - **Migration:** add `supabase/migrations/<ts>_messages_org_wa_scope_idx.sql`.
  - **Tests:**
    - `src/server/services/messages.service.test.ts`: no scope gives today's SQL and keys; scope adds `g` and `a`.
    - `src/server/services/messages-wa-scope.sql.integration.test.ts`: two gateways with the same account ID, null-gateway and null-account rows, a group row, and the EXPLAIN index-only scan on 50,000 rows. Register it in the manifest.
  - **Commands:**
    - `bun x vitest run src/server/services/messages.service.test.ts`
    - `bun x vitest run --config vitest.qa-native-postgres.config.ts src/server/services/messages-wa-scope.sql.integration.test.ts`
- [ ] T102 **FR-03 / SC-03a–c.** `usableWhatsAppAccounts(ctx, target, call)` in `src/server/services/crm-channels.service.ts`.
  - **Behaviour:**
    - reads `readOrgChannelCatalog` on the given target;
    - drops `isDevCopySlot` accounts;
    - joins `channels` rows (`gateway_id in (gatewayId, serverId)`, `type='whatsapp'`) for label, `replies` and `owner_profile_id`;
    - drops other people's personal accounts;
    - computes `sendable`;
    - throws `AccountsUnavailableError` on a catalog failure.
  - **Test:** `src/server/services/crm-channels.service.test.ts` (new).
  - **Command:** `bun x vitest run src/server/services/crm-channels.service.test.ts`
- [ ] T103 **FR-01, FR-02, FR-03 / SC-01a.** Extend `GET /api/messages` with `view=accounts` and `scope=whatsapp` per [contract 1](contracts/routes.md#1-get-apimessages-extended-s1). The plugin switch is read from `plugin_org_disabled` for (organisation, target gateway uuid, `whatsapp`).
  - **Test:** `src/routes/api/messages/server.test.ts` (new): no gateway, catalog unavailable, a foreign account (403), plugin disabled (404), unchanged dock views.
  - **Command:** `bun x vitest run src/routes/api/messages/server.test.ts`
- [ ] T104 **FR-05, FR-06, FR-09, FR-13 / SC-05, SC-06a–c, SC-09a–b.** One send service, `sendMessage(ctx, { channel, chatId | to, accountId?, text, clientId })`, in `src/server/services/crm-send.service.ts`.
  - **Behaviour:**
    - resolves the target once;
    - resolves the account per FR-05;
    - claims, dispatches and finalizes per the [data model](data-model.md#send-state-on-the-ledger-row);
    - maps errors to typed outcomes with no gateway text.
  - **Callers:** `sendConversationMessage` becomes a wrapper over it. The route `src/routes/api/messages/send/+server.ts` takes the [contract 2](contracts/routes.md#2-post-apimessagessend-extended-s1) schema and status table.
  - **New chat:** `to` validation and `chat_id = '+' + digits`; an existing thread is reused.
  - **Readers:** the five readers exclude failed rows.
  - **Tests:**
    - `src/server/services/crm-send.service.test.ts`: 0, 1 and 2+ accounts; a personal account of another person; repeat `clientId`; failed re-claim; a “(request sent)” timeout gives `unknown`; a timeout with no marker gives `refused`; finalize failure gives `recorded:false`; the no-listener error text never surfaces.
    - `src/routes/api/messages/send/server.test.ts` (new)
    - `src/server/services/crm-send-claim.sql.integration.test.ts`: the claim conflict, the `failed` re-claim, the five readers ignoring a failed row. Register it in the manifest.
  - **Commands:**
    - `bun x vitest run src/server/services/crm-send.service.test.ts src/routes/api/messages/send/server.test.ts`
    - the native lane for the SQL file.
- [ ] T105 **FR-08 / SC-08.** `src/lib/realtime/message-refresh.ts` gains optional `onStatus(live)` and `onRefreshError(err)`. Existing callers are unchanged.
  - **Test:** `src/lib/realtime/message-refresh.test.ts` (new): a `SUBSCRIBED → CLOSED → SUBSCRIBED` sequence, no `profileId`, a refresh error.
  - **Command:** `bun x vitest run src/lib/realtime/message-refresh.test.ts`
- [ ] T106 **FR-07, FR-10 (component only) / T-B1…T-B9.** Add `src/lib/components/conversation/ConversationThread.svelte`: channel-neutral thread, composer, bubble machine (`pending | sent | failed | unconfirmed`), and the account line when `channel = 'whatsapp'` and the chat is not a group.
  - **Behaviour:** “Send again” with a warning. The thread cache comes from `omnichat-thread-cache.ts`.
  - **Story:** `ConversationThread.stories.svelte` covers every bubble state and account line.
  - **Test:** `src/lib/components/conversation/ConversationThread.mounted.test.ts`, one test per row T-B1…T-B9.
  - **Command:** `bun x vitest run src/lib/components/conversation/ConversationThread.mounted.test.ts`
- [ ] T107 **FR-01, FR-04, FR-08, FR-09 / SC-01a–c, SC-04.**
  - **Pages:**
    - `src/routes/(app)/channels/whatsapp/+page.server.ts` and `+page.svelte`: two panes; account filter; list with banner; New chat dialog with number and “from”; empty states for no gateway, no accounts, no chats and catalog unavailable; scope-change discards stale responses.
    - `src/routes/(app)/channels/whatsapp/diagnostics/+page.server.ts` and `+page.svelte`: the old iframe through `loadPluginControlCenter`, keeping the `ai` gate.
  - **Registries:** `route-access-registry.ts`, `route-design-manifest.ts`, `channel-href.ts` and its test, `docs/artifacts/UI-ROUTE-CONTRACT.md`, Paraglide messages. A page story comes first.
  - **Test:** `src/routes/(app)/channels/whatsapp/page.mounted.test.ts`.
  - **Commands:**
    - `bun x vitest run 'src/routes/(app)/channels/whatsapp/page.mounted.test.ts' src/lib/components/channels/channel-href.test.ts src/lib/nav/modules-rbac.test.ts`
    - then `bun run check`, `bun run lint:design`, `bun run lint:tokens`, `bun run i18n:compile`, `bun run a11y`.
  - Open the S1 PR with the template.

**Dependencies:** `T101 ∥ T102 ∥ T105`, then `(T101, T102) → T103`, then `(T102, T103) → T104`, then `T104 → T106`, then `(T103, T104, T105, T106) → T107`.

## S2 · CRM card and Home dock on the shared component (Hub)

- [ ] T201 **FR-10 / SC-10.** Timeline account: `getContactTimeline` returns `account_id`, and the CRM message route `src/routes/api/crm/contacts/[id]/message/+server.ts` uses the S1 send service and contract.
  - **Tests:** `src/server/services/crm-send.service.test.ts` (contact path, 409s) and `src/routes/api/crm/contacts/[id]/message/server.test.ts`.
  - **Command:** `bun x vitest run src/server/services/crm-send.service.test.ts 'src/routes/api/crm/contacts/[id]/message/server.test.ts'`
- [ ] T202 **FR-04, FR-05, FR-10 / SC-04, SC-10.** `ContactChat.svelte` and `OmnichatDock.svelte` render `ConversationThread`. The dock key becomes the object key from the [data model](data-model.md#conversation-key).
  - **Tests:** existing tests are updated, not deleted: `OmnichatDock.mounted.test.ts`, `src/lib/a11y/role-button-keys.mounted.test.ts`, `omnichat-thread-cache.test.ts`, and a new `src/lib/components/crm/ContactChat.mounted.test.ts`. A Telegram thread renders and sends as today.
  - **Command:** `bun x vitest run src/lib/components/my-agent/OmnichatDock.mounted.test.ts src/lib/a11y/role-button-keys.mounted.test.ts src/lib/components/my-agent/omnichat-thread-cache.test.ts src/lib/components/crm/ContactChat.mounted.test.ts`
- [ ] T203 **FR-05 / SC-05.** Door follow-up holds when `account_id` is empty, before the claim, in `src/server/services/doors-followup.service.ts`.
  - **Test:** `doors-followup.service.test.ts` asserts `held`.
  - **Command:** `bun x vitest run src/server/services/doors-followup.service.test.ts`
  - Then run the full gate set and open the S2 PR.

**Dependencies:** `S1 merged`, then `T201 → T202`, with `T203` in parallel.

## S3 · WhatsApp connections per plan (Hub)

- [ ] T301 **FR-11 / SC-11b, SC-11d, SC-11e.** `PLAN_LIMITS` in `src/server/entitlements/catalog.ts`, and `planLimit(orgId, key)` in `src/server/services/entitlements.service.ts`. It reads the plan regardless of `isEnforced()` and falls back like `orgAllowsForConfig`.
  - **Test:** `src/server/services/entitlements.service.test.ts`.
  - **Command:** `bun x vitest run src/server/services/entitlements.service.test.ts`
- [ ] T302 **FR-11 / SC-11a, SC-11c.** Count under the advisory lock inside `createChannel` for WhatsApp; 409 `plan_limit` from `POST /api/servers/[id]/channels`. A number the organisation already has is exempt.
  - **Tests:**
    - `src/server/services/whatsapp-connections.sql.integration.test.ts`: parallel creates of two numbers yield one row; the same number passes; dev-copy slots are skipped. Register it in the manifest.
    - `src/routes/api/servers/[id]/channels/server.test.ts` (new)
  - **Commands:** the native lane for the SQL file, plus `bun x vitest run 'src/routes/api/servers/[id]/channels/server.test.ts'`.
- [ ] T303 **FR-11.** `GET /api/channels/whatsapp/allowance`. `ChannelSetupWizard.svelte` checks it before the WhatsApp `connect` step (both entries); `ChannelGroup.svelte` disables **Add account** with “N of M used”; the wizard shows the `plan_limit` copy.
  - **Tests (new):** `src/routes/api/channels/whatsapp/allowance/server.test.ts` and `src/lib/components/channels/ChannelSetupWizard.mounted.test.ts`.
  - **Command:** `bun x vitest run src/routes/api/channels/whatsapp/allowance/server.test.ts src/lib/components/channels/ChannelSetupWizard.mounted.test.ts`
  - Then run the gates and open the S3 PR.

**Dependencies:** `T301`, then `T302`, then `T303`.

## S4 · `channels.send` idempotency and organisation check (gateway, then Hub)

- [ ] T401 **FR-12 / SC-12a–c.** `gw:src/gateway/server-methods/channels.ts`: `channels.send` uses `context.dedupe` (key `channels.send:${idempotencyKey}`, successes only) plus an in-flight map. When `client.orgId` is set, it checks `resolveAccountOrgIds`, fail-closed. First confirm that role `user` may call `channels.send` under the method scopes; if not, add the scope in the same commit.
  - **Test:** `gw:src/gateway/server-methods/channels.send.test.ts` (new).
  - **Commands:** `pnpm vitest run src/gateway/server-methods/channels.send.test.ts`, then `pnpm vitest run test/ci/`.
  - Open the gateway PR.
- [ ] T402 **FR-12.** Hub: `OrgRpcOptions.jwt` in `src/lib/server/gateway-rpc.ts`. Person sends in `crm-send.service.ts` pass `issueGatewayJwt`; system senders are unchanged.
  - **Tests:** `src/lib/server/gateway-rpc.test.ts` and `src/server/services/crm-send.service.test.ts`.
  - **Command:** `bun x vitest run src/lib/server/gateway-rpc.test.ts src/server/services/crm-send.service.test.ts`
  - Open the Hub PR after T401 is deployed.

**Dependencies:** `S1 merged`, then `T401 (deployed)`, then `T402`.
