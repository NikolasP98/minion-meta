# Implementation plan: POS offers card in a Hub module slot

**Spec** [163](spec.md) · **Scope** Slices 1 and 2, FR-01–03 and SC-1/SC-2
**Plan branch** `NikolasP98/spec-163-offers-plan` → meta `dev`
**Build** `minion_hub`, isolated feature branch from fetched `origin/master` for each slice; implementation PR base `master`

## Summary

Slice 1 ships one authorized, POS-owned offers card with an optional slot mount. Slice 2 hides that card on a committed module hint before a fresh contact recheck. Keep each in its own PR so slice 1 can ship without a publisher or live reconciliation. [Research](research.md) records the selected transaction and refresh boundaries.

## Technical context

- SvelteKit 2, Svelte 5, TypeScript and Bun at Hub commit `53960aa1d8a`. Reuse the label-free module facts and grid. A separate renderer map is imported only by the Svelte page/component layer. No dynamic chunks, new tokens or second slot.
- Existing Postgres/RLS and Supabase Realtime. Slice 1 uses an owned read-only repeatable-read snapshot with one pooled connection. Slice 2 adds one trigger migration. No new tables, queues or entitlement rules. See [state](data-model.md) and [interfaces](contracts/offers.md).
- No production data, including reads. Use a clean checkout without app env files, a scrubbed environment and synthetic orgs. SQL tests require an explicitly marked disposable local DB. Use focused Bun/Vitest. Never run full `bun run test` with the app `.env` present.
- Preserve the zero-error `bun run check` baseline. Run `bun run lint:design`, `bun run lint:tokens`, `bun run i18n:compile`, route-contract, keyboard/focus, and focused browser tests for touched UI. [Quickstart](quickstart.md) gives the gates.

## Constitution check

| Gate | Application before and after design |
| --- | --- |
| Spec before code, evidence and acceptance | Reviewed spec 163 supplies source anchors and two acceptance boundaries. Each task has a focused fixture and FR/SC mapping. |
| Slice-scoped delivery | Two implementation PRs against Hub `master`. Never commit to `master`. No early merge of slice 2 or dependency from slice 1. Other chats run guarded release work. Rebase or update a build branch only when told. |
| UI, route and auth | Use Hub `ui-design-governance`, shared primitives and semantic tokens. Preserve localized text. Update `docs/artifacts/UI-ROUTE-CONTRACT.md` for the moved API and retained page; prove auth, tenant/owner scope and effective simulation. |
| Security and data | Owner sees both unconditional slice 1 changes before merge. Owner also approves any real application of the slice 2 trigger migration as a deploy step. The build worker never does that. |

## Structure and delivery

1. **Slice 1:** label-free facts and client renderer, shared fresh gate, exact POS route exclusion from ambient transaction sharing, old endpoint removal and in-place card. `HUB_MODULE_SLOTS_PILOT` defaults off, selecting the direct mount. Both mounts enforce the new view gate and use the new endpoint. Qualify SC-1 and ship independently. No subscription or migration in this PR.
2. **Slice 2:** after slice 1 is approved and landed, branch from the approved Hub base when directed. Add trigger and contact-local subscriber, with a hint-first hide, stale-result fencing and authorized recheck. Keep fallback and unchanged focus behavior. Qualify SC-2; do not apply the migration outside a disposable fixture.

Key implementation paths are `src/lib/modules/`, `src/routes/(app)/crm/[contactId]/`, `src/routes/api/pos/contacts/[id]/next-offers/`, `src/hooks.server.ts`, `src/server/services/`, and, for slice 2 only, `supabase/migrations/`. Exact commit boundaries are in [tasks](tasks.md).

## Implementation PR description template

**Slice 1 · owner-visible behavior, independent of the switch**

- As decided on **9 December**, the offers card and API now require both CRM view and POS view for members. CRM-only viewers no longer see that card. Record the platform-admin, owner-scope and simulation fixtures. Finance-authorized invoice details are unchanged.
- The caller moves from `GET /api/crm/contacts/[id]/next-offers` to `GET /api/pos/contacts/[id]/next-offers`. The old route is removed in this release. Turning off the switch changes mounting only. A revert is the rollback for the permission or route change.
- Record exact head, focused results, one-connection real-hook proof and zero type errors. No production data used. Request owner review before merge.

**Slice 2 · database change and deployment**

- The PR adds a migration publishing `modules.changed` from `app_modules`. Authoring and testing use only a disposable local DB. Applying the migration to any real database is a separate owner-approved deployment step, not worker work.
- Record exact head, disposable DB receipt, two-tab timing/failure results, and what remains on legacy cached gates. Keep sale/stock writes unchanged.
