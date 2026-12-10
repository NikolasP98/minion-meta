# Tasks: spec 168, S1 (WhatsApp page)

**Inputs**: [spec 168](spec.md) · [plan and PR template](plan.md) · [data model](data-model.md) · [contracts](contracts/routes.md)

**Rules for every task:**
- One checkbox is one commit with its test.
- Paths are relative to `minion_hub/`. “(new)” marks a new test file.
- Use Bun, not npx, and run focused tests only.
- SQL runs only on the disposable Postgres lane after the preflight.
- Never touch production.

## Server: reads

- [ ] T101 **FR-02.** `resolveOrgGatewayRpc` also returns `serverId`.
  - **Test:** `src/lib/server/gateway-rpc.test.ts`.
  - **Command:** `bun x vitest run src/lib/server/gateway-rpc.test.ts`
- [ ] T102 **FR-01 / SC-01a.** `isPluginDisabledForOrg(orgId, gatewayId, pluginId)` in `src/server/services/plugin-org.service.ts` (new file): reads one `plugin_org_disabled` row; an absent row is enabled.
  - **Test:** `src/server/services/plugin-org.service.test.ts` (new).
  - **Command:** `bun x vitest run src/server/services/plugin-org.service.test.ts`
- [ ] T103 **FR-03 / SC-03a–d.** `usableWhatsAppAccounts(ctx, gateway)` in `src/server/services/crm-channels.service.ts`: the catalog on the given target, with dev-copy slots dropped; the digit join to `channels` rows (`gateway_id = gatewayId`, raw SQL for `owner_profile_id`); the owner rule; label; `sendable`; a 30 s cache; the fallback on catalog failure.
  - **Test:** `src/server/services/crm-channels.service.test.ts` (new).
  - **Command:** `bun x vitest run src/server/services/crm-channels.service.test.ts`
- [ ] T104 **FR-02 / SC-02a–c.** `listScopedWhatsAppConversations` and `listScopedWhatsAppThread` in `src/server/services/messages.service.ts`, per the [data model](data-model.md), with cache keys `wa-convos` / `wa-thread`.
  - **Tests:**
    - `src/server/services/messages.service.test.ts`: the existing dock SQL and keys are unchanged (SC-02b).
    - `src/server/services/messages-wa-scope.sql.integration.test.ts` (new, native): the 120,000-row budget (≤ 250 ms), rows about 2 KB wide, two gateways, null-gateway rows excluded from list and thread, null-account and group exclusions, and invisible claim rows. Registered in the manifest.
  - **Commands:**
    - `bun x vitest run src/server/services/messages.service.test.ts`
    - `bun x vitest run --config vitest.qa-native-postgres.config.ts src/server/services/messages-wa-scope.sql.integration.test.ts`
- [ ] T106 **FR-01, FR-02, FR-03 / SC-01a, SC-03c.** `GET /api/messages`: `view=accounts` and `scope=whatsapp` for conversations and thread, per [contract 1](contracts/routes.md#1-get-apimessages-extended). Covers the plugin-off 404, no gateway, catalog unavailable, a foreign account 403, limits, `sendState` mapping, and existing views unchanged.
  - **Test:** `src/routes/api/messages/server.test.ts` (new).
  - **Command:** `bun x vitest run src/routes/api/messages/server.test.ts`

**Dependencies:** `T101 ∥ T102`, then `T101 → T103`, `T101 → T104`, then `(T102, T103, T104) → T106`.

## Server: send

- [ ] T107 **FR-06 / SC-06b.** In `src/lib/server/gateway-rpc.ts:200`, the socket `error` handler appends ` (request sent)` when `requestId` is set.
  - **Other consumer:** `src/routes/api/gateway/update/+server.ts:51` is the only other code that matches the marker; it answers `{ ok: true, accepted: true }` for `update.run`. No code changes there. Its behaviour changes in one case: a socket error after `update.run` was dispatched now answers accepted instead of an error, which is what its comment intends (a drop after dispatch is the gateway restarting). A socket error before dispatch still throws.
  - **Tests:** `src/lib/server/gateway-rpc.test.ts`; `src/routes/api/gateway/update/server.test.ts` gains the two socket-error cases (after dispatch → accepted, before dispatch → error).
  - **Command:** `bun x vitest run src/lib/server/gateway-rpc.test.ts src/routes/api/gateway/update/server.test.ts`
- [ ] T108 **FR-06.** `classifySendResult(errOrResult)` (new, in `src/server/services/whatsapp-send-classify.ts`): the seven-rule table of [contract 2](contracts/routes.md#classification).
  - **Test:** `src/server/services/whatsapp-send-classify.test.ts` (new), one case per rule plus an unparsable error.
  - **Command:** `bun x vitest run src/server/services/whatsapp-send-classify.test.ts`
- [ ] T109 **FR-06 / SC-06a, SC-06e.** Claim, re-claim and finalize statements in `src/server/services/whatsapp-send-ledger.ts` (new). It exports `bustMessageCaches` from `messages.service.ts`, and enqueues the brain corpus on `sent` only.
  - **Test:** `src/server/services/whatsapp-send-ledger.sql.integration.test.ts` (new, native):
    - a claim (`sender_id = account_id`, `is_bot = false`) is invisible to the dock list and thread, to `crm_contact_timeline`, and to the two readers that match on `sender_id`: the reminder outbound window (`reminders.service.ts:616-623`) and the reconfirm one (`reconfirm.service.ts:464-468`);
    - finalize `sent` and `unknown` become visible;
    - finalize `sent` for a chat with a CRM identity fires the update trigger, and the contact stats it rebuilds count the message;
    - `refused` stays invisible;
    - the repeat table, including a repeat that finalizes a `pending` of 60 s or older as `unknown` and a repeat with another account (409);
    - the re-claim race, and that a re-claim sets `occurred_at`;
    - the mismatch 409 data.
  - Registered in the manifest.
  - **Command:** `bun x vitest run --config vitest.qa-native-postgres.config.ts src/server/services/whatsapp-send-ledger.sql.integration.test.ts`
- [ ] T110 **FR-05, FR-06, FR-09 / SC-05, SC-06a–c, SC-09a–c.** `sendFromPage(ctx, body)` in `src/server/services/crm-send.service.ts`:
  - **Checks before the claim:**
    - gateway resolution (no gateway → 503, no row);
    - account usability (no fall-through);
    - recipient validation (leading `+`, 8 to 15 digits);
    - the plugin switch for `to`;
    - existing-thread lookup.
  - **Then:** claim, dispatch with `timeoutMs: 15000` and `idempotencyKey: clientId`, classify, finalize.
  - **Responses:** `account: { label, masked }`; no gateway text.
  - **Test:** `src/server/services/crm-send.service.test.ts`.
  - **Command:** `bun x vitest run src/server/services/crm-send.service.test.ts`
- [ ] T111 **FR-06 / SC-06d.** `POST /api/messages/send` routes bodies with `accountId` to `sendFromPage` with the new schema and status table. Bodies without it keep today's schema, function and 502 mapping.
  - **Test:** `src/routes/api/messages/send/server.test.ts` (new):
    - a pinned test that a dock-shaped body calls `sendConversationMessage` with today's arguments and writes no claim;
    - each new status code.
  - **Command:** `bun x vitest run src/routes/api/messages/send/server.test.ts`

**Dependencies:** `T107 → T108`, then `(T108, T109, T103, T104) → T110 → T111`.

## Client

- [ ] T112 **FR-08 / T-L1…T-L6.** `watchMessageChanges` gains optional `onStatus(live)` and `onRefreshError(err)`.
  - **Test:** `src/lib/realtime/message-refresh.test.ts` (new).
  - **Command:** `bun x vitest run src/lib/realtime/message-refresh.test.ts`
- [ ] T113 **FR-04, FR-07 / T-B1…T-B11, SC-04.** `src/lib/components/conversation/ConversationThread.svelte` and `ConversationThread.stories.svelte`, with the props in the [plan](plan.md#srclibcomponentsconversationconversationthreadsvelte-presentational). This commit covers presentation and bubble rendering only.
  - **Test:** `src/lib/components/conversation/ConversationThread.mounted.test.ts` (new): one case per bubble state and the account line.
  - **Command:** `bun x vitest run src/lib/components/conversation/ConversationThread.mounted.test.ts`
- [ ] T114 **FR-07.** Page send controller `src/routes/(app)/channels/whatsapp/send-controller.svelte.ts`:
  - client IDs are `crypto.randomUUID()`;
  - the 30 s browser timeout;
  - the transition table and precedence rule;
  - 3 s polling while a bubble is `pending` and under 60 s old;
  - a refetch of list and thread with `no-cache` when a send settles;
  - the page-local merge `thread-merge.ts` ([plan](plan.md#pagesvelte-owner-of-state)), which keeps any local bubble with no server row;
  - a scope change during a send.
  - **Tests:** `src/routes/(app)/channels/whatsapp/send-controller.test.ts` (new), one test per row T-B1…T-B11; `src/routes/(app)/channels/whatsapp/thread-merge.test.ts` (new): an `unconfirmed` bubble and a `sent` bubble with `recorded: false` survive a refetch.
  - **Command:** `bun x vitest run 'src/routes/(app)/channels/whatsapp/send-controller.test.ts' 'src/routes/(app)/channels/whatsapp/thread-merge.test.ts'`
- [ ] T115 **FR-01, FR-08, FR-09, FR-10 / SC-01e, SC-09b, SC-10a.**
  - **Files:** `src/routes/(app)/channels/whatsapp/+page.server.ts` and `+page.svelte`.
  - **Behaviour:** two panes, account filter, list with **Load more**, banner, New chat dialog, URL selection, empty states (no gateway, no accounts, no chats, catalog unavailable).
  - **Page story first.**
  - **Tests:**
    - `src/routes/(app)/channels/whatsapp/page.server.test.ts` (new): 404 when the plugin is off; no gateway.
    - `src/routes/(app)/channels/whatsapp/page.mounted.test.ts` (new): the FR-08 banner states; opening a thread issues only GET requests (SC-10a); New chat opens an existing thread; a number without `+` shows the international-form error and sends no request (SC-09a); the no-gateway empty state.
  - **Command:** `bun x vitest run 'src/routes/(app)/channels/whatsapp/page.server.test.ts' 'src/routes/(app)/channels/whatsapp/page.mounted.test.ts'`
- [ ] T116 **FR-01 / SC-01b.** `src/routes/(app)/channels/whatsapp/diagnostics/+page.server.ts` and `+page.svelte` (the iframe, through `loadPluginControlCenter('whatsapp', …)`, keeping the `ai` gate).
  - **Test:** `src/routes/(app)/channels/whatsapp/diagnostics/page.server.test.ts` (new), modelled on `src/routes/(app)/channels/[id]/page.server.test.ts`.
  - **Command:** `bun x vitest run 'src/routes/(app)/channels/whatsapp/diagnostics/page.server.test.ts'`
- [ ] T117 **FR-01 / SC-01c, SC-01d, SC-01f.** Entry points and registrations:
  - `channelHref(pluginId, ai, canChat)` with `canChat` required, its test, and all three call sites: `src/lib/components/channels/ChannelsNav.svelte:20` and `src/routes/(app)/channels/+page.svelte:16,76` (the card file);
  - the `ADMIN_ONLY_PAGES` exemption of exactly `/channels/whatsapp` in `src/lib/services/gateway/platform-admin-methods.ts:163`; diagnostics stays admin-only;
  - the dock's **Open WhatsApp** header link (`OmnichatDock.svelte:361`);
  - the `route-access-registry.ts` and `route-design-manifest.ts` entries;
  - `docs/artifacts/UI-ROUTE-CONTRACT.md`;
  - Paraglide messages.
  - **Tests:**
    - `src/lib/components/channels/channel-href.test.ts`, `src/lib/nav/modules-rbac.test.ts`, `src/lib/components/my-agent/OmnichatDock.mounted.test.ts` (the link shows for `crm:view`; sends unchanged);
    - `src/lib/services/gateway/admin-surfaces.test.ts`: `/channels/whatsapp` joins the “member pages next to them are never hidden” list; a new case with `PUBLIC_GATEWAY_BROWSER_SHARED_TOKEN=false` for a member who is not a platform admin asserts that `/channels/whatsapp` is offered and `/channels/whatsapp/diagnostics` is hidden (SC-01f).
  - **Command:** `bun x vitest run src/lib/components/channels/channel-href.test.ts src/lib/nav/modules-rbac.test.ts src/lib/components/my-agent/OmnichatDock.mounted.test.ts src/lib/services/gateway/admin-surfaces.test.ts`
  - Then run the full gate set from the [plan](plan.md#gates) and open the S1 PR with the template.

**Dependencies:** `T112 ∥ T113`, then `(T111, T113) → T114`, then `(T106, T112, T114) → T115`, then `T115 → T116 → T117`.

## Not in S1

SC tests for door follow-up `held`, the CRM timeline account, the connection limit and gateway idempotency belong to S2, S3 and S4 and get their own tasks.
