---
id: 2026-12-04-role-simulation-admission-one-read-amendment
title: Role simulation admission reads session and capabilities in one statement after the lock
stage: spec
status: review
pass: 1
verdict: pending
created: 2026-12-04
updated: 2026-12-04
repos: [minion_hub]
tags: [security, auth, test]
type: fix
relationship: extends
related: [112-role-simulation-sections]
---

# Spec 112 amendment: one role-simulation read after the lock instead of two

This amends [spec 112](112-role-simulation-sections/spec.md) (shipped 2026-11-09). It changes how many database round trips the per-request admission check makes. It does not change who may do what.

**Owner decision (2026-12-04, verbatim):** "Amend the role-simulation spec (112) so one read replaces two, lock kept, then build it? → Yes, spec PR first". This PR is the spec step only. No Hub code changes here.

**Human gates.** Spec 112 is tagged `security` and `auth`, and so is this amendment. Both gates stay human:

1. **Approval gate:** the owner approves this amendment before any Hub code is written.
2. **Merge gate:** a human merges the Hub PR that implements it. No agent merges it.

## 0. Product

Every authenticated Hub request, including pages, API calls and form actions, first runs the role-simulation admission check. When no simulation is active, which is the common case, most of that check's database time is spent on round trips, not on query work. This amendment removes one of the two reads the check makes after its lock. The lock, the error order and the per-request freshness of capabilities stay as they are.

## AS-IS

Source: Hub `origin/master` at `d5616b952` (2026-12-04). Line numbers below refer to that commit.

`appHandle` calls `admitRoleSimulation(event)` on every request (`src/hooks.server.ts:276`). In `src/server/services/role-simulation.service.ts`:

- `admitRoleSimulation` (`:278`) opens a READ COMMITTED transaction (`:287`) and calls `readSession` (`:288`).
- `readSession` (`:66`) takes the shared advisory lock `pg_advisory_xact_lock_shared` (`:67`) as its own statement. It then reads the `auth.sessions` row left-joined to `public.app_role_simulations`. It throws 401 when there is no live session (`:75`) and 401 when the stored profile differs (`:77`).
- When the request has an org and is not the Finish request (`orgId && !finishing`, `:328`), and no simulation snapshot was taken, admission calls `freshActorCapabilities` (`:333`). That function reads membership, org role policy, assigned roles and permission rules, and throws 403 when there is no active membership (`:103`).
- An org change updates `public.app_role_simulations` and audits it (`:290-314`). An active simulation reads `snapshot()` (`:321`), which is already one READ COMMITTED authority statement (`:114-116`).

With no simulation active, admission makes these database exchanges:

| Step | Exchanges |
|---|---|
| BEGIN | 1 |
| `pg_advisory_xact_lock_shared` | 2 |
| `readSession` | 2 |
| `freshActorCapabilities` | 2 |
| COMMIT | 1 |
| **Total** | **8** |

That is 8 of the 12 exchanges every authenticated request pays. The count comes from a `PROXY_LOG_SQL=1` capture of `/es/home` page data on the QA stack (Kip backend-performance report, 2026-12-04; console output, not archived). Each parameterized statement takes 2 exchanges because the Hub's postgres.js clients run with `prepare: false`, so every parameterized query sends Describe first.

Production confirms the path runs on every request: `pg_stat_statements` shows 80,533 calls each for the advisory lock and the session read (production read reported to Kip, 2026-12-04).

`loadRoleSimulationState` (`:345`) opens a second, read-only transaction with the same lock and session read on full page loads when no simulation is active (`src/routes/(app)/+layout.server.ts:98-103`).

## TO-BE

### Requirements

- **RS-A1:** Add one function to `role-simulation.service.ts` that returns, in one SELECT, the session row, the simulation row and the actor capability inputs that `freshActorCapabilities` reads today. Model it on `snapshot()`. The name used in the design notes is `readSessionAndCapabilities(tx, profileId, sessionId, orgId)`.
- **RS-A2:** Keep the advisory lock as its own statement, issued before the combined read, inside the same READ COMMITTED transaction. Under READ COMMITTED, a statement's snapshot starts when the statement starts. Folding the lock into the read would read data from before the lock wait.
- **RS-A3:** Use the combined read only in `admitRoleSimulation`, and only when all of these hold:
  - the request has an org and is not the Finish request (`orgId && !finishing`, as today);
  - no simulation is active (`role_key` is null);
  - the stored org is null or equals the request org.
- **RS-A4:** In every other case, keep today's path. If the combined read shows an active simulation or a different stored org, admission ignores the capability columns and continues exactly as today: the org-change UPDATE and audit (`:290-314`), the active-simulation `snapshot()` (`:321`), or no capability read when there is no org or the request is Finish.
- **RS-A5:** Leave `readSession` unchanged for `loadRoleSimulationState` (`:350`) and for the start path in `transitionRoleSimulation` (`:427`).

### Invariants

Each invariant is a requirement. The implementation must not weaken any of them.

- **INV-1 (lock wait):** A reader still waits behind an in-progress transition. The shared advisory lock is still taken before the session is read, and the read sees data committed by the transition it waited for.
- **INV-2 (revocation):** A revoked or expired session still returns 401. The combined read keeps the live-session conditions of `readSession` (`a.not_after is null or a.not_after > now()`, matching user id) and the profile-mismatch check (`:77`). A revoked session never looks like "no simulation".
- **INV-3 (error order):** 401 is checked before 403. No live session returns 401 even when the membership is also missing.
- **INV-4 (freshness):** Capabilities stay fresh per request. They are read from the database on every admitted request, with no cache, as `freshActorCapabilities` does today.
- **INV-5 (snapshot):** Session liveness, the simulation row and the capability inputs come from one READ COMMITTED statement snapshot taken after the lock.
- **INV-6 (other paths):** The start path, the org-change path and the active-simulation path behave and read as they do today.
- **INV-7 (scope):** Tenant isolation is unchanged. The combined read applies the same org and profile filters as `readSession` and `freshActorCapabilities`.

## DELTA

| ID | Transition | Proof |
|---|---|---|
| A1 | Admission with no active simulation: lock, `readSession`, `freshActorCapabilities` (3 statements after BEGIN) → lock, combined read (2 statements) | `PROXY_LOG_SQL=1` on the QA stack: `/es/home` page data shows 10 exchanges with no simulation active (was 12) |
| A2 | Lock wait, revocation and error order carried into the combined read | `role-simulation.sql.integration.test.ts` passes unchanged, including `reads the committed generation after waiting behind an in-progress transition lock` (`:429`) and `rejects a revoked formerly simulated session before absent-state detection with an unexpired signed token` (`:518`) |
| A3 | Start, org-change and active-simulation paths unchanged | `role-simulation-generation.test.ts` and `role-simulation-policy.test.ts` pass unchanged; the org-switch case in `role-simulation.sql.integration.test.ts` (`:172`) passes unchanged |

The three test files must pass without edits against the Hub test database. If a test has to change to pass, the change breaks an invariant, and the implementation stops for review.

## Verification (acceptance)

1. With `PROXY_LOG_SQL=1` on the QA stack, `/es/home` page data shows 10 exchanges with no simulation active.
2. `role-simulation.sql.integration.test.ts`, `role-simulation-generation.test.ts` and `role-simulation-policy.test.ts` pass unchanged against the Hub test database.

## Expected benefit (modeled, not measured)

- **Today:** 2 fewer exchanges per authenticated request. At about 14 ms per exchange from the current Vercel region to the database, that is about 28 ms per request, about 15% of the 194 ms floor measured on the QA stack with 12 ms of added latency. This applies to API calls and form actions as well as pages.
- **After the function region moves next to the database:** about 3–8 ms per request (hypothesis).

The region move shrinks this benefit. Most of the saving comes from distance, so once the functions run next to the database, the saving is small. The amendment is still correct then, but it is no longer a large win on its own.

## Rejected designs

- **Skip the transaction and lock when no simulation is active.** This breaks spec 112. Readers take the shared lock so that they wait behind a transition (`:67` against the exclusive lock at `:426`; test `:429`). Dropping the session check would let a revoked session look like "no simulation" (test `:518`).
- **Pipeline the lock and both reads without awaiting each one.** This would keep the statement order and save more exchanges. It depends on a postgres.js describe-first patch that is not qualified: it is untested through the Supavisor pooler in transaction mode, and the boolean-binding audit is not done. Revisit it only if that patch qualifies.

## Open question for the spec 112 owner

On full page loads with no simulation active, `(app)/+layout.server.ts:98-103` calls `loadRoleSimulationState`. That opens a second transaction with the same lock and session read, plus the role catalog through `snapshot()` (`role-simulation.service.ts:345-356`). Should that load reuse the row `admitRoleSimulation` already read? The saving is unmeasured. This amendment does not change it.

## Rollback

Revert the Hub commit that adds the combined read. No schema, data or migration change is involved.

## Out of scope

Hub code (a separate PR after approval), the postgres.js describe-first patch, the function region move, and `loadRoleSimulationState`.
