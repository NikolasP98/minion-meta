---
id: 2026-12-05-mempalace-coderank-followups
title: "mempalace on CodeRankEmbed: open ends after the switch"
status: draft
created: 2026-12-05
updated: 2026-12-06
repos: [minion-meta]
effort: S
source: mempalace-coderank-rollout-2026-12-04
---

# mempalace on CodeRankEmbed: open ends after the switch

On 2026-12-06 the local mempalace palace (`~/.mempalace/palace`, used by Claude Code and Codex
through the CLI, the hooks and MCP) was switched from MiniLM to `nomic-ai/CodeRankEmbed`, served by
`mempalace-embed.service` on `127.0.0.1:18080` (see the `mempalace-memory` skill and
`~/.mempalace/ROLLBACK-coderank.md`). The switch works. This proposal is the ledger of what it left
open, so nothing below is lost. None of it blocks normal use.

## Measured on production (2026-12-06, 38-query set, real `search_memories` as the CLI calls it)

| | hit@5 | top-1 | MRR | code hit@5 | docs hit@5 | prose hit@5 | held-out hit@5 | median search |
|---|---|---|---|---|---|---|---|---|
| MiniLM, 0.6/0.4 (production 2026-12-04) | 0.63 | 0.53 | 0.600 | 0.50 | 0.78 | 0.78 | 0.53 | 2.33 s |
| CodeRank, 0.9/0.1 (production 2026-12-06) | **0.76** | 0.47 | 0.573 | **0.75** | 0.67 | 0.89 | **0.82** | **0.58 s** |
| scratch palace (34k rows), for reference | 0.74 → 0.89 | | | 0.70 → 0.95 | 0.78 → 0.78 | 0.78 → 0.89 | 0.71 → 0.88 | |

Production gains less than the 34k-row scratch palace (both before and after are lower with 306k rows competing), but the direction holds. Seven queries entered the top 5 (both example questions among them: "hidden envelope" none → rank 4, "stop two runs" none → rank 2). Four fell out: G3 `normalizeControlUiBasePath` (rank 1 → not in the top 50), S5 `convertEntryRates` (4 → 12), D3 (an exact sentence from a doc), V2 (a prose paraphrase). Three of the four are exact strings, which the 0.1 BM25 share weakens; top-1 and MRR dropped slightly.

### Weight and candidate-strategy sweep (production, 2026-12-06 10:42–11:13)

These are the same 38 queries through the same `search_memories` path on the live CodeRank palace. The weights were set only through `MEMPALACE_HYBRID_VECTOR_WEIGHT` / `MEMPALACE_HYBRID_BM25_WEIGHT`, and the `config.json` sha256 was the same before and after. Each setting was run twice: both runs agreed on every query's rank, and 0.9/0.1 reproduced the 10:34 baseline exactly. Agreement shows that search on one built index is repeatable. It says nothing about how much results move between two builds (item 7). A cell shows the query's rank in the top 50, and "—" means it was not in the top 50.

| setting | hit@5 | top-1 | MRR | code | docs | held-out | median search | G3 | S5 | D3 | V2 | G4 | P1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector 0.9/0.1 (live) | 0.76 | 0.47 | 0.573 | 0.75 | 0.67 | 0.82 | 0.66 s | — | 12 | — | — | 4 | 2 |
| vector 0.8/0.2 | 0.76 | 0.50 | 0.583 | 0.75 | 0.67 | 0.82 | 0.58 s | — | 9 | — | — | 3 | 8 |
| vector 0.75/0.25 | 0.74 | 0.47 | 0.575 | 0.70 | 0.67 | 0.76 | 0.59 s | — | 9 | — | — | 7 | 13 |
| vector 0.6/0.4 | 0.68 | 0.45 | 0.555 | 0.60 | 0.67 | 0.71 | 0.58 s | — | 9 | — | — | 24 | 50 |
| union 0.9/0.1 | 0.76 | 0.50 | 0.586 | 0.75 | 0.67 | 0.82 | 5.28 s | — | 12 | — | — | 4 | 1 |
| union 0.75/0.25 | **0.79** | 0.50 | **0.612** | 0.75 | 0.67 | **0.88** | 5.35 s | 8 | 9 | — | **1** | 3 | 7 |

Weights alone do not bring back the exact-name losses: G3 and D3 stay out of the top 50 at every vector setting. Lowering the vector weight costs paraphrase hits (P1, G4). Only `union` at 0.75/0.25 brings V2 back to rank 1 and G3 back to rank 8, but each search is about 9× slower and P1 leaves the top 5 (2 → 7). `union` is a per-call option only: the MCP `candidate_strategy` parameter and the `STRATEGY union` query keyword. mempalace has no config default for it, so making it the default for the CLI and the hooks needs a patch or a wrapper.

## AS-IS

0. **Exact identifiers and sentences rank worse than under MiniLM** (table above). Workaround in
   the skill: `rg` for exact strings. The scratch evaluation measured CodeRank 0.75/0.25 with the
   `union` candidate strategy at top-1 0.68 / hit@5 0.89, at about 1.3 s per search.
1. **A hung embedding server stalls every caller for 120 s.** `mempalace-embed.service` has
   `Restart=always`, which covers a crash only. mempalace's `OpenAICompatEmbeddingFunction` waits
   `_EF_API_TIMEOUT` = 120 s per request (not configurable). Measured 2026-12-04 with a server that
   accepts connections and never answers: an interactive `mempalace search` waited 122 s before
   failing; a hook mine failed after 120 s (inside the hook's 300 s limit). Anchor:
   `~/.mempalace/embed/serve_st.py` `TODO(handoff)`.
2. **The palace does not record which openai-compat model made its vectors.**
   `mempalace_embedder.json` holds only `openai-compat`, so another model behind the same URL would
   be accepted and its vectors mixed in silently (mempalace's own docstring calls this follow-up D).
   Today the server refuses any request whose `model` is not `nomic-ai/CodeRankEmbed@3c4b6080`.
3. **No query prefix.** CodeRankEmbed was trained with a query prefix. The 2026-12-02 evaluation
   measured about +0.02 MRR from it, but mempalace's openai-compat path sends the same text for
   queries and documents, so it cannot be used without a patch.
4. **No rerank stage.** The same evaluation found a cross-encoder (bge-reranker-v2-m3, top 50) the
   biggest single lever: held-out MRR 0.604 (CodeRank at 0.9/0.1) → 0.688. mempalace has no rerank
   hook, so it would need a search wrapper.
5. **Spanish questions about code fail.** The one Spanish code query in the 38-query set fails for
   every model tested, including multilingual bge-m3. Spanish prose queries work.
6. **Transcripts compacted while the hooks are paused are not mined.** The PreCompact hook skips
   when `hook_state/palace_unhealthy` is set, and the staged copy is removed. During the switch's
   final step (hooks paused about 30 min) any compaction lost its transcript ingest.
7. **Search results differ slightly between two builds of the same data.** Three palaces loaded
   from the same vectors returned a different top-5 on 2 of 10 queries (one candidate in or out):
   Chroma builds its HNSW graph non-deterministically. Not a defect of the switch; it matters only
   when comparing two builds result by result.
8. **Build and evaluation artefacts await the owner's cleanup decision.** Retain the MiniLM rollback
   palace and snapshots listed in `ROLLBACK-coderank.md`, the vector cache
   `~/.mempalace/coderank-vectors.db` (about 1 GB), the partial palace
   `palace.coderank-partial-20261205`, and the 12 GB evaluation data in `~/.cache/claude-tmp/emb-eval`.
   The 2026-12-19 rollback review date does not authorize deletion.

## TO-BE

0. Exact identifiers found again without losing the paraphrase gains: re-run the 38 queries on
   production with 0.75/0.25 and with `union`, adopt a change only if hit@5 stays ≥ 0.76 and G3/S5
   come back.
   Measured 2026-12-06 (sweep table above): no vector-only setting qualifies; `union` 0.75/0.25
   reaches hit@5 0.79 but G3 only comes back to 8 and S5 to 9, at about 5 s per search. The owner decides.
1. A hung server fails fast: the unit's watchdog (`sd_notify` + `WatchdogSec`, or a health-check
   timer that restarts it) bounds a stall to well under 120 s.
2. A model change behind the URL is detected by mempalace itself (upstream: record
   `openai-compat:<model>` in the identity), not only by our server.
3. / 4. Decided by measurement on the production palace: query prefix and/or a rerank wrapper,
   each adopted only if the 38-query proof improves.
5. If Spanish code questions matter, re-test bge-m3 or a translate-then-search step.
6. A paused PreCompact keeps its staged transcript and mines it after resume.
8. Keep all listed artefacts until Kip relays the owner's cleanup decision. If the owner authorizes
   cleanup, delete only the paths covered by that decision.

Invariants: production stays on one model per palace; any rebuild happens on a copy and is
swapped in only when verified (the `mempalace-coderank-build` pattern).

## DELTA

| # | Change | Proof |
|---|---|---|
| 0 | `hybrid_rank_*` weights / candidate strategy | 38-query score on production, G3 and S5 back in the top 5 |
| 1 | watchdog on `mempalace-embed.service` | stop the server's answers (SIGSTOP), measure time to restart and to a failed search |
| 2 | upstream issue/PR to mempalace | a changed `embedding_api_model` is refused on open |
| 3–4 | wrapper experiment | 38-query score on production before/after |
| 6 | PreCompact: keep the stage copy while paused | compact during a pause, see it mined after resume |
| 8 | manually remove only the owner-approved paths | Kip's relayed decision, `du` before/after, rollback file updated |

## Out of scope

Changing the embedding model again; the hook time-limit cooldown (fixed directly on 2026-12-06, owner:
"Yes, fix it after the switch").
