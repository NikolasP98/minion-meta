# Implementation plan

**Branch**: `docs/item-136-paired-dev-release`  
**Spec**: [Faster releases and paired Protopi DEV](spec.md)  
**Status**: Draft. This pass implements only a synthetic fixture.

## Summary

Use one shared promotion controller for Protopi CI and manual DEV promotions. Stage on
immutable build identities and a separate synthetic database. Promote only a browser-tested
and RPC-tested pair. Keep a fast developer build path and a separate qualification path.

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
- **III**: Separate draft slices on each repository's registered PR base. Land the fixture
  contract first. Independent Standards and Spec reviews stay pending.
- **IV**: Hub UI slice uses UI design governance, semantic tokens, RBAC, route contract
  inventory, Paraglide, `i18n:compile`, `lint:design` and `lint:tokens` where applicable.
- **V**: Operator/service identities, auth, RLS, DB provisioning and route activation require
  human spec approval before code and human merge. This draft gives no live change authority.

## Slices

| Slice | Owner boundary | Checkpoint |
| --- | --- | --- |
| S0 | Meta spec and standalone fixture prototype | Run synthetic compare-and-swap, compatibility and rollback tests. Record baseline timing and exact-head runtime evidence. |
| S1 | Gateway host staging and observation | Staging command uses pinned source/base, isolated workdir and native arm64 container. Prove clean rebuild, changed-source compile, artifact transfer, auth RPC and rollback storage preflight with no canonical writes. |
| S2 | Hub QA + DB target + migration guard | Provision a dedicated seeded local project with private bindings and approved origin routing. Wire target indicator and typed guard. Prove read and RLS parity using synthetic fixtures. Coordinate item 127 before changing the guard. |
| S3 | Shared DEV activation and alias ownership | Wire CI and manual CLI through the same controller. Verify aliases, gateway origins, fencing, edge-cache behavior and reconciliation after every partial failure. Qualify both ports/origins and rollback from an external client before enablement. |
| S4 | Performance qualification | Run a controlled matrix on Protopi and build hosts. Adopt native staging or remote native builder based on wall time and service pressure. Begin PRD changes only under separate authorization. |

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
3. Allocate a candidate slot with isolated gateway state and synthetic DB identity. Mint
   synthetic secrets on the target and keep them out of manifests. Verify exact builds and
   both RPC directions using real app entry points. Record the schema ledger and artifact hashes.
4. At activation, acquire the DEV lease, reread incumbent gateway and alias, and compare the
   expected generation. Production retains its separate workflow and credentials. During a
   manual test window, CI stages and reports queued/no-promotion. A release queue entry can
   activate only through the same controller. End of the window invokes verified restore or
   deliberate promotion of a new candidate against the current generation.
5. Use release-specific gateway routing. While an old Vercel build can still serve, requests
   from it resolve the endpoint and contract for its own generation. Bind the alias to the
   verified immutable Hub deployment only after the candidate gateway is verified. Use
   isolated state to run both safely. When there is one writable state, drain and fence the
   incumbent, serve explicit maintenance and refuse old generation operations while the
   complete new pair comes up. This sequence needs route-level tests because Vercel and
   Protopi are separate control planes and alias writes can converge asynchronously.
6. Journal a pending transition before any side effect and record each external receipt.
   Verify alias readback and external browser/WS/RPC after the switch. If any step fails,
   reconcile actual external state under the lock. Roll back the exact previous pair only
   if the previous data/schema, credentials and topology still pass. Otherwise remain fenced.
7. Keep the alias controller and CI drain mechanism disabled until one qualified owner can
   enforce both. The branch-based Vercel alias and host CI deploy must be removed from
   independent activation together after proving authority on a test alias. Restore the prior
   alias and gateway only as a verified pair. For a failed first enablement, use the captured
   baseline mapping and recovery proof as the restore record.
