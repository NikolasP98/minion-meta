# Quickstart: check spec 167 Part A

Everything here runs on a workstation. Do not run any of it on netcup or Protopi, and never
put the host Docker daemon into Swarm mode: the runner keeps Swarm inside a
docker-in-docker container. Run the commands from the `minion-ai` checkout of the Part A
branch.

## 1. Static check (also runs in CI)

```sh
pnpm exec vitest run --project=unit test/ci/gateway-stack-healthcheck.test.ts
```

Expected: every test passes. Change any health-check field in `deploy/swarm/stack.yml` and
the test fails, naming the service.

## 2. Fixture trials (SC-A)

Needs Docker and about 2 GB of free disk. The runner names its dind container
`spec167-hang-dind`; override it with `DIND=<name>`. Do not reuse another worker's container.

```sh
node deploy/swarm/hang-fixture/run-sc-a.mjs setup        # build the fixture, start dind, init Swarm inside it, deploy
node deploy/swarm/hang-fixture/run-sc-a.mjs freeze 3     # 3 busy-loop freezes
node deploy/swarm/hang-fixture/run-sc-a.mjs sigstop      # 1 SIGSTOP
node deploy/swarm/hang-fixture/run-sc-a.mjs boot-freeze  # optional: freeze right after the first 200
```

Each trial prints one JSON record and appends it to `deploy/swarm/hang-fixture/work/results.jsonl`
(fields in [data-model.md](data-model.md)). Expected: `"passed": true`. Freeze to
`unhealthy` is about 32–42 s, `unhealthy` to SIGKILL is 42 s, and freeze to answering is at
most 100 s.

The timings rest on Docker's timers, but a heavily loaded host stretches them. Record the
load the runner prints. If the 1-minute load is far above the CPU count, wait and run again.

## 3. Real gateway image

```sh
TRIAL_IMAGE=<local gateway image tag> node deploy/swarm/hang-fixture/run-sc-a.mjs real
# resume only the SIGSTOP part on an already-running real stack:
node deploy/swarm/hang-fixture/run-sc-a.mjs real-sigstop <measured boot ms>
```

The runner writes a synthetic runtime secret with a random token and a minimal
`minion.json` into `work/`, deploys `stack-real-image.yml` with a Valkey stand-in, and starts
an authenticated probe. It records boot (container start to the first `health` RPC) and
then stops the `minion-gateway` process (PID 1's child, see research R3).

Expected: `real-boot` reports `startToFirstRpcS` and `startToHealthyS`, and `real-sigstop`
passes with a bound of 100 s plus the boot.

## 4. Clean up

```sh
node deploy/swarm/hang-fixture/run-sc-a.mjs cleanup   # removes only the runner's dind container and its volume
```
