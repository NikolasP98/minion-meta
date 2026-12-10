# Implementation plan: WhatsApp chat in the WhatsApp plugin

**Spec**: [168](spec.md) · [data model](data-model.md) · [contracts](contracts/routes.md) · [tasks](tasks.md)
**Scope**: S1–S4. Afterwards, the remainder of proposal #1220 slice 7 (per-staff unread, assistant pause) and slices 8–10 get their own specs.
**Branches**:
- Hub: one branch per slice from a fresh `origin/master`, PR base `master`.
- Gateway (S4 only): one `minion-ai` branch from `origin/DEV`, PR base `DEV`.
- Never commit to `master` or `DEV`.

## Technical context

- **Hub stack:** SvelteKit 2, Svelte 5, Bun.
- **Reuse:**
  - target resolution: `resolveOrgGatewayRpc` / `resolveOrgChannelTarget`;
  - the account set: `readOrgChannelCatalog` and `isDevCopySlot`;
  - the never-`default` pattern: `sendReminderMessage`;
  - send and ledger: `crm-send.service.ts`, `SentNotRecordedError` and `toInsertValues`;
  - live refresh: `watchMessageChanges` (extended, not restated);
  - thread cache: `omnichat-thread-cache.ts` (`mergeServerThread`, `settleOptimisticMessage`);
  - helpers: `normalizeChannelUserId`, `maskPii`, `issueGatewayJwt`, the entitlement fallback policy of `orgAllowsForConfig`.
- **No new table, column, route family or RBAC key.** The one migration is the expand-only index in [data model](data-model.md#index).
- **UI:** shared primitives and semantic tokens only (`ui-design-governance`), Paraglide text, and keyboard and focus for the two panes. The Storybook (or FigCraft) preview comes first, per the owner rule for UI changes.
- **Gateway (S4):** edit `channels.send` in place, with no new method. Never run the full gateway suite.
- **Data:** no production database, gateway or WhatsApp. Tests use synthetic organisations, a mocked RPC, fake hints and the disposable Postgres lane. The production index is an owner-approved operator step.

## Registries and gates a new page touches (S1)

| Registry or gate | Change |
|---|---|
| `src/lib/routes/route-access-registry.ts` | `/channels/whatsapp` → `crm:view`; `/channels/whatsapp/diagnostics` → `channels:view` |
| `src/lib/routes/route-design-manifest.ts` | entries for both routes (archetype, as `/channels/[id]` at `:585-590`) |
| `docs/artifacts/UI-ROUTE-CONTRACT.md` | both routes |
| `src/lib/components/channels/channel-href.ts` and its test | `whatsapp` links to `/channels/whatsapp` regardless of `ai` |
| Paraglide `messages/*.json` | all new copy (EN and ES) |
| Storybook | `ConversationThread` states and the two-pane page |
| `scripts/qc/native-postgres-manifest.ts` | the scoped-read and claim SQL tests |

Each Hub PR runs:
- `bun run check` (zero errors);
- `bun run lint:design` and `bun run lint:tokens`;
- `bun run i18n:compile`;
- `bun run a11y`;
- focused `bun x vitest run <files>`;
- SQL: `bun x vitest run --config vitest.qa-native-postgres.config.ts <files>`, after the disposable preflight in [spec 163 quickstart](../163-hub-module-slots/quickstart.md).

Never run the full `bun run test` with an app `.env` present.

## Constitution check

| Gate | How it applies |
|---|---|
| Spec before code | This spec, with pinned anchors, owner decisions, acceptance lines and an FR tag per task. |
| Slice-scoped PRs | Five PRs: S1, S2, S3, S4-gateway and S4-hub. |
| RBAC, i18n, lint | Two route-access entries; no API RBAC change. Localized text; all gates above. |
| Security and data | S1 and S2 change what every organisation with the plugin sees. S3 changes linking for Base. S4 changes `channels.send` for every caller. The owner reviews each before merge (Kip asks). |

## Delivery order and what each merge does

| Merge | Depends on | A person sees | Undo |
|---|---|---|---|
| S1 Hub | the production index applied concurrently | Channels → WhatsApp: chats, reply, New chat, account line. The diagnostics iframe moves to `/channels/whatsapp/diagnostics`. | Revert the PR |
| S2 Hub | S1 | The CRM card and Home dock show the account line; WhatsApp replies without a known account ask or use the only one | Revert the PR |
| S3 Hub | none | “1 of 1 used” for Base; no second number on Base | Revert the PR |
| S4 gateway | S1 | No change; duplicate `channels.send` keys send once; JWT sends from another organisation's account are refused | Revert (merge order: gateway first, then Hub; revert Hub first) |
| S4 Hub | S4 gateway deployed | No change; person sends carry a JWT | Revert the PR |

## Implementation PR description template

```
Spec 168 · Slice <n> · FR-xx … · Tasks Txxx–Txxx
Production effect at merge: <one line from the table above>
Undo: <one line>
Gates on head <sha>: check · lint:design · lint:tokens · i18n:compile · a11y · focused vitest <files> · native-postgres <files>
Not verified: <list>
```
