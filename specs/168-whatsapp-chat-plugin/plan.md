# Implementation plan: WhatsApp chat as the WhatsApp plugin

**Spec** [168](spec.md) · **Scope** S1–S7. S8–S11 follow proposal #1220 slices 7–10 and get their own specs.
**Build** `minion_hub` from a fresh `origin/master` branch for each slice, with the PR base `master`. S6 also needs `minion-ai` from `origin/DEV`, with the PR base `DEV`. Never commit to `master` or `DEV`.

## Technical context

- Hub: SvelteKit 2, Svelte 5, Bun. Reuse `defineModuleFacts`/`manifestFrom` (`src/lib/modules/sdk.ts`), `resolveOrgGatewayRpc`, `watchMessageChanges`, `listChannels`, `crm-send.service.ts` and its ledger write, and `lookupPlan` (export it; it is private today). Use no new tables. FR-12 counts existing `whatsapp_number_claims` rows. Use no new migration, unless the owner rejects the code-level default for FR-01.
- UI: shared primitives and semantic tokens only (`ui-design-governance`), Paraglide text, keyboard and focus for the two panes. Run Storybook or FigCraft preview first, per the owner rule for UI changes.
- Gateway (S6): one plugin-registered method in `extensions/whatsapp`, with a declared result schema and no socket reference held. Never run the full gateway suite.
- Data: no production database, gateway or WhatsApp. Use synthetic organisations, a mocked RPC and fake hints. Real application of anything happens at an owner-approved deploy.

## Constitution check

| Gate | How it applies |
| --- | --- |
| Spec before code | This spec, with pinned anchors, owner decisions and an FR mapping per task. |
| Slice-scoped PRs | Seven PRs. S3 waits for #838. The others branch from `master` when directed. |
| RBAC, i18n, lint (Principle IV) | FR-01 adds the RBAC map entry and localized text. Every Hub PR runs design, token, i18n, route-contract and type gates. |
| Security and data (Principle V) | S5 and S7 change production behaviour. The owner reviews both before merge. FR-11 and FR-12 are security checks with refusal tests. |

## Delivery order

S1 → S2 → (S3 after #838) · S4 after S1 · S5 after S2 · S6 after S1 · S7 any time. Each PR body states its production effect: S1 none, because the module defaults off; S5 and S7 change production, as the spec's Risks section says.
