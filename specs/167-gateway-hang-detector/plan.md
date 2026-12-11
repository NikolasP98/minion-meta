# Implementation plan: spec 167 Part A, the runtime replaces a frozen gateway

**Branch** `plan/167-hang-detector-part-a` (minion-meta) · **Date** 2026-12-10 · **Spec** [spec.md](spec.md) · **Scope** Part A only (FR-A1, FR-A2, FR-A3, P2, SC-A). Part B is not built: the owner decides on it after crash recovery lands.

## Summary

Swarm's TCP health check passes while a gateway's event loop is frozen, because the
kernel still accepts connections. Part A replaces it in both gateway services of
`deploy/swarm/stack.yml` with an HTTP `GET /health` (10 s interval, 5 s timeout, 120 s
start period, 3 retries) and cuts the stop grace to 40 s. Swarm then kills and replaces a
gateway that has not answered for about 32–42 s. This is measured on a local single-node
Swarm (SC-A): every fixture trial was answering again 89–96 s after the freeze.

The work is two pull requests:

- **minion-ai [#408](https://github.com/NikolasP98/minion-ai/pull/408), draft, to `DEV`.** The stack change, a static test that pins it to the
  fixture, the fixture and its runner, and the P2 list. It stays a draft until the
  [ship rule](spec.md#ship-rule) holds.
- **minion-meta, to `dev` (this plan).** Plan, research, quickstart and tasks, plus
  proposed spec amendments for the owner.

Planning found two things that change the ship rule. They are proposed as amendments in
[research.md](research.md#amendments-proposed-for-the-owner-the-merged-spec-is-unchanged),
and the merged spec is unchanged:

- the P3 boot-window gate fails on one faces boot (6 Dec, 37.4 s). Read 3 located it: the
  synchronous contact import of one WhatsApp history chunk after a relink (R5.12). Its
  fix is proposed as prerequisite P5 (amendment A5);
- the event store's boot-time retention cleanup blocks the loop synchronously after the
  port listens, for minutes on a large synthetic store. Under Part A that would become a
  restart loop (R5.3).

## Ship-rule status (2026-12-11)

| Item | Status |
|---|---|
| P1 · delivery leases survive a container change | Fix merged into `DEV` as minion-ai #405, `8a78c54f0e0`. The crash-recovery work confirms the two closing conditions. |
| P2 · blocker list | Closed: production uses the 15 s defaults (research R4, read 2). |
| P3 · boot-window read | Fails as worded: gateway-faces 6 Dec, 37.4 s. The cause is located: the contact import of one WhatsApp history chunk after a relink (research R5.12, read 3). Counting it as explained once P5 holds is for the owner (amendment A5). |
| Proposed P4 · boot cleanup off the loop | Merged into `DEV` as minion-ai #412, `dc8fbcf2a32` (amendment A2). |
| Proposed P5 · WhatsApp history intake yields | minion-ai #413, merged into `DEV` as `6efb754321c`, plus #414, the queue yield (draft) (amendment A5). Holds once both reach production. |

## Owner decisions (2026-12-10)

Recorded in the spec's owner questions as answered:

1. Health check now. Part B is decided after crash recovery lands.
2. The production pause numbers may be read, read-only and numbers only. The netcup
   server's own bot reads them; no agent gets production access.
3. A gateway silent for about 35–40 s is replaced, even if it is only slow.
4. Merge the spec and build the health-check part. The stop grace stays 40 s.

## Technical context

| | |
|---|---|
| **Language / runtime** | YAML (Swarm stack v3.8), TypeScript tests on Node 22 (Vitest), fixture in plain Node ESM |
| **Dependencies** | `yaml` (already a gateway dependency), Docker Engine 29 (`docker:29-dind`) for SC-A |
| **Storage** | None for Part A. Research reads the event store's SQLite schema (`node:sqlite`) |
| **Testing** | `test/ci/gateway-stack-healthcheck.test.ts`, run with `pnpm exec vitest run --project=unit`. SC-A runs by hand on a workstation (`deploy/swarm/hang-fixture/run-sc-a.mjs`), not in CI |
| **Target platform** | Docker Swarm on the netcup host (production); Compose on Protopi is unchanged |
| **Project type** | Deployment configuration of a long-running service |
| **Performance goal** | Frozen → answering again within 100 s plus boot (SC-A) |
| **Constraints** | No production access; never `pnpm test` at the gateway root; never Swarm mode on the host daemon; leave `spec162-dind` alone |
| **Scale** | Two production services (`gateway-default`, `gateway-faces`) and their `-b` slots |

No item needs clarification. The production reads are done (reads 2 and 3). The open
items are owner decisions (amendments A1–A6). They are listed in
[research.md](research.md) and as tasks.

## Constitution check

| Principle | Status |
|---|---|
| I. Spec before code | Pass. Spec 167 merged as minion-meta #1261 before any gateway change. |
| II. AS-IS → TO-BE → DELTA with evidence | Pass. The spec carries as-is anchors at a pinned commit. Every new claim in research.md is a measurement with its load, or is marked as a hypothesis or estimate. |
| III. Slice-scoped delivery | Pass. One gateway draft pull request for Part A. The cleanup fix (A2) is its own pull request. Part B is not started. |
| IV. Required build steps | Pass. The static check runs in the `test/ci/` gate. `pnpm build` and `pnpm release:check` run on the exact head. |
| V. Human gates | Pass. Production rollout (FR-A3) runs only on the owner's explicit approval. Merges are the owner's. The production reads went through the server bot. |
| Open-items ledger | Each open end in the gateway pull request carries a `TODO(handoff)` or is listed in its description; this plan's tasks and amendments are the meta entry. |

Re-checked after design: no change.

## Project structure

### Documentation (minion-meta)

```text
specs/167-gateway-hang-detector/
├── spec.md              # merged spec (#1261); owner decisions recorded
├── plan.md              # this file
├── research.md          # measurements, P3 analysis, proposed amendments A1–A4
├── p2-blocker-list.md   # P2: synchronous child-process calls (committed list)
├── data-model.md        # the lifecycle settings and the evidence record
├── quickstart.md        # how to re-run the static check and SC-A
├── checklists/
└── tasks.md             # /speckit-tasks output
```

### Source (minion-ai, branch `feat/167-swarm-http-healthcheck` from `DEV`)

```text
deploy/swarm/
├── stack.yml                         # FR-A1 + FR-A2 in gateway-default and gateway-faces
└── hang-fixture/
    ├── server.mjs                    # fixture: /health + file-triggered busy loop, PID 1, SIGTERM handler
    ├── Dockerfile                    # node:22-bookworm-slim + curl
    ├── stack.yml                     # reduced stack: FR-A1, FR-A2, production restart_policy
    ├── stack-real-image.yml          # reduced stack for the real image (entrypoint, secret, Valkey)
    ├── probe.mjs                     # authenticated WS `health` RPC probe
    ├── run-sc-a.mjs                  # SC-A runner: setup | freeze | sigstop | boot-freeze | real | real-sigstop | cleanup
    ├── P2-sync-child-process-calls.md
    └── .gitignore                    # work/ (synthetic token, results)
test/ci/
└── gateway-stack-healthcheck.test.ts # production == fixture == spec values, field for field
```

**Structure decision.** Both pieces live next to `stack.yml`, as the spec placed them.
`Dockerfile`, the repository `docker-compose.yml` and Protopi's compose file are not
touched (FR-A1).

## Ownership boundaries

- The hang detector owns the health-check lines in deploy files, the fixture and the
  static test.
- Crash recovery owns `src/index.ts`, `src/cli/run-main.ts`,
  `src/infra/unhandled-rejections.ts` and the crash journal. The cleanup fix (A2) edits
  `src/events/emitter.ts`, which also replays the crash journal, so that pull request is
  agreed with the crash-recovery owner first.

## Complexity tracking

No constitution violations.
