# Implementation plan

**Branch**: `docs/item-136-paired-dev-release`
**Spec**: [Faster releases and paired Protopi DEV](spec.md)
**Status**: Draft. This pass implements only a synthetic fixture.

## Summary

Give one controller enforceable authority at the Protopi and Vercel DEV destinations. Stage
immutable builds with separate synthetic storage and admit them only after full pair
qualification. Keep the separately reviewed PRD-backed reader outside worktree promotion.

## Technical context

Gateway is pnpm and TypeScript, with tsdown, native extensions and an OCI arm64 runtime. Hub
is Bun and SvelteKit, using adapter-vercel for Vercel and adapter-node in its existing desktop
lane. Supabase QA starts Postgres and GoTrue from the checked-in schema-only baseline and
migration ledger, applies the Hub migration runner, and seeds fixtures. S0 uses Python 3 on
Linux for a local `flock` and atomic state replacement. Its inputs are synthetic, and it has
no network or service adapter. See [research](research.md) and [baseline](baseline.md).

## Constitution check

- **I–II**: Spec Kit spec, plan, tasks, evidence and validation contract drafted before the
  fixture implementation. No runtime or data-bearing application change enters this PR.
- **III**: Separate draft slices on each repository's registered PR base. The fixture is
  independently runnable. The revised contract awaits independent re-review.
- **IV**: Hub UI slice uses UI design governance, semantic tokens, RBAC, route contract
  inventory, Paraglide, `i18n:compile`, `lint:design`, `lint:tokens` and `bun run a11y`.
  Record the changed route in the accessibility evidence and run the QA page gate.
- **V**: Operator/service identities, auth, RLS, DB provisioning and route activation require
  human spec approval before code and human merge. This draft gives no live change authority.

## Slices

| Slice | Owner boundary | Checkpoint |
| --- | --- | --- |
| S0 | Meta spec and standalone fixture prototype | Export the exact PR head into a fresh directory. Run the nine local CLI cases, including the same-receipt retry after generation advance. Pass the [S0 acceptance](contracts/validation.md#s0-acceptance) without host access. |
| S1 | Gateway and Hub artifact staging | Stage pinned refs and bases inside an unprivileged synthetic sandbox. Prove build and artifact transfer, Auth/SQL/legacy target identities, immutable artifacts, both traffic directions and scoped replay on a private pair. |
| S2 | Hub target UX and migration guard | Qualify hosted fixture login and target identity. Bind the guard and fallback to the approved item 127 contract. Treat production-backed DEV as a separate review and release under the [data target contract](contracts/data-targets.md). |
| S3 | DEV controller and destination enforcement | Prove both destination ownership changes, runtime fences, journal and rollback on disposable synthetic targets. Prove a cold and warm rehearsal before proposing canonical enablement. |
| Enablement | Owner-approved DEV change control | Require all [admission evidence](contracts/validation.md#canonical-admission), including scoped replay, exact-candidate CI and performance, then execute the [cutover](contracts/cutover.md) from a qualified incumbent or maintenance. |

## Candidate identity and promotion

1. Use `preflight` from the worktree to emit full source refs, target base refs and scope of
   testing. The integration clone fetches named refs or a source bundle, verifies claimed
   object IDs and records the merge result separately. Keep the local worktrees read-only.
2. Build with immutable locks, toolchain/base image inputs, build flags, architecture and
   synthetic environment contract. Prefer native arm64 wall time with no registry transfer
   when tested memory and CPU budgets allow it. Otherwise build arm64 on a bounded external
   native runner and transfer a digest-addressed OCI archive. Stage Hub on an immutable Vercel
   preview or a privately hosted adapter-node candidate. Warm Vite/tsdown watch is for
   iteration. A fresh release artifact still needs qualification.
3. Allocate a private candidate slot with isolated state and all three verified synthetic
   data identities. Keep credentials outside artifacts. Record schema effects and artifact
   hashes. Bind the approved evidence to the staged ID, prior generation, both integration
   bases, complementary artifact and complete input fingerprint.
4. For canonical admission, require the full qualification bundle and replay gates on the
   exact pair. Then execute the destination ownership, fencing, activation and recovery
   sequence in the [cutover contract](contracts/cutover.md). CI during a manual test window
   may stage and queue only. Expiry restores a verified pair under a newly journaled operation
   or holds maintenance until the controller can prove a safe recovery.
