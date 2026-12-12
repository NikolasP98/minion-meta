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
back a pair. Local synthetic data is the default. The canonical DEV alias and runtime have one
promoter shared by CI and agents. DEV shows the actual DB target and a safe escape path on
confirmed schema lag. PRD deploy and existing auth/RLS including FACES stay in force.

## DELTA

Approve the [spec](../specs/170-paired-dev-release/spec.md) before operational changes. Its first
slice exercises pair validation, stale generation rejection and rollback in a disposable local
fixture. Follow-on DEV slices qualify isolated native builds, the real WS/RPC and browser path,
private Supabase, item 127 guard, alias ownership, and crash-safe activation. The
[validation contract](../specs/170-paired-dev-release/contracts/validation.md) defines observable
proof. Report cold/full compile, changed/repeat and exact reuse as separate claims.

## Open ends and owner decisions

- S0 fixture proof covers the atomic file transition. Live receipts, host/CI interlock, Git
  integration, real runtime stage/activation, external reconciliation, auth and schema
  retention remain S1–S3. See the in-code handoff at `prototype/pair.py`.
- Identify the authoritative item 127 proposal before implementing the schema result and
  agree on the guard owner and interface.
- Decide the private HTTPS topology and trusted activation identity. Exercise a test alias and
  confirm canonical ownership before any cutover.
- Run the controlled build and resource matrix before selecting the native Protopi strategy.
  PRD sampling uses existing release metadata. PRD operations and customer data are outside scope.
