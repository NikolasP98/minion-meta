---
id: 2026-12-05-hub-ci-build-once-cache-flake-list
title: "Hub CI: build the app once, cache installs, and list the tests that pass only on retry"
status: draft
created: 2026-12-05
updated: 2026-12-05
repos: [minion_hub]
tags: [infra, test]
effort: S
source: erp-books-icm-2026-12-05
---

# Hub CI: build once, cache installs, list the flakes

## Problem

Hub CI costs no money: `minion_hub` is public, so GitHub-hosted runner minutes are free. The cost is the wait before a pull request can merge.

Evidence, `gh api` on 2026-12-05 (report `kip/memory/erp-books-icm-2026-12-05/report.md`, row G1). Workflow anchors are `.github/workflows/ci.yml` at hub `master` `9f74c76a`.

- **Wait.** The median CI run takes 18.9 minutes (p90 25.6) over the 41 runs since 2026-12-03, about 62 runner-minutes per run, 17 runs a day.
- **Slowest job.** qa-stack has a median of 16.9 minutes, followed by critical-journeys at 15.3 and test at 11.7. Inside qa-stack, on three runs on 2026-12-04:
  - the page-conformance sweep takes 7.4–7.8 minutes;
  - `Build` takes 2.5–2.9 minutes, a second build of the app that `check-and-build` also builds;
  - native PostgreSQL fixtures take 1.9–2.3 minutes, and Supabase start takes 0.7.
- **The two builds differ.**
  - qa-stack builds with a QA `.env` that sets `PUBLIC_DEFAULT_ORG_SLUG=faces-sculptors` (`ci.yml:627-643`).
  - `check-and-build` sets `PUBLIC_DEFAULT_ORG_SLUG: ci` (`ci.yml:1049`).
  - SvelteKit bakes `PUBLIC_` values into the build, so one output cannot serve both jobs as they stand.
- **No install cache.** `bun install --frozen-lockfile` runs in 9 jobs, and none restores a dependency cache. The only caches are for Storybook and apt packages (`ci.yml:144`, `:1002`). Two Bun versions are pinned: 1.4.4 and 1.3.4.
- **Retries hide flakes.**
  - Unit tests run with `vitest run --retry=2` (`ci.yml:83`).
  - The JUnit report is uploaded only `if: failure()` (`ci.yml:86`).
  - So a test that fails once and passes on retry leaves no record.
- **Reruns.** Between 2026-11-20 and 2026-12-06, 12 runs were re-attempted by hand: 5 on master, 7 on feature branches.

## Proposed change

1. **Build once.** First check whether `check-and-build` needs `PUBLIC_DEFAULT_ORG_SLUG=ci` at all.
   - If it does not, build once with the QA env and pass the output to qa-stack as an artifact.
   - If it does, keep two builds and record why in `ci.yml`.

   Separately, split the page-conformance sweep into two parallel parts.
2. **Cache installs.** Restore Bun's install cache keyed on `bun.lock` and the Bun version in each job that runs `bun install`.
3. **List the flakes.** Keep `--retry=2`, but upload the test report on every result (`if: always()`), then list the tests that passed only on a retry.
   - First check whether vitest's JUnit reporter marks retried passes.
   - If it does not, add the JSON reporter, whose per-test results carry `retryCount`.

**Example.** For item 3, the unit-test step gains `--reporter=json --outputFile.json=test-results/unit-tests.json`. A short script prints each test with `retryCount > 0` and `state: pass`. The upload step changes from `if: failure()` to `if: always()`.

Left out on purpose: path-based skipping of the browser jobs. Only 16 of the last 80 merged hub pull requests were server-only. Skipping saves runner-minutes, which are free, and no wall time.

## Experiment, measure and baseline

Measure 20 runs before and 20 after each change, one change at a time.

| Change | Measure | Baseline | Expected (hypothesis) |
|---|---|---|---|
| 1. Build once + split sweep | qa-stack median wall time | 16.9 min | about 10–11 min; then `test` (11.7) becomes the slowest job |
| 1. Same | whole-run median | 18.9 min | falls only as far as the next-slowest job allows |
| 2. Install cache | `bun install` step time per job | not yet extracted per job | lower; measured, not promised |
| 3. Flake list | tests passing only on retry, per week | unknown (no record) | a named list; new information either way |

## Needs the owner's go-ahead

- Any change to `ci.yml`. Before a job is renamed, split or skipped, check the branch protection's required checks, so that a renamed job does not block merges.
- The choice between one build and two, if `check-and-build` turns out to need the `ci` slug.

No production access, drill or schema change is involved.

## Not covered

- The repo-wide compute and Bun-test plan: spec `2026-08-31-ci-compute-savings-bun-test-roadmap-spec`. It measures cost and runner choice; this proposal targets wait time on one repository and does not change runners.
- qa-stack failures from Docker container networking at Supabase start (report row G2). Classifying those failures by step is a separate read-only task.
- The gateway repository (private, about 2,100 hosted job-minutes in 30 days; bill not readable without a `user` token scope) and its daily-failing "Upstream Monitor" job.
- The past CI stability work (hub #752, #757, #758, #762, #764, merged). This proposal builds on it.
