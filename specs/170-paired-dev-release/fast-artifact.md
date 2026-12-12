# Private ARM64 Gateway artifact

The private Protopi fixture currently imports a complete ARM64 image before
it can start a candidate. Spec 170 allows a native builder to supply an exact
artifact while Protopi stays within the fixture resource budget. Keep the
canonical and production paths outside this experiment.

## Inputs and boundary

Accept a clean Gateway worktree, an exact pinned base revision and one
descendant revision whose changes stay under `src/`. Reuse the verified base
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
