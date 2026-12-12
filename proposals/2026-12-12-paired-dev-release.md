---
id: 2026-12-12-paired-dev-release
title: Faster releases and worktree-driven paired Protopi DEV
status: draft
created: 2026-12-12
updated: 2026-12-12
repos: [minion-meta, minion, minion_hub]
spawned_spec: 2026-12-12-paired-dev-release
tags: [security, data, test]
effort: L
---

# Faster releases and worktree-driven paired Protopi DEV

Item 136 asks for an agent-controlled DEV deployment from a worktree and a 100× build throughput
target. The active Protopi host also runs services outside MINION. Each test cycle must preserve
their resources and existing live data boundaries.

## AS-IS

Gateway CI builds both architectures before it can publish and restart Protopi. Latest DEV took
13m02s. The Vercel DEV aliases still serve a July Hub deployment, separately from the Gateway's
December build. Hub already supports a seeded loopback QA stack. Its Vercel previews skip migration
and its gateway channel control describes the gateway only. See the
[baseline](../specs/170-paired-dev-release/baseline.md).

## TO-BE

An agent runs an explicit command from a worktree to preflight, stage, promote, inspect or roll
back a synthetic pair. The controller is the only routine writer at Protopi and both Vercel
DEV aliases. Browser/API, Gateway RPC and callbacks share a generation and are fenced during
cutover. DEV shows the actual DB target and may link to a qualified synthetic target on
confirmed schema lag. The PRD-backed choice uses a separately trusted immutable reader.
PRD deploy and existing auth/RLS including FACES stay in force.

## DELTA

Approve the [spec](../specs/170-paired-dev-release/spec.md) before operational changes. Its first
slice exercises pair validation, stale generation rejection and rollback in a disposable local
fixture. Follow-on DEV slices qualify isolated native builds, the real WS/RPC and browser path,
private Supabase, item 127 guard, alias ownership, and crash-safe activation. The
[validation contract](../specs/170-paired-dev-release/contracts/validation.md) defines observable
proof. Report cold/full compile, changed/repeat and exact reuse as separate claims.

## Open ends and owner decisions

- S0 binds a fixture receipt to a pair digest and generation and proves atomic file transitions.
  Live trusted receipts, Git integration, external reconciliation, tenant scope and schema
  retention require S1–S3 proof. See the in-code handoff at `prototype/pair.py`.
- Kip owns the [item 127 intake](item:127). It awaits the schema-first and
  backwards-compatibility CI decision. Confirm the typed result and evidence
  for required schema effects before S2 guard implementation.
- Before enabling canonical DEV, prove destination ownership, generation fences, partial
  writes and rollback on disposable aliases, and complete the scoped runtime replay.
- Before enabling canonical DEV, complete the cold/warm qualification and real artifact
  transfer on the selected build path. The historical one-hundredth comparisons do not
  establish a paired admission budget.
- S1 exercised exact OCI transfer, a built Hub, private browser and callback
  smoke, and the two-slot journal against seeded data. Both bounded full arm64
  compiles exhausted their heap. Complete the successful matrix on a
  resource-qualified isolated arm64 builder, and replace S1 operator evidence
  with trusted destination receipts for shared DEV. See the
  [S1 verification](../specs/170-paired-dev-release/s1-verification.md).
- S1 now checks synthetic endpoints and measures the actual runtime identities.
  Replay the guarded launcher and exact dependency closure in a fresh Protopi
  fixture before closing S1. See the
  [S1 review disposition](../specs/170-paired-dev-release/s1-review-disposition.md).
- Qualify Protopi's remote callback listener on the exact registered SSH
  connection and establish sufficient host reserve and a verified daemon
  parent cgroup before Protopi replay. The co-located runner can exercise
  the S1 mechanics separately.
- The rootless ID-mapping helpers are installed on Protopi. The private
  replay still requires the measured reserve and host isolation checks.
  See the [Protopi qualification receipt](../specs/170-paired-dev-release/protopi-qualification.md).
- The [review disposition](../specs/170-paired-dev-release/review-disposition.md) tracks the
  fixes and outstanding independent re-review. PRD operations and customer data are outside scope.
- The [canonical activation handoff](../specs/170-paired-dev-release/canonical-preflight.md)
  records current writers and the disposable #419 grant/receipt rehearsal.
  Wire and separately review the DEV-only provider and host adapters,
  generation enforcement on real runtime surfaces, and the immutable
  published artifact adapter before a live cutover.
