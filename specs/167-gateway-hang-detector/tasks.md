---
description: "Tasks for spec 167 Part A: the runtime replaces a frozen gateway"
---

# Tasks: spec 167 Part A, the runtime replaces a frozen gateway

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [quickstart.md](quickstart.md)

**Scope**: Part A only. Part B (watchdog) is not built; the owner decides on it after crash recovery lands.

**Tests**: The spec asks for them: a static check (`test/ci/gateway-stack-healthcheck.test.ts`) and the SC-A trials.

**Repositories**: paths without a prefix are in `minion-ai` (branch `feat/167-swarm-http-healthcheck` from `DEV`, draft pull request). Paths under `specs/` are in `minion-meta` (branch `plan/167-hang-detector-part-a`, pull request to `dev`).

**Stories** (derived from the spec's parts; the spec has no numbered user stories):

- **US1** · A frozen production gateway is replaced (FR-A1, FR-A2, SC-A).
- **US2** · The ship rule can be decided on evidence (P2, P3 boot-window gate, amendment A2).
- **US3** · Production rollout (FR-A3), only on the owner's explicit approval.

`[x]` marks a task done on 2026-12-10 in this slice.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: US1, US2 or US3

---

## Phase 1: Setup

- [x] T001 Create the gateway worktree on `feat/167-swarm-http-healthcheck` from `origin/DEV` and install with `SHARP_IGNORE_GLOBAL_LIBVIPS=1 pnpm install --frozen-lockfile` (the sharp build otherwise asks for node-gyp)
- [x] T002 [P] Create the meta branch `plan/167-hang-detector-part-a` from `origin/dev` and fill `specs/167-gateway-hang-detector/plan.md`, `research.md`, `data-model.md`, `quickstart.md`

---

## Phase 2: Foundational (blocks every story)

- [x] T003 Record the owner's 2026-12-10 decisions as answered under "Owner questions" in `specs/167-gateway-hang-detector/spec.md`
- [x] T004 Add `deploy/swarm/hang-fixture/.gitignore` with `work/`, so the synthetic runtime secret and trial results are never committed

---

## Phase 3: US1 · A frozen gateway is replaced (priority 1) 🎯 MVP

**Goal**: Swarm marks a gateway that misses 3 HTTP probes `unhealthy` and replaces it within 40 s of grace.

**Independent test**: `pnpm exec vitest run --project=unit test/ci/gateway-stack-healthcheck.test.ts` passes; the fixture trials in [quickstart.md](quickstart.md) §2 all print `"passed": true`.

### Tests for US1

- [x] T005 [P] [US1] Write `test/ci/gateway-stack-healthcheck.test.ts`: parse with `yaml`; assert the fixture `deploy/swarm/hang-fixture/stack.yml` equals the spec values (test `["CMD","curl","-fsS","-m","4","-o","/dev/null","http://127.0.0.1:18789/health"]`, `interval: 10s`, `timeout: 5s`, `start_period: 120s`, `retries: 3`, `stop_grace_period: 40s`, `restart_policy` `condition: any`, `delay: 10s`, `max_attempts: 3`, `window: 2m`); assert `gateway-default` and `gateway-faces` in `deploy/swarm/stack.yml` and `gateway` in `deploy/swarm/hang-fixture/stack-real-image.yml` equal the fixture field for field
- [x] T006 [US1] Confirm T005 fails against the old `deploy/swarm/stack.yml` (TCP check, 30 s interval, 2 min grace) and passes against the new one

### Implementation for US1

- [x] T007 [US1] In `deploy/swarm/stack.yml`, replace the TCP `healthcheck` of `gateway-default` and `gateway-faces` with the FR-A1 stanza and set `stop_grace_period: 40s` (FR-A2); keep an explicit stanza (Docker inherits health-check fields one by one); leave `Dockerfile` and `docker-compose.yml` untouched
- [x] T008 [P] [US1] Write the fixture: `deploy/swarm/hang-fixture/server.mjs` (`/health` on 18789, a SIGTERM handler that exits 0, a busy loop when `/tmp/freeze` appears, a logged freeze time), `Dockerfile` (`node:22-bookworm-slim` + curl, node as PID 1, no init), `stack.yml` (FR-A1, FR-A2, production `restart_policy`)
- [x] T009 [P] [US1] Write the runner `deploy/swarm/hang-fixture/run-sc-a.mjs` (setup | freeze N | sigstop | boot-freeze | real | real-sigstop | cleanup), the real-image stack `deploy/swarm/hang-fixture/stack-real-image.yml` (Swarm entrypoint, digest-pinned image ref, synthetic runtime secret, Valkey stand-in) and the authenticated probe `deploy/swarm/hang-fixture/probe.mjs`; Swarm runs only inside the runner's dind container, never on the host daemon
- [x] T010a [US1] SC-A on the fixture: 3 freezes, 1 SIGSTOP and 1 boot freeze. All passed; results in [research.md](research.md) R1–R2
- [x] T011 [US1] SC-A on the real image: boot (start → first authenticated RPC, start → `healthy`), then SIGSTOP of the `minion-gateway` process (PID 1's child, research R3) replaced and answering within 100 s plus boot; record the result in `specs/167-gateway-hang-detector/research.md` R3
- [x] T012 [US1] Run `node deploy/swarm/hang-fixture/run-sc-a.mjs cleanup` (removes only `spec167-hang-dind` and its volume; leave `spec162-dind` alone)

**Checkpoint**: US1 is proven on a workstation. It does not merge until US2 closes the ship rule.

---

## Phase 4: US2 · The ship rule can be decided (priority 1)

**Goal**: P1, P2 and P3 each reach a recorded yes or no; the restart-loop risk from boot cleanup is removed.

**Independent test**: the ship-rule items in [spec.md](spec.md#ship-rule) and amendment A2 each point to a merged pull request or a recorded production value.

- [x] T013 [P] [US2] Commit the P2 list: `deploy/swarm/hang-fixture/P2-sync-child-process-calls.md` (gateway) and `specs/167-gateway-hang-detector/p2-blocker-list.md` (meta), each call with its bound and its reachability on Linux in the container
- [x] T014 [US2] Production read for P2 (the owner decides; the netcup server bot reads, values only): `MINION_SHELL_ENV_TIMEOUT_MS`, `MINION_LOAD_SHELL_ENV`, and `env.shellEnv` in both gateways' config. P2 closes if each limit is unset, or below 20 s and not 0. Done 10 Dec (read 2): both unset, 15 s default, P2 closed (research R4)
- [x] T010 [US2] Find what in a gateway start can block the main loop for tens of seconds after listen, at `b350cec39a3d`, using a synthetic large `events.db`: the synchronous `runCleanup()` in `src/events/emitter.ts` blocks for 208 s on a 2,000,000-row synthetic store with 1 day of backlog under load ~11, 24 s on a quieter machine (research R5.3, R5.6); the 6 Dec pause ended after `gateway.started`, so that boot's cleanup is not it (R5.2)
- [x] T015 [US2] Time a full gateway start at `b350cec39a3d` on a synthetic state directory with a large `events.db` (loopback bind, synthetic token, stopped after the run): time to listen, to `gateway.started`, and the longest `/health` gap after listen, polled every 100 ms; add to research R5. Done: R5.6 (s2 before: 308.5 s port open → first 200; after: 26.1 s to `gateway.started`, longest gap 6.2 s)
- [ ] T016 [US2] Production read for the 6 Dec faces pause (the owner decides; the server bot reads, timestamps and logger names only): the gateway-faces container log for 2026-12-06 19:35:38Z–19:42:00Z; the `events.db` size and the row count per category; for task 8qlfkxb7, the `docker service ps --no-trunc` row, the update controller's log for 19:30–19:40Z, and the dockerd journal for 19:34–19:36Z (research R5.2, R5.5). Partly done 10 Dec (read 2): log, store sizes and per-category counts are in research R5.7–R5.9; the 8qlfkxb7 service row, controller log and dockerd journal were not in that read. Read 3 (11 Dec, log 19:36:50–19:38:30Z, templates only) located the pause: the contact import of one history chunk after a relink (research R5.12); the 8qlfkxb7 rows are still unread
- [x] T017 [US2] Gateway pull request (its own, to `DEV`), amendment A2: run the event store's retention cleanup in bounded batches (`DELETE FROM events WHERE rowid IN (SELECT rowid FROM events WHERE category = ? AND timestamp < ? LIMIT n)`), yielding to the loop between batches, in `src/events/store.ts` and `src/events/emitter.ts`; agree it first with the crash-recovery owner, because `emitter.ts` also replays the crash journal; add a test that a cleanup of a large synthetic store never blocks the loop for more than 1 s. Done: minion-ai #412 at `21d730cf09f`, ready for review, not merged (R5.6)
- [ ] T018 [US2] Owner decision on amendments A1–A4 ([research.md](research.md#amendments-proposed-for-the-owner-the-merged-spec-is-unchanged)); if accepted, amend `specs/167-gateway-hang-detector/spec.md` (ship rule gains P4 = T017 merged)
- [ ] T019 [US2] P1 (crash-recovery work, meta #1260 T005a): minion-ai #405 merged into `DEV` as `8a78c54f0e0` on 2026-12-10; confirm both P1 closing conditions hold; note that the gateway runs as a child of PID 1 (research R3) when checking the lease's owner identity

**Checkpoint**: when P1, P2, P3 (and P4 if accepted) hold, the gateway draft pull request can be marked ready. The owner merges it.

---

## Phase 5: US3 · Production rollout (priority 2)

**Goal**: both production services run the FR-A1 check and the 40 s grace, and so do their parked `-b` slots.

**Independent test**: FR-A3 step 6 shows the new values on every service.

- [ ] T020 [US3] Run the FR-A3 runbook (steps 1–7 in [spec.md](spec.md)) **only on the owner's explicit approval given at that time**, by the owner or someone the owner names; no agent runs it on its own

---

## Phase 6: Polish and cross-cutting

- [ ] T021 Gateway draft pull request checks green on the exact head; both full Linux Node shards via `gh workflow run ci.yml --ref feat/167-swarm-http-healthcheck` (its `secrets` job always fails on a manual run); `pnpm build` then `pnpm release:check` on the same head
- [ ] T022 [P] Run `node scripts/spec-index.mjs --check` in minion-meta and keep the meta pull request green
- [ ] T023 [P] Report outside spec 167: `extensions/agent-switcher/index.ts:38` builds a shell string from `peerId` and `targetAgent` (possible command injection), noted in the P2 list

---

## Dependencies

- Phase 1 → Phase 2 → US1 and US2 (in parallel).
- US1's merge depends on US2 (the ship rule).
- US3 depends on US1 merged and the owner's approval.
- T017 depends on T016's row counts only for sizing; it can start before them.
- T015 can run in parallel with T016 and T017.

## Parallel examples

- US1: T005, T008 and T009 touch different files.
- US2: T013, T015 and T017 are independent; T014 and T016 are both production reads and can go to the owner in one request.

## Implementation strategy

1. **MVP**: US1 proven locally (done except T011–T012), shipped as a draft pull request that says "DO NOT MERGE" until the ship rule holds.
2. **Ship rule**: US2's production reads go to the owner together; T017 lands as its own pull request.
3. **Rollout**: US3 on the owner's word.
