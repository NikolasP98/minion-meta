# Data model: spec 167 Part A

Part A adds no stored data. It has two structured things: the lifecycle settings that the
static test compares, and the trial record that the SC-A runner writes.

## Lifecycle settings (per gateway service)

Compared field by field by `test/ci/gateway-stack-healthcheck.test.ts`. Three places must be
equal: `deploy/swarm/stack.yml` (`gateway-default`, `gateway-faces`),
`deploy/swarm/hang-fixture/stack.yml` (`gateway`) and
`deploy/swarm/hang-fixture/stack-real-image.yml` (`gateway`). The test also compares the
fixture with the spec's literal values.

| Field | Value | Source |
|---|---|---|
| `healthcheck.test` | `["CMD","curl","-fsS","-m","4","-o","/dev/null","http://127.0.0.1:18789/health"]` | FR-A1 |
| `healthcheck.interval` | `10s` | FR-A1 |
| `healthcheck.timeout` | `5s` | FR-A1 |
| `healthcheck.start_period` | `120s` | FR-A1 |
| `healthcheck.retries` | `3` | FR-A1 |
| `stop_grace_period` | `40s` | FR-A2 |
| `deploy.restart_policy` | `condition: any`, `delay: 10s`, `max_attempts: 3`, `window: 2m` | unchanged production value |

Validation: a difference in any field, in any of the three files, fails the test. A
service missing from the production file fails the test too.

## Trial record (`deploy/swarm/hang-fixture/work/results.jsonl`)

One JSON line per trial. `work/` is git-ignored because it also holds the synthetic token.

| Field | Meaning |
|---|---|
| `trial` | `freeze`, `sigstop`, `boot-freeze`, `real-boot` or `real-sigstop` |
| `stoppedProcess` | `real-sigstop` only: the process stopped (`minion-gateway`, PID 1's child) |
| `freezeToUnhealthyS`, `unhealthyToSigtermS`, `unhealthyToSigkillS`, `freezeToSigkillS` | Times from Docker's event stream for the old container |
| `exitCode` | The old container's exit code (`die` event) |
| `freezeToNewStartS`, `freezeToAnsweringS` | Times to the replacement's `start` event and to its first answer (fixture: `/health`; real image: first authenticated `health` RPC) |
| `probeStartsBeforeUnhealthyS` | Start times of the health probes around the freeze (`exec_start: curl` events) |
| `pass.*` | `replaced`, `newStartsAfterOldExit`, `exit137`, `sigkillAtLeast40sAfterUnhealthy`, `answeringWithinBound` |
| `boundS` | 100 s; for the real image, 100 s plus the measured boot |
| `load`, `cpus` | Host load averages and CPU count when the trial ended |

## State transitions of a frozen task (as measured, R2)

`running (healthy)` → freeze → 3 failed probes (about 32–42 s) → `unhealthy` → SIGTERM
(+2 s) → SIGKILL (+40 s grace) → exit 137 → restart delay (10 s) → new task `starting` →
first 200 → `healthy`.
