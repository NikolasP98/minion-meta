---
id: 2026-12-04-gateway-delete-semantic-answer-cache
title: "Gateway: delete the dormant semantic answer cache"
status: draft
created: 2026-12-04
updated: 2026-12-04
repos: [minion]
tags: [security, hygiene]
effort: S
source: agent-journalclub-research-2026-12-04
---

# Gateway: delete the dormant semantic answer cache

The gateway contains a reply cache that is switched off. If someone switched it on, it would
give one conversation another conversation's answer, without running the model or any tool.
Delete it.

The owner chose this on 4 Dec 2026: "Turn the top three (delete the cache, real write
confirmation, mark untrusted text) into minion-meta proposals? → Yes, all three". This file is
the first of the three. The research behind it is the JournalClub improvements report
(Improvement 3), reviewed in two EGM rounds.

Code anchors are at gateway (`NikolasP98/minion-ai`) `origin/DEV`
`3ff1e1d80f233534db05f0eaacfd73db9d230234`. The research read `2a9d46f5`. None of the files
named here changed between the two commits.

## AS-IS

`src/agents/pi-embedded-runner/semantic-cache.ts` stores final replies in Qdrant and serves them
back to similar prompts.

- **One shared collection.** All replies go to the collection `llm_cache` (`:20`).
- **The key is the prompt alone.** An entry is the embedding of `params.prompt` and its reply
  (`set`, `:127-140`). The payload is `{response, query, created_at, expires_at}` (`:139`). It
  holds no org, agent, person or conversation.
- **Lookup has no filter.** `search` (`:171-178`) returns the nearest point. `get` (`:104-120`)
  returns it when cosine similarity is at least 0.92 (`:21`).
- **Expiry is never checked.** `expires_at` is written (`:134`); the TTL comment says it is
  "informational" (`:55`). Entries leave only when the store passes 10,000 entries, oldest
  `created_at` first (`:22`, `:212-219`).
- **A hit skips the model.** `runEmbeddedPiAgent` checks the cache before the first attempt
  (`run.ts:487-507`). A hit returns `payloads: [{ text: cachedResponse }]` at once. No model
  call, no tool call, no permission check runs.
- **A miss stores the reply.** After a successful run the first text payload is stored, fire
  and forget (`run.ts:1257-1272`).
- **It is off today.** Both switches must be on: `process.env.SEMANTIC_CACHE_ENABLED`
  (`semantic-cache.ts:250-253`) and `agents.defaults.semanticCacheEnabled` (`run.ts:488-490`).
  The config type declares the key (`config/types.agent-defaults.ts:313-318`). The strict zod
  schema has no such key (`config/zod-schema.agent-defaults.ts:170`, `.strict()`), so a config
  that passes validation cannot turn it on. No file in the gateway repository sets
  `SEMANTIC_CACHE_ENABLED`; `git grep` finds the name only in the module and in the
  `types.agent-defaults.ts` doc comment.

Not checked: production environment variables, and whether every config load runs the zod
validation. Both stay unverified because production checks were out of scope for the research.

### Why this is a defect even while off

The harm is a hypothesis drawn from the code above. No source measured it in MINION.

With both switches on, the cache would do this:

1. In conversation A, a staff member asks the agent to cancel an appointment. They answer
   "sí, confírmalo". The agent cancels through `booking_cancel` and replies "Listo, cancelé la
   cita". The run stores `"sí, confírmalo" → "Listo, cancelé la cita"`.
2. In conversation B, a different person in a different org types "sí, confírmalo".
3. The prompt embeds close to step 1's prompt, so `get` returns A's reply. Conversation B is
   told a cancellation happened. No tool ran.

The key ignores conversation history, so even a cache scoped to one person would mix up short
replies such as "sí" across that person's own conversations.

## TO-BE

- The gateway has no reply cache. Every run reaches the model.
- `agents.defaults.semanticCacheEnabled` and `SEMANTIC_CACHE_ENABLED` do not exist anywhere in
  the gateway source, tests or docs.
- **Invariants that must not change:** every other path in `runEmbeddedPiAgent` behaves as
  today, including overflow compaction, transport retry, the session row written per run, and
  the reply payloads. Provider-side prompt caching is untouched.

## DELTA

| # | Transition | Test that proves it |
|---|---|---|
| D1 | `semantic-cache.ts` and `semantic-cache.test.ts` are deleted | `git grep -n "semantic-cache" -- src` returns nothing |
| D2 | `run.ts` no longer imports the module, keeps no singleton, and has no lookup or store block | `pnpm tsgo` passes; the CI test subset passes unchanged in count except for the removed cases |
| D3 | `semanticCacheEnabled` leaves `AgentDefaultsConfig` | `git grep -n -E "semanticCacheEnabled|SEMANTIC_CACHE_ENABLED|CACHE_SIMILARITY_THRESHOLD"` returns nothing |
| D4 | The three runner tests stop mocking the module | Those tests pass with the mocks removed |

## Out of scope

- Adding any replacement cache, scoped or not.
- Provider-side prompt caching settings.
- Removing the Qdrant client or Qdrant service. The module talks to Qdrant through `fetch` and
  imports only its logger (`semantic-cache.ts:14`), so no dependency leaves `package.json`.
- Checking or changing production environment variables. If the owner wants confirmation that
  production never set `SEMANTIC_CACHE_ENABLED`, that is a separate read-only check.

## Definition of done

- D1 to D4 hold on the gateway PR branch.
- `pnpm tsgo` exits 0. `pnpm check` exits 0.
- `pnpm vitest run test/ci/` passes. The full `pnpm test` suite is not run on a workstation; it
  crashes the machine (memory note `gw-no-full-test-suite`). CI runs the configured lanes.
- The three named runner test files pass on their own:
  `pnpm vitest run src/agents/pi-embedded-runner/run.overflow-compaction.test.ts src/agents/pi-embedded-runner/run.transport-retry.test.ts src/agents/pi-embedded-runner/run/attempt.current-output.test.ts`.
- The PR body names this proposal and lists the grep results.

## Technical plan

Delete the module and every reference. Nothing replaces it.

The deletion touches one runtime file (`run.ts`), one type file, two deleted files and three test
files. The lookup and store blocks are self-contained `if` blocks; removing them leaves the
surrounding control flow as it is.

## Alternatives

- **Scope the cache by org, agent, person and conversation, and check `expires_at`.** Rejected.
  The key would still be the latest prompt alone, so short replies collide within one
  conversation's history ("sí" after two different previews). A correct key needs the
  conversation state, at which point it is no longer a similarity cache.
- **Refuse to start when the flag is set.** Rejected. It keeps dead code that a later change can
  revive, and it changes no behavior today because the strict schema already blocks the key.
- **Leave it as it is.** Rejected. The path is one config-schema change away from serving
  cross-tenant replies, and nothing uses it.

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Someone relies on the cache in an environment the research did not see | The strict schema rejects the key, so no validated config can enable it today. The PR body asks the owner to confirm before merge |
| A test depends on the mocked module in a way the plan missed | The plan lists every reference `git grep` finds at `3ff1e1d8`. The implementer re-runs the grep on the branch head |
| A lost cost saving | None is in use. Provider prompt caching is the place for savings if they are ever wanted |

## Evidence

**Code.** All anchors above, at gateway `3ff1e1d8`.

**Book advice, not experiments.** These support the general rule that a cached copy needs a
validity rule. They do not measure this cache.

- Sam Newman, *Building Microservices*, 2nd ed., ch. 13 (`OEBPS/ch13.html`), citation
  `08d95dc3-5684-4c28-af54-fdae5dba2bd8:b5de62e56196:9f5632fe711e0fba6cc5ce7055d7db51`: TTL is
  "one of the simplest mechanisms to use for cache invalidation".
- Ian Gorton, *Foundations of Scalable Systems*, ch. 6 (`OEBPS/ch06.html`), citation
  `63e90ae8-10b3-4c1a-90ec-e52de89a08d3:a4ce182b5e8e:dea5dfe9ed2c60b5e59b59af6ea2fefd`:
  freshness windows, then revalidation with the origin.

**JournalClub commentary only.** The paper text is not in the library index. "Analysis of
Similarity Caching on General Cache Networks", DOI 10.1109/ACCESS.2024.3489620:

- `journalclub:episode:688583d596f936d54f02a563:journalclub_commentary:e37374650c01:3b812a55d237641ff6354360c06af8e8`:
  a similarity hit means the cache found content that is "close to what the user is requesting,
  but not exactly it".
- `journalclub:episode:688583d596f936d54f02a563:journalclub_commentary:e37374650c01:0eb739b8246e3f250d0c477643ae2171`:
  the threshold decides how far a hit may be from the request.

**Demonstrated versus hypothesis.** The cache's behavior is read from code. The harm (a reply
crossing conversations, a write claimed that never ran) is a hypothesis, because the cache has
never been switched on in any environment the research could see.

**Review.** The research's EGM run (2 rounds, 11 reviewer runs, 4 Dec 2026) changed this item
from "keep off or scope" to "delete". All five reviewers who read it agreed. Stage 9 marked the
plan ready apart from the test-file list, which the Detailed Implementation Plan below
includes. This proposal was not part of the third EGM round, which covered proposals 2 and 3
only.

## Overlapping work

Read in full on 4 Dec 2026. None of them touches the files this proposal deletes or edits.

- Hub draft #698 (house rules H5, write inventory): hub test and data only. No conflict.
- Gateway #380 and #381 (spec 117 slices 3 and 4): `server-methods.ts`, `server-broadcast.ts`,
  `sessions.ts`, `session-owner.ts`. No conflict.
- Hub #678 and #679 (spec 117 slices 1 and 2): hub JWT and chat-history routes. No conflict.
- Meta #954 (spec 111 transcript guardrails): docs and specs only. No conflict. Its FR-001 says
  protected output must tell uncertain outcomes from successful effects "before any unsupported
  receipt is shown or spoken"; a cached "Listo, cancelé" is such a receipt.
- `proposals/2026-11-06-agent-transcript-evals-and-runtime-improvements.md`: "Require success
  receipts before completion claims." A cache hit is a completion claim with no receipt. No
  conflict.

## Detailed Implementation Plan

Gateway repository `minion-ai`, branch from `DEV`, PR base `DEV`. Paths are relative to the
gateway root.

| Action | File | Change |
|---|---|---|
| Delete | `src/agents/pi-embedded-runner/semantic-cache.ts` | Whole file |
| Delete | `src/agents/pi-embedded-runner/semantic-cache.test.ts` | Whole file |
| Modify | `src/agents/pi-embedded-runner/run.ts` | Remove the import at `:80-84`, the singleton and `getSemanticCache` at `:92-101`, the lookup block at `:487-507`, and the store block at `:1257-1272` |
| Modify | `src/config/types.agent-defaults.ts` | Remove `semanticCacheEnabled` and its doc comment at `:313-318` |
| Modify | `src/agents/pi-embedded-runner/run.overflow-compaction.test.ts` | Remove the import at `:15`, the `vi.mock` at `:62-68`, and the case "creates no row for a semantic-cache hit" at `:152-162` |
| Modify | `src/agents/pi-embedded-runner/run.transport-retry.test.ts` | Remove the `vi.mock` at `:194-197` |
| Modify | `src/agents/pi-embedded-runner/run/attempt.current-output.test.ts` | Remove the `vi.mock` at `:137-140` and the `semanticCacheEnabled: false` key at `:382` |

Steps:

1. Make the edits in the table.
2. Run `git grep -n -i -E "semantic-cache|semanticCache|SEMANTIC_CACHE|CACHE_SIMILARITY|llm_cache"`.
   Expect no output.
3. Run `pnpm tsgo`, then `pnpm check`.
4. Run the three test files named in the Definition of done, then `pnpm vitest run test/ci/`.
5. Open the PR against `DEV` with the grep output and gate results in the body.

Rollback: revert the PR. Nothing persists outside the code; the Qdrant collection, if one exists
anywhere, is left untouched.
