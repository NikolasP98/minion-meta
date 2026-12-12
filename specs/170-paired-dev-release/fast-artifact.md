# Private ARM64 Gateway artifact

The private Protopi fixture currently imports a complete ARM64 image before
it can start a candidate. Spec 170 allows a native builder to supply an exact
artifact while Protopi stays within the fixture resource budget. Keep the
canonical and production paths outside this experiment.

## Inputs and boundary

Accept the approved clean Gateway worktree and exact pinned base revision.
The reviewed lane accepts only the version-source path `src/version.ts` and
requires separately reviewed builder approval for its exact tree and archive. Reuse the verified base
image's lockfile dependencies, entrypoint and plugin UIs. Rebuild the complete
Gateway `dist` on a bounded native ARM64 runner with network access disabled
inside the build container. A lockfile, dependency, plugin UI, Dockerfile or
migration edit requires the full build path.

Package the generated `dist` as a single layer on that base. An opaque directory
entry replaces the whole prior output, including files that the changed build
removed. Record the base image, Gateway source revision, full candidate image
ID, and archive and layer digests. Transfer and load the one layer only when
the exact base is already in the private classic image store. A missing base
must fail closed.

The private paired journal still stages the unchanged qualified Hub artifact,
requires the same verified synthetic data and schema, and brackets authenticated
browser and callback smoke with the running pair's identities. The benchmark
uses a fixture-only gateway version suffix so its authenticated connection
can confirm the changed input independently of its image label.

## Measurements

Record agent CLI preflight, native runner queue, base pull, focused tests,
compile, packaging, transport, local import, startup, authenticated paired
readiness and rollback. Record an exact-repeat case with the same artifact
and skipped compilation and transfer where the candidate already exists.
Compare comparable Gateway phases to the fixed DEV workflow baseline and
keep paired smoke and rollback durations separate. Scope all receipts to the
private fixture. Item 127, exact repository gates and shared ownership
remain required for canonical activation.

## Native build receipt

The changed agent-worktree revision was
`4efd50e04ed0d807c42df92579caa4f4541408e2`. It adds a
`.s1-fast` version suffix only when the private fixture sets its synthetic
Gateway identity. The Hub revision stayed
`4c940acffc7a12b50e117d4a478b587dee076df8`. The pinned base Gateway
image was `sha256:10c300461caa86085aa698f7ce5c29639e0def2caf9ccd59a473badf039b8d34`
and the derived image was
`sha256:a792ec07d3355eda5b0ffbaf8b8d1c11de0b10d996eaa9458a7198c040297458`.
The native runner loaded the delta on its exact base and confirmed the
running image's build-info commit.
[Native job and timestamps](https://github.com/NikolasP98/minion-ai/actions/runs/49005475776/job/150731919079)

| Phase | UTC on 2026-12-12 | Seconds |
| --- | --- | ---: |
| Agent submission | 17:43:06.998 | — |
| Native job start | 17:43:16 | — |
| Builder preflight | 17:43:21.547–17:43:22.946 | 1.399 |
| Pull resident build base onto the cold runner | 17:43:23.263–17:45:34.958 | 131.695 |
| Focused version tests | 17:45:35.902–17:45:37.408 | 1.506 |
| Compile all Gateway output with existing base dependencies | 17:45:37.409–17:47:34.536 | 117.127 |
| Package and compress the derived layer | 17:47:36.099–17:47:36.932 | 0.833 |
| Verify native Docker load and exact commit | 17:47:36.935–17:47:39.566 | 2.631 |
| Job complete | 17:47:42 | — |
| Artifact download to the workstation | 17:48:29.609–17:48:40.562 | 10.953 |

The native runner reported 6,779 MiB available and used a 6,011 MiB,
two-CPU build cap with zero swap. Peak memory was 3,374,559,232 bytes
and the cgroup reported zero OOM kills. The output reused the base's
frozen pnpm dependencies and the existing runtime layers. The changed
case executed the complete compiler. The compressed delta was
14,763,951 bytes, 129.97× smaller than the 1,918,926,337-byte full base
archive. The native compile took 117.127 seconds against the historical
109-second comparable build step, giving 0.93× compile throughput and
a remaining 107.46× reduction to the 1.09-second compile target.
[Hosted DEV baseline](baseline.md)

## Review hardening

The physical measurements below belong to the original supervised run
reviewed at `fd43ad24e23b18b0a5bdcd30fb1d358e5732a711`.
The revised entry point checks a protected builder approval and bounded
archive lineage both before transfer and on the owned host. The normalized
Git path policy restricts this qualification to the exact version-source
tree. The version marker check is optional. A durable engine lease,
verified incumbent and alternate image, route and data checks precede stop.
Recovery retains unresolved effects and re-observes a restored prior
incumbent on the original synthetic state before settling. Lost acquire
or release replies use the same durable client nonce. A separate deadline
can stop the exact recorded slot despite a stranded transition lease. See the
[revised worktree runbook](../../ops/dev-pair/FAST-DEV.md).

## Physical Protopi receipt

The same agent worktree ran `fast-private.py apply` against Protopi on
2026-12-12 UTC. The command started at generation 1 on the synthetic A pair.
The changed B admitted at generation 2, rollback restored A at 3, the exact
same B admitted at 4, and its rollback restored the same A digest at 5.
Both B runs observed `2026.8.7+4efd50e.s1-fast` on the authenticated
Gateway connection from the exact Hub build. The observed ARM64 image,
serving container and Hub launch identity were stable through each smoke.
Browser RPC, accepted callback and denied callback passed in all four runs.
The guarded wrong-route probe before the baseline admission left pending
unchanged. Both rollbacks used the same synthetic SQL, GoTrue and LibSQL
identities and schema ledger `20261212120000`.
[Raw phase timestamps and runtime observations](evidence/private-fast-arm64.json)

| Worktree CLI phase | Changed apply (s) | Exact repeat (s) | First rollback (s) | Repeat rollback (s) |
| --- | ---: | ---: | ---: | ---: |
| Preflight | 2.309 | 2.675 | 0.903 | 0.889 |
| Inspect exact resident image and base | 0.423 | 0.481 | — | — |
| Transfer the compressed layer | 1.662 | Reused on host | — | — |
| Load and verify image | 1.496 | 0.789 | — | — |
| Stage | 1.309 | 1.726 | 0.515 | 0.777 |
| Stop old private slot | 1.978 | 2.174 | 1.994 | 1.538 |
| Start Gateway and wait for the owned socket | 1.838 | 1.800 | 1.794 | 1.422 |
| Authenticated pair smoke | 16.086 | 15.564 | 11.911 | 13.144 |
| CLI entry before preflight through journal admission | **27.320** | **25.455** | **17.118** | **17.771** |

| Operation | Start UTC | End UTC |
| --- | --- | --- |
| Changed apply | 17:59:45.398262 | 18:00:12.718510 |
| Changed rollback | 18:00:15.616036 | 18:00:32.733796 |
| Exact repeat apply | 18:00:36.212994 | 18:01:01.667755 |
| Repeat rollback | 18:01:04.566765 | 18:01:22.338025 |

The repeat reused the resident checksum-verified compressed layer with zero
uploaded bytes and reloaded it after rollback. Both applies reused the same
built Hub and the baseline image layers. The 1.07× difference in paired
admission time includes browser and callback timing variation. The initial
changed apply used a completed build, so its 27.320 seconds begins after
compilation, packaging and workstation download.

The cold runner needed 333.564 seconds from native build submission to the
workstation artifact. The changed Gateway's owned socket was observed at
17:59:56.632089 UTC, 1,009.634 seconds after submission, including fixture
setup and a recovered first import attempt. This observed Gateway
submission-to-socket interval was 0.77× as fast as the hosted 782-second
workflow. The workflows have different completion points. Hosted DEV
builds and publishes both architectures, then deploys through GHCR. The
native fixture builds only ARM64, transfers one dist layer to a warmed
private image store, and separately proves the authenticated pair. The
hosted ARM64 build-and-push step alone took 403 seconds. The independent
Gateway compile comparison above uses the matched `pnpm build` step.

The 1.662-second changed transfer was 114.2× faster than the earlier
189.799-second repeat transfer of the full archive. This compares two
different payloads and transfer conditions. The measured improvement is
transport, and the full source compile still needs a 107.46× reduction
to reach the 100× build target. [Full archive transfer receipt](s1-verification.md)

Protopi's five pre-pause admission measurements were 1,768–1,870 MiB
available against a 2,112 MiB minimum. After pausing only the named shared
DEV Gateway, five checks returned 2,385–2,432 MiB. The fixture used a
1,600 MiB parent cap, two CPUs, 1,024 PIDs and no swap. The cgroup reached
its memory cap during the run and reported zero OOM kills. The successful
profile includes downtime for the shared Gateway. Coexistence remains
unqualified.

The shared Gateway was paused at 17:57:16.122 UTC and healthy again at
18:02:34.261 UTC, an interval of 318.139 seconds. Its original container,
configuration, image, restart policy and volume identities matched. HTTP
health returned 200 and the WebSocket emitted `connect.challenge`.
The 19 unrelated workloads and rootful Docker daemon identities and health
matched their snapshots. The private drain and recovery cleared all owned
containers, networks, processes, live sockets, TCP listeners and active
units. One labelled synthetic DB volume was retained.

The native build and physical receipt qualify this source-only private
path. Dependency and migration changes still use the normal full build
path. Canonical and shared DEV activation remain subject to repository
ownership, compatibility and item 127 schema gates in Spec 170.
