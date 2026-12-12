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

An agent explicitly chooses to stage or promote two committed revisions using synthetic data. The CLI explains
the affected tests, builds, compatibility, DB target, current owner, and observed generation.
The agent can cancel before promotion. The canonical DEV URL and gateway remain a usable pair
through every successful transition. Both aliases serve maintenance during cutover while
the controller fences and drains the incumbent. Failed recovery keeps maintenance in effect
until an operator proves a safe disposition. An isolated preview can exercise incompatible revisions.

**Independent test**: Stage two candidates from different worktrees based on the same generation.
Confirm both can produce staging evidence and exactly one can promote. Probe the canonical
URL, WS/RPC and callback throughout the race. Inject a failure after each live transition and
prove recovery to the last verified pair or a fenced maintenance state.

### US2. Use synthetic local data by default (P1)

A DEV Hub deployment shows the database target independently of the gateway channel and
version. The local choice opens a synthetic deployment. An authorized operator may explicitly
select a separately reviewed, immutable, read-only PRD-backed DEV Hub on its own origin.
The worktree CLI always stages synthetic targets. The PRD-backed reader issues no DEV gateway
credentials. A confirmed missing required migration surfaces a specific message and a link
to the compatible seeded DEV Hub when the user and destination qualify. The link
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
| FR-02 Affected tests | Map source paths to bounded iteration tests. Failure stops staging. Canonical admission additionally requires repository qualification of the exact integrated pair and its artifacts, or an owner-approved equivalent. Apply the [admission checklist](contracts/validation.md#canonical-admission). |
| FR-03 Compatibility | Bind actual protocol, callback contracts, methods, capabilities and verified schema effects to each built artifact. Unsupported or missing evidence prevents canonical promotion. |
| FR-04 Candidate | Stage privately with separate synthetic identities, credentials and state. Bind the staged record to both base and integrated refs, complementary artifact, all inputs, prior generation and receipts. Re-preflight and requalify after any bound value advances. Verify exact runtime identities and both traffic directions. |
| FR-05 Promotion | Enforce controller ownership at Protopi and Vercel before first enablement. Fence both aliases and every ingress during transition. Bind browser HTTP/API, token issuance, open sockets and Gateway callbacks to the admitted generation. Journal and reconcile each external write. Follow the [live cutover contract](contracts/cutover.md). |
| FR-06 Rollback | Fence and drain writes and queued effects before state changes. Keep a verified recovery record for SQL, GoTrue, legacy data and Gateway queues. An in-place rollback requires evidence the old pair accepts current state and effects. A disposable rollback reports discarded fixture writes. Ambiguous effects or non-disposable write loss require fenced forward recovery. Never down-migrate. |
| FR-07 Data target | Worktree code receives synthetic targets and credentials only. A separately trusted PRD-backed reader requires explicit authorization, independently verified Auth/SQL/legacy targets and enforced read-only access. Database target is independent of branch and gateway channel. Preserve user, role, org and FACES boundaries. |
| FR-08 Migration guard | Confirm item 127's authoritative contract and owner before S2 guard integration. Require a verified target and a proven required-version deficit for `SCHEMA_BEHIND`. Check ambiguous historical versions through named schema invariants or authoritative repair markers. Unknown schema shape and endpoint, permission, connectivity and SQL failures have separate outcomes. |
| FR-09 Fallback | Only a server-owned configured HTTPS destination with a qualified running pair can produce a link. Keep an allowlisted route and safe parameters. Never forward auth cookies/tokens, identifiers from PRD, write intent, request bodies, or arbitrary `returnTo` destinations. |
| FR-10 Release accounting | Report exact refs and artifact hashes, native/build environment and cache scopes plus sample sizes and phase timestamps. Report 100× separately for changed-source compile, exact-artifact reuse, and whole promotion. Keep the PRD deploy path and permissions intact during DEV qualification. |

## Edge cases

- Missing alias mapping, route mismatches, stale owner lease, build resource pressure, stale
  generation, moving CI head, canceled process, failed callback and missing browser proof
  all have explicit failure states. Uncertain external writes enter reconciliation before retry.
- Existing browser tabs may retain assets or a WebSocket from the prior generation. Closing
  old sockets and rejecting old request or callback credentials is required before admitting
  the next generation. A stale tab reloads and reauthenticates as required before retrying.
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
