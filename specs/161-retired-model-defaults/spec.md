---
status: implementing
verdict: approved
created: 2026-12-06
updated: 2026-12-06
repos: [minion_hub, minion]
tags: [crm, logic, ui]
---

# Hotfix spec: replace the retired default model (google/gemini-2.5-flash)

**Hub branch**: `fix/retired-gemini-default`, PR base `master`. **Gateway branch**: `fix/retired-gemini-alias`, PR base `DEV`.

**Status**: approved by the owner. Owner (2026-12-06, on the work item, verbatim): "gemini-3.5-flash-lite (same price)". `google/gemini-3.5-flash-lite` was on OpenRouter's public list (`GET /api/v1/models`) on 2026-12-06 at $0.30 in and $2.50 out per million tokens, the same price as the retired model.

**Compressed cycle (AGENTS.md §"Spec-driven workflow": "A hotfix may compress the cycle but still produces a `spec.md` naming what it bypassed and why")**: this file is the whole Spec Kit record. Bypassed: `/speckit-clarify`, `/speckit-plan`, `/speckit-tasks`, `/speckit-analyze` and a board stub. Why: production AI features are failing now; the change is a model id, a price row, a schema tightening and three error messages, with no stored-data, schema, permission or API-shape change beyond one added response field; the owner settled the only choice.

## 0. Product

Staff who press "Analyze" on a contact's funnel, "AI review" in CRM hygiene, "Find matches" on an AI tag or "Draft from conversations" on an FAQ door get an answer again. When the AI provider fails, they see an error instead of a button that does nothing or a false "applied to 0 of N".

## AS-IS (hub `origin/master` 3ffa0557, gateway `origin/DEV` 798d2f7c9, read 2026-12-06)

| Fact | Anchor / evidence |
|---|---|
| OpenRouter no longer serves `google/gemini-2.5-flash`; it is absent from `/api/v1/models`. Also absent: `google/gemini-2.0-flash-001`, `moonshotai/kimi-k2`, `moonshotai/kimi-k2-thinking`. | Public list fetched 2026-12-06; impact report `kip/memory/relationship-confidence-2026-12-04/impact-gemini-2.5-flash-2026-12-05.md` |
| Nine hub paths default to it, each with its own copy of the id; Vercel production sets no override for them. | `src/routes/api/crm/cleanup/review/+server.ts:19`, `…/contacts/[id]/funnel/analyze/+server.ts:27`, `…/tags/[id]/evaluate/+server.ts:18`, `src/server/services/{crm-conversation-analysis.service.ts:46, crm-journey.service.ts:43, crm-relationship-inference.service.ts:57, crm-similarity.service.ts:35, doors-faq-draft.service.ts:108, reminder-compose.ts:14}` |
| Funnel analyze and hygiene review: on a failed call the UI does `if (!res.ok) return;`, so the button does nothing. | `CrmFunnel.svelte:77`, `CrmHygiene.svelte:191` |
| Tag evaluate swallows a failed batch (`catch { continue; }`), returns 200 and the UI says "applied 0 of N". | `tags/[id]/evaluate/+server.ts:84` |
| The price table has no `gemini-3.5-flash-lite` row; its longest-prefix match would bill it as `gemini-3.5-flash` ($1.50/$9.00). | `src/lib/utils/model-pricing.ts` |
| Gateway: alias `gemini` and a catalog row name the retired model; the issue-classifier and merge-readiness drones fall back to it; aliases `gemini-flash`, `kimi`, `kimi-thinking` name retired models. Onboarding registers one alias per model ref, first wins. | `src/agents/models/openrouter-models.ts:111,175-186`, `src/drones/pipeline.ts:167,386`, `src/cli/commands/onboard/onboard-auth.config-core.ts:156-163` |

## TO-BE

1. Hub: one constant `DEFAULT_AI_MODEL = 'google/gemini-3.5-flash-lite'` (`src/server/default-ai-model.ts`); the nine paths fall back to it after their existing env overrides, in the same order.
2. `model-pricing.ts` has a `gemini-3.5-flash-lite` row ($0.30/$2.50). The `gemini-2.5-flash` row stays for usage rows already recorded.
3. Funnel analyze asks for `stage` as an enum and requires `confidence` and `reason` (see the per-feature table: with optional fields the new model garbled `stage` in 2 of 5 calls).
4. Funnel analyze and hygiene review show the error toast on a failed call (403: the role message; plan-gated 403: unchanged, silent).
5. Tag evaluate counts the contacts of a failed batch as `failed`, not evaluated; answers 502 when every batch fails; the settings page shows "Applied to X of Y; Z could not be evaluated" in the warning colour or the AI error in the error colour, both announced (`role="alert"`); a clean run keeps the success colour (`role="status"`).
6. Gateway: `gemini` alias, its catalog row and both drone fallbacks use `google/gemini-3.5-flash-lite`. The dead catalog rows go. `gemini-flash`, `kimi`, `kimi-thinking` are removed: their nearest served models (`gemini-2.5-flash-lite`, `kimi-k2.5`) already carry the aliases `gemini-lite` and `kimi-turbo`, and onboarding keeps only one alias per model.
7. Invariant: no production data and no production chat text goes to any model during this work; probes use synthetic input only.

## Answer limits per feature (synthetic input, real prompt builders and parameters)

Each feature's real code path was called against `google/gemini-3.5-flash-lite` with every database seam mocked and synthetic Spanish input. "Cut off" = the provider reported an incomplete answer. "Before" ran with only the model swapped; "after" ran on the PR commit. Reasoning tokens were 0 on every call: the model does not reason by default through this provider path, so no limit had to change.

| Feature | Calls | Cut off | Parsed (before) | Fix | Parsed (after) |
|---|---|---|---|---|---|
| Funnel analyze | 5 / 15 / 5 | 0 | 3 / 5 (`stage` garbled, e.g. "opportunityjson") | enum `stage`, required `confidence`/`reason` | 15 / 15, then 5 / 5 on the PR commit |
| Hygiene AI review | 5 | 0 | 5 / 5 | none | 5 / 5 |
| Tag evaluate (2 batches each) | 6 | 0 | 3 / 3 runs | none | 3 / 3 runs |
| FAQ draft | 5 | 0 | 5 / 5 | none | 5 / 5 |
| Reminder compose | 5 | 0 | 5 / 5 | none | 5 / 5 |
| Journey | 5 | 0 | 5 / 5 | none | 5 / 5 |
| Similar wins | 5 | 0 | 5 / 5 (corpus path) | none | 5 / 5 |
| Conversation analysis tick | 5 | 0 | 5 / 5 | none | 5 / 5 |
| Relationship tick (`maxOutputTokens` 256) | 10 | 0 | 10 / 10, max 47 output tokens | none | 10 / 10 |

## DELTA

| Transition | Proof |
|---|---|
| Nine paths use the constant, no copied ids | hub `src/server/default-ai-model.test.ts` |
| Default model priced at its own row | hub `default-ai-model.test.ts`, `ai-usage.test.ts` "prices the default model at its real rate" (fails on the old table: $9.00) |
| Failed tag batches reported, 502 when all fail | hub `src/routes/api/crm/tags/[id]/evaluate/evaluate.server.test.ts` |
| Error toasts and tag message | Storybook `Components/AI/CRM AI failures`, built from the PR commit (hub `e28f015c`): real mouse clicks for funnel and tags, keyboard only (Tab, Enter) for hygiene |
| Gateway aliases and drone fallbacks point at catalog rows, one alias per model | gateway `src/agents/models/openrouter-models.test.ts` |

**Out of scope:** the gateway host's stored agent configs (onboarding copies aliases into each config, so a config written earlier still maps `gemini` to the retired id until it is edited; not checked, no production access); journey, similarity, reminder and tick fallbacks that stay silent by design; `anthropic/claude-sonnet-5` and `gemini-2.5-flash-lite` defaults elsewhere (still served); a live model-availability check in CI.

**Verification:** the PRs' CI, the probe above, the Storybook check.
