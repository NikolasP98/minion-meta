# Faster releases and paired Protopi DEV

**Feature**: 170  
**Created**: 2026-12-12  
**Status**: Draft, pending independent review and owner approval  
**Source**: Owner request, item 136

## AS-IS

Gateway DEV publishes arm64 and amd64 through GitHub Actions and GHCR. Protopi takes the exact
image selected by the workflow and runs it via host-owned Compose. Its release job uses a
gateway-only protocol check against a mutable shared-package tag. Hub Vercel builds, alias
assignment, and the gateway deployment have separate owners. See the
[baseline](baseline.md) for exact revisions, phase boundaries, and runtime observations.

Hub already supports a seeded loopback Supabase stack, a synthetic gateway, and a gateway
channel picker. Gateway channel drives host selection inside the active org. It cannot
identify which database the current Hub deployment uses. Hub Vercel previews skip
`db:migrate`. A preview using the PRD database can require a schema that has yet to land.
See [research](research.md) for the current migration runner, QA stack, and compatibility seams.

## TO-BE

### US1. Push an exact worktree pair to DEV (P1)

An agent explicitly chooses to stage or promote two committed revisions. The CLI explains
the affected tests, builds, compatibility, DB target, current owner, and observed generation.
The agent can cancel before promotion. The canonical DEV URL and gateway remain a usable pair
through every successful transition, with a bounded maintenance response during any required
single-writer cutover. An isolated preview can exercise incompatible revisions.

**Independent test**: Stage two candidates from different worktrees based on the same generation.
Confirm both can produce staging evidence and exactly one can promote. Probe the canonical
URL, WS/RPC and callback throughout the race. Inject a failure after each live transition and
prove recovery to the last verified pair or a fenced maintenance state.

### US2. Use synthetic local data by default (P1)

A DEV Hub deployment shows the database target independently of the gateway channel and
version. An authorized operator may explicitly select a DEV build that targets PRD using
existing credentials, access controls, and release policy. A confirmed missing required
migration surfaces a specific message and a link to the compatible seeded DEV Hub. The link
preserves a supported logical route where possible and lets the user sign in with the
destination's own session. Existing FACES isolation and PRD behavior remain required.

**Independent test**: Against synthetic local databases, run the same app with an up-to-date
schema, a known older schema, and a connection failure. Only the older schema gets the
migration message. Follow the link from a real browser off Protopi and verify destination
pair identity, target label, sign-in, and safe route handling. Repeat with a denied org and
an unmapped tenant-specific resource.

### US3. Reduce elapsed build time (P2)

The agent sees separate durations for preflight, build, cache reuse, transfer, queue/approval,
activation, and paired verification. The default Protopi DEV build considers native arm64
and requires neither publication nor amd64 work when deployment compatibility permits it.
A developer fast loop uses incremental work where measured. Promotion uses exact artifacts.

**Independent test**: Run the matrix in [baseline](baseline.md) on exact refs. Test cold and
repeat for no change, source-only, dependency-only, and migration-only, with separate
compiler, image, and end-to-end denominators. Invalidate every affected artifact independently
and reject a stale result before promotion.

## DELTA and requirements

| Change | Required transition and evidence |
| --- | --- |
| FR-01 Worktree input | Accept clean, committed full object IDs from an explicitly named worktree plus the current complementary ref. In a dedicated integration clone, pin base refs and create a separate candidate ref. If integration changes a head, record both source and resulting refs. Conflict or base divergence stops with the worktrees untouched. |
| FR-02 Affected tests | Map source paths to repository-local, bounded tests including protocol/package consumers where affected. Lock, config, shared, and migration changes extend the set. Unknown ownership takes the broader lane. Failure stops staging. A missing check is recorded as failure to qualify. |
| FR-03 Compatibility | Bind declarations to built artifact identity. Require actual gateway protocol within the Hub's accepted set, Hub callback contract within gateway acceptance, all required methods and capabilities, compatible schema, and valid candidate endpoints. Unsupported or missing evidence prevents canonical promotion. |
| FR-04 Candidate | Stage on private origin/slot, separate ports, state and container identities. Validate authenticated Hub→gateway WS connect and RPC, gateway→Hub callback in the proper org, browser protected-route and connection UX, and exact runtime identities. Keep the incumbent serving during stage. |
| FR-05 Promotion | All writers including CI and alias automation enter the same host-controlled lock and compare-and-swap generation. Pin alias, gateway URL and data state to one release manifest. Verify actual serving mapping and probes before recording success. Return immutable evidence, owner, generation, status, failed phase and recovery status. |
| FR-06 Rollback | Keep the last verified pair and a retained schema/data target. Validate current observations and the rollback target under the same lock. If an old build cannot tolerate the current schema or state, use its retained isolated data generation or stay fenced. Re-run probes. Never down-migrate on rollback. |
| FR-07 Data target | New experiments default to synthetic local DB. Require explicit, deployment-scoped PRD selection and authorized access. Keep Supabase credentials server-side where private, preserve Supabase Auth, RLS and application authorization. Never infer DB target from branch or gateway channel. |
| FR-08 Migration guard | Reuse the item 127 result contract after linkage is confirmed. Compare the build's required migration identities to an allowlisted, read-only ledger check. A confirmed deficit returns a distinct typed result. Unknown, permission, connectivity, and arbitrary SQL failures retain their current error paths. |
| FR-09 Fallback | Only a server-owned configured HTTPS destination with a qualified running pair can produce a link. Keep an allowlisted route and safe parameters. Never forward auth cookies/tokens, identifiers from PRD, write intent, request bodies, or arbitrary `returnTo` destinations. |
| FR-10 Release accounting | Report exact refs and artifact hashes, native/build environment and cache scopes plus sample sizes and phase timestamps. Report 100× separately for changed-source compile, exact-artifact reuse, and whole promotion. Keep the PRD deploy path and permissions intact during DEV qualification. |

## Edge cases

- Missing alias mapping, route mismatches, stale owner lease, build resource pressure, stale
  generation, moving CI head, canceled process, failed callback and missing browser proof
  all have explicit failure states. Uncertain external writes enter reconciliation before retry.
- Existing browser tabs may retain assets or a WebSocket from the prior generation. The old
  pair has a drain window, or it returns the documented maintenance response and forces
  a controlled reconnect to the complete new generation.
- Migration additions that cannot coexist with the incumbent schema require separate DEV
  state. Preserve rollback state until the rollback window closes and record when it expires.
- The contract distinguishes the minimum tested transport from real module health. A basic
  HTTP check or unauthenticated upgrade cannot attest to paired readiness.

## Success criteria

- SC-01. Every qualified candidate has exact identity and browser/WS/RPC/callback/schema proof.
- SC-02. Concurrent staged candidates and CI cannot overwrite newer generations.
- SC-03. An interrupted or failed external update recovers across process restart. Single-writer
  ownership, old browser behavior, and rollback are tested with synthetic state.
- SC-04. Local DB target follows the build across sign-in, gateway channel changes and reload.
  PRD target and fallback behavior pass the synthetic schema-lag and RLS matrix.
- SC-05. Release samples compare identical denominator boundaries. Publish measured ratio and
  worst observed path against the 100× build-throughput target, including remaining gap.
- SC-06. PRD deploy workflows stay untouched by DEV proof. Independent Standards and Spec
  reviews and the owner gates are recorded before activation.

## Out of scope

Production changes, migration or data access, changing tenant access, reopening FACES
routing, broad PRD cache changes, and real provider/channel traffic in synthetic tests.
