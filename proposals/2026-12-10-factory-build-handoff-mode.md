---
id: 2026-12-10-factory-build-handoff-mode
title: Factory hands approved specs to live Orca workers instead of building in Docker
status: review
created: 2026-12-10
updated: 2026-12-10
repos: [minion-factory]
tags: [infra, logic, security]
effort: S
source: owner-decision-2026-12-10
---

# Factory hands approved specs to live Orca workers instead of building in Docker

## Problem

The owner, 10 Dec, on Kip's item "Agentic dev workflow on netcup": "Factory specs; live Orca workers on netcup build and review." Their goal: "I do need orca to follow the dev pipeline so that I can see everything happening live as if it were a bot session I can step into."

Today Factory builds every approved spec in a headless Docker container. The owner cannot open one and type into it. Those containers also hold a GitHub token that can write, and GitHub itself does not enforce a human merge gate (Netty's review of factory `baf3643`, 9 Dec, risks 2 and 4).

## AS-IS (observable, factory `baf3643`)

- When a spec is approved, a Docker dev run starts and a review run follows it. Approval happens in one of three ways: the sweep auto-approves it (`runner/src/lifecycle.ts` `specSweep`, which calls `queueDevForSpec`), a human posts `POST /lifecycle/spec/:id` with `status: approved` (`runner/src/index.ts`), or a spec run passes (the outbox `spec_promote` job calls `queueDevForSpecPinned`). All three go through `queueDevForSpecCore` in `runner/src/queue.ts`, which inserts a `runs` row of `kind = 'dev'`. The queue pump then starts the container.
- No route tells an outside builder which specs are ready, and no credential exists for reporting a build back.
- Automerge (`runner/src/automerge.ts` `sweep`) only looks at `runs` rows. A PR built outside Factory has no rule protecting it; it is safe only because no run row points at it.

## TO-BE (observable)

With `FACTORY_BUILD_MODE=handoff` set on the box:

1. An approved spec, approved any of the three ways, creates no dev run and no container. It gets a durable `ready_to_build` state.
2. `GET /builds/ready` lists those specs with what a builder needs: spec id, repo id and slug, the pinned `spec_sha` and `spec_commit_sha`, the spec, plan and tasks paths, the next slice, the risk tier and the tags.
3. `POST /builds/:specId/:specCommitSha` records that the spec was `claimed`, then `built` (with the PR URL) or `failed`. If the same claimant claims again, the call succeeds and changes nothing. A second claimant gets 409. After `failed`, the spec can be claimed again at the same commit, so a transient failure does not need a new spec commit. Each attempt is recorded as its own events.
4. A new scoped token, `FACTORY_BUILD_SECRET`, can call those two routes and no others.
5. Automerge never merges a PR that a handoff build reported.

Invariants (must NOT change):

- When the variable is unset, or set to `docker`, behavior is byte-for-byte today's.
- Intake, the 2-pass spec pipeline (Spec Kit, then independent review), ranking, release and the `FACTORY_DISPATCH_PAUSED` brake are untouched.
- `FACTORY_SECRET` never leaves the box. A builder never needs it.
- A human (the owner, or Kip on the owner's standing word) merges every handoff PR.

## DELTA

| Transition | Where | Proven by |
|---|---|---|
| Approved spec, handoff mode: record a `ready_to_build` lifecycle event instead of inserting a dev run | branch in `queueDevForSpecCore` after the existing approval, repo and manifest gates | `build-handoff.test.ts`: no dev run row, one ready event with the full payload, a second sweep adds nothing |
| Docker mode unchanged | same branch is never taken | `build-handoff.test.ts`: dev run queued, no handoff. The full runner suite still passes |
| Builder lists ready specs | `GET /builds/ready` | `build-handoff.test.ts` payload assertion; `index.test.ts` returns 200 |
| `ready_to_build` → `build_claimed` → `built` or `build_failed`; `build_failed` → `build_claimed` (retry) | `POST /builds/:specId/:specCommitSha`, append-only `lifecycle_events` (`claimed:N`, `built:N`/`failed:N` per attempt) | `build-handoff.test.ts`: same-claimant replay succeeds, a second claim gets 409 while claimed, `built` needs the current claimant and a PR in the spec's repo, a failed binding is re-claimable at the same commit, nothing changes after `built` |
| Scoped token reaches only the two routes | auth middleware, `BUILD_ROUTES` | `index.test.ts`: 14 other routes return 401; hook and unstick tokens cannot reach `/builds/ready` |
| Automerge skips handoff PRs | `isHandoffBuildPr` guard in `automerge.sweep` | `automerge.test.ts`: an eligible green run whose PR was reported `built` is not merged, and the test fails if the guard is removed |
| Unknown mode value refuses boot | `index.ts` startup check | `startup-secrets.test.ts` |
| Setting survives deploy | `deploy.sh` rewrites the whole `.env` and keeps both variables | `shellcheck` and `bash -n` in CI |

## Definition of done

- [ ] minion-factory PR [#204](https://github.com/NikolasP98/minion-factory/pull/204) merged to `dev` with CI green, all of the tests above included.
- [ ] Operator sets `FACTORY_BUILD_MODE=handoff` and a fresh `FACTORY_BUILD_SECRET` (`openssl rand -hex 32`) in `/opt/factory/.env`, then redeploys.
- [ ] After the next approval, `GET /builds/ready` with the build token lists the spec, and `GET /runs` shows no new `kind = 'dev'` run for it.
- [ ] Kip claims it, starts an Orca worker on netcup, and the owner can open that worker in Orca. The worker reports `built` with its PR URL, and the PR stays open until a human merges it.

## Out of scope

- Factory starting Orca sessions itself. Kip polls `/builds/ready` for now.
- Detached lineage runs (`FACTORY_LINEAGE_ORCHESTRATOR_V1`). In handoff mode these fail with "lineage dev run was not created" instead of starting Docker.
- Manual admin `POST /runs`, requeue and auto-fix runs. These stay Docker for now (Kip's review of #204). The factory README says so.
- The minion-base `/dispatch` page and per-person auth.

## Stage note

This proposal skips the separate spec stage on the owner's 10 Dec decision, because the change is one branch plus two routes. The AS-IS, TO-BE and DELTA above serve as the spec, and the human gates stay at approval and merge (tags include `security` and `infra`).
