# Release baseline on 2026-12-12

The timestamp boundaries below use GitHub Actions job/step metadata and restricted build
logs, Vercel deployment metadata and build logs, and read-only Protopi observations.
All wall times are seconds unless otherwise indicated. No production service or data
plane was contacted during measurement. Production timings describe historical runs.

## Gateway paths

| Path and source | Image step arm64 / amd64 | Run start to manifest ready | Run wall | Host pull decision / activation / HTTP / WS |
| --- | ---: | ---: | ---: | ---: |
| DEV [48943782678](https://github.com/NikolasP98/minion-ai/actions/runs/48943782678), `775811576a46df3d946cde00bcd71e129c8dd086` | 403 / 515 | 606 | 782 | 80 / 20 / 2 / 18 |
| DEV [48854717998](https://github.com/NikolasP98/minion-ai/actions/runs/48854717998), `0b263bff9e34bdada581b365d16d7752f56a7024` | 313 / 550 | 637 | 788 | 49 / 19 / 2 / 18 |
| DEV [48729218522](https://github.com/NikolasP98/minion-ai/actions/runs/48729218522), `6efb754321c22d2f7d3062e27ed72b69512f4697` | 304 / 449 | 519 | 682 | 47 / 18 / 23 / 18 |
| PRD [47748127518](https://github.com/NikolasP98/minion-ai/actions/runs/47748127518), `929722ec91e9a797a4a98579cbee56726dd059f5` | 10 / 8 | 74 | 80 | Separate run |
| PRD [43524329164](https://github.com/NikolasP98/minion-ai/actions/runs/43524329164), `834ddc4a6b06433ed1b1c632b5eb3830db595209` | 299 / 429 | 511 | 517 | Separate run |

Run wall is API creation to last update. Manifest ready is the end of the create/push
step. The DEV GHCR pull-decision step includes SSH, image transfer/decompression and digest
comparison. Activation includes a second exact pull, architecture and recovery-floor
verification, container recreation and checks. They are bounded step timings. The APIs
do not expose independent wire-byte or pure restart duration for those steps.

Latest DEV began 06:51:15Z. Manifest ready was 07:01:21Z. The Protopi job began 07:01:49Z,
with the compatibility job configuring the skipped protocol-gate path just before it.
The incumbent container was created at 07:03:32.798Z and started at 07:03:32.850Z. The
deployment step completed at 07:03:48Z. HTTP and WebSocket checks ended at approximately
07:04:08Z. The WS job received 101 and `connect.challenge` from SSH and from the GHA runner
and did not authenticate a Hub session or call application RPC. Local-build was skipped.
[Latest DEV deploy log](https://github.com/NikolasP98/minion-ai/actions/runs/48943782678/job/150537723183)

Latest DEV BuildKit imported the per-arch cache and reused tool/base layers. It executed
dependency install (arm64 25.2s, amd64 37.5s), `pnpm build` (109.0s, 115.2s) and bundled
extension UI (20.1s, 22.9s). Image + cache exports overlapped. From first image export to
end of the build/push step cost approximately 91s arm64 and 172s amd64. The short PRD run
shows `CACHED` for install, source copy, `pnpm build` and extension UI on both platforms,
with image-layer push/export still recorded. This is compiled-layer reuse and fresh image
publication. There is no changed-source compile timing in those 8–10s. The older PRD
arm64 path reused dependency install (and materialized its cached layers) but executed
`pnpm build` in 110.3s. The logs prove cache hits and misses, without proving which prior
deployment first produced the cached bytes. The sampled PRD workflow and Dockerfile at
`929722e` did not pass or declare a `GIT_COMMIT` build argument. The later DEV workflow
at `7758115` passed it into the compile layer for runtime identity. This input difference
also prevents treating the historic cross-run cache result as a controlled DEV comparison.
[PRD workflow at the sampled head](https://github.com/NikolasP98/minion-ai/blob/929722ec91e9a797a4a98579cbee56726dd059f5/.github/workflows/docker-release.yml)
[DEV arm64](https://github.com/NikolasP98/minion-ai/actions/runs/48943782678/job/150534736586),
[DEV amd64](https://github.com/NikolasP98/minion-ai/actions/runs/48943782678/job/150534736569),
[cached PRD arm64](https://github.com/NikolasP98/minion-ai/actions/runs/47748127518/job/146394625111),
[older PRD arm64](https://github.com/NikolasP98/minion-ai/actions/runs/43524329164/job/132226356722)

| Separate PRD deploy | Run wall | Swarm update step | Image run complete → deploy run created |
| --- | ---: | ---: | ---: |
| [47748297216](https://github.com/NikolasP98/minion-ai/actions/runs/47748297216) | 444 | 394 | 2 |
| [47466359903](https://github.com/NikolasP98/minion-ai/actions/runs/47466359903) | 500 | 444 | unpaired sample |
| [43525460326](https://github.com/NikolasP98/minion-ai/actions/runs/43525460326) | 488 | 437 | 3 |

PRD Swarm update includes per-service staging, artifact pull and verification. The job
metadata groups those operations. There is no direct PRD host transfer split or paired
runtime test here. Image-run creation to separate deploy completion was 526s and 1,008s
in the two matched PRD samples.

## Hub paths

| Sample | GitHub wall / check-and-build job | Vercel deploy creation → ready | Build start → ready | Output publish step / cache upload |
| --- | ---: | ---: | ---: | ---: |
| PRD `master` `4c940acffc7a12b50e117d4a478b587dee076df8`, [48729740374](https://github.com/NikolasP98/minion_hub/actions/runs/48729740374), `dpl_FPRgewD4uhnnijMKnJsxtpeKNnWA` | 1,236 / 305 | 209.1 | 207.8 | 7.3 / 4.4 |
| PRD `master` `7e0d1e11c928c306dd0ca02f3419659b4088e8da`, [48503332056](https://github.com/NikolasP98/minion_hub/actions/runs/48503332056), `dpl_DkBAs99uWHgeWT8WifWKAsAXN5fv` | 1,334 / 344 | 234.9 | 234.0 | 7.0 / 6.4 |
| Canonical DEV `dev` `b2a39b43d569e38535f23eddc8ddc5992e45fa12`, `dpl_GPNrSyi9C9DdtpWR8UFjn78v9AaA` | historical CI not sampled | 151.1 | 144.5 | 18.4 / 3.7 |
| Preview `8417b5bc61aeb4a72eed49dba38b4c86c87af0e7`, [48584937046](https://github.com/NikolasP98/minion_hub/actions/runs/48584937046), `dpl_B4rANBNKbowHdDZdSYZYP7fMiBRt` | 2,655 / 277 | 219.4 | 218.3 | ready metadata only |
| Preview `f7601a4d68e03f05b7a47b996a967a46f10e120c`, `dpl_dSCf8YnvMew78ssz31YSXGxswRy9` | not matched | 294.6 | 291.2 | ready metadata only |

Latest PRD Hub Vercel restored the previous build cache, installed seven packages in
0.338s, recorded one migration with about 0.2s from apply log to completion, then ran
the full SvelteKit build. The prior PRD sample restored cache, installed six packages in
0.479s and applied zero migrations. The canonical DEV sample restored cache, installed
four packages in 0.328s and skipped migrations. Cache creation/upload continued after
deployment completion. On latest PRD and historical canonical DEV, Vercel recorded alias
assignment in 0.23s and 0.94s after ready. This is control-plane assignment. No external
restart or browser pairing duration can be inferred from it. Latest PRD CI and Vercel
start nearly simultaneously after merge, so do not add their wall times. Use
`vercel inspect https://devhub.minion-ai.org --logs` and the immutable deployment IDs
to reproduce the provider phases with project access.

## Review and approval time

Sampled release deploy jobs do not reference a protected GitHub environment. GitHub
reviews returned no submission timestamps for Gateway PRs 417, 390 and 369 and Hub PRs
849 and 847. Approval-to-merge latency is unobservable. Recorded PR-open to merge
was 33m46s, 26h16m38s, 76h45m12s for the Gateway sample and 21h53m31s, 27m27s
for Hub. This includes all PR waiting and implementation time. It does not measure a
human's approval latency. The clean merge-to-pipeline trigger gap was roughly 3s
in the latest Gateway and Hub samples.
[DEV PR](https://github.com/NikolasP98/minion-ai/pull/417),
[PRD Gateway PR](https://github.com/NikolasP98/minion-ai/pull/390),
[Hub PR](https://github.com/NikolasP98/minion_hub/pull/849)

## Throughput calculations

- Matching PRD image phases show 29.9× arm64, 53.6× amd64, and 6.46× for the full
  image workflow (517/80). These are cross-run observations with different inputs.
  They do not establish a compile speedup. A 100× equivalent for each is 2.99s, 4.29s
  and 5.17s. The fastest observed times remain 3.34×, 1.86× and 15.5× above those targets.
- From latest DEV's 109s arm64 `pnpm build`, 100× changed-source throughput requires
  1.09s with the same output and test contract. 100× for its full 403s arm64
  build-and-publish phase would require 4.03s under the same output contract. The
  historical 10s PRD cache-hit step has a different input and reuse scope.
- Worst observed Gateway DEV wall was 788s. The 7.88s one-hundredth comparison applies
  to that historical Gateway-only workflow. Its image phase and its 18s WS probe each
  exceed that figure. A paired-promotion budget requires a new measurement. Worst
  observed matched PRD overall was 1,008s. Worst sampled Hub
  branch check-to-build CI wall was 2,655s, with QA starting 24 minutes after run
  creation. Worst Vercel ready duration was 294.6s, yielding a 2.95s same-denominator
  target.

## Paired promotion measurement

The admission rehearsal uses disposable DEV aliases and two synthetic targets. Start
the wall clock at controller receipt of the exact pair's submitted request, before
queueing and preflight. Finish when both aliases externally read back the same admitted
generation and an authenticated browser HTTP/API, WebSocket RPC and Gateway callback
prove the final pair. Include any queue dwell, fencing, retries and verification in wall
time. Record phase timestamps for saturated or parallel work without summing overlapping
phases as wall time. The paired denominator is currently pending.

Compare like-for-like runs with the same scope, output and required evidence per input
class. Record the exact pair, target architecture/ABI, fixture state and schema effects,
effective flags, pinned images/toolchain, runtime package closure, output/transfer
digests and tests. A clean build, identical-input reuse and alternate adapter are
separate result classes. Cold means empty build and package cache roots for the named
inputs, with any unavoidable platform cache labeled. Warm means the populated,
enumerated cache from that input class, with a verified artifact check for reuse.
Record queue/preflight, build, publication or explicit zero publication, transfer,
staging, activation/rollback and paired smoke as separate phases. Capture failures
with the observed destination and final disposition. Run this qualification before
canonical activation.

| Qualification cell | Status |
| --- | --- |
| Full chosen arm64 artifact cold and warm for base, source, dependency and migration changes | Pending. Local and single-module timings below cover narrower outputs. |
| Exact OCI/prebuilt transfer and verified same-output reuse | Pending. Historical BuildKit hits and cached-image startup do not measure this transfer. |
| End-to-end paired admission and authenticated final proof, cold and warm | Pending. A Gateway-only rollout does not supply this denominator. |

## Controlled build matrix

For each repo pin base commits, toolchains, package/store and image cache roots, and
the committed input diff. Collect first build in a clean output directory, next build
with warm dependency/framework state, and two timed repeats. Repeat on a resource-bounded
arm64 build host, measuring RSS, CPU, swap, disk transfer, and incumbent health.
Use isolated synthetic data for migrations and store its ledger fingerprint.

| Input | Change applied | Run and verify |
| --- | --- | --- |
| Unchanged | Identical source, dependency, migration, config, platform and toolchain | Compare clean release build to rerunning the exact same command. Measure separate digest lookup, transfer and qualified exact-artifact reuse. |
| Source-only | One meaningful gateway handler and one Hub component or route string, unchanged locks/migrations | Measure real incremental watch recompilation/HMR to visible result and re-run full immutable build on each schema-safe fixture. |
| Dependency-only | Add or bump one actual direct package and regenerate its lock | Time frozen install with cold and warm caches, then compile as a separate phase. Confirm unaffected cache safety and native target ABI. |
| Migration-only | Add one benign SQL change plus intentional synthetic seed coverage | Time migration file inventory, pending apply, no-op reapply, and Hub build independently. If the gateway has no matching SQL change, record it out of path. Verify previous pair's schema compatibility and new DB generation. |

Current workspace trials use Gateway head `775811576a46df3d946cde00bcd71e129c8dd086`
and Hub head `4c940acffc7a12b50e117d4a478b587dee076df8`, in disposable x86_64 clones.
Cold Bun install took 55.7s, repeat 0.079s. The isolated gateway pnpm install downloaded into
an empty store but failed at 138.7s on host libvips detection and missing node-gyp. Reusing
that store with `SHARP_IGNORE_GLOBAL_LIBVIPS=1` passed in 9.38s. The Gateway source build
took 143.8s with the installed dependencies. Hub Vercel adapter local trial reached Vite
SSR/client compilation after 67s and was interrupted while tracing outputs after over
6m at ~5.9 GB RSS. It cannot be counted as a complete build or compared to Vercel ready time.

## Runtime and host

Protopi is a four-core aarch64 Docker 29.3 host. Initial `free -m` showed 8,058 MiB
total RAM, around 2,127 MiB available, and all 2,047 MiB swap occupied. The incumbent
running image ID was `sha256:10c300461caa86085aa698f7ce5c29639e0def2caf9ccd59a473badf039b8d34`
with release digest `sha256:06c0282f76b6103625c493bccd767f2c0049602c2537ef40feaa3dd7a438ad20`.
The OCI source revision matched the DEV run. Docker health was healthy and /health
returned 200. /healthz and /readyz returned 503. The resident gateway was close to
528 MiB. Observations exclude any customer state or credentials. The exact arm64 image
ran `minion.mjs --version` without a pull. Synthetic bare-start attempts in network-none
containers at 768 MiB and 1 GiB hit a V8 heap limit. Resource admission for a complete
candidate remains distinct from the image's presence.

By default the Supabase CLI publishes ports on all interfaces. Its pinned version lets
the QA operator supply a bridge using `--network-id`. A dedicated bridge on Protopi
set `com.docker.network.bridge.host_binding_ipv4=127.0.0.1`. A disposable port-binding
probe and inspection of actual QA containers both confirmed loopback-only publication.
REST and Auth use internal listeners. Kong port 54421 and Postgres port 54422 published
on 127.0.0.1 only. The item-scoped project is `minion-hub-item136-qa`, with an expiry
timer. This is not a public browser endpoint and does not authorize exposing the
default local credentials. [Pinned Supabase CLI](https://github.com/supabase/cli/blob/v2.101.0/apps/cli-go/internal/start/start.go)

### Synthetic paired runtime

The [sanitized manifest](evidence/synthetic-pair.json) pins both revisions, immutable
gateway identity, Hub dev-server inputs, local database ledger and browser/RPC results.
A minimal fresh-config arm64 container on Protopi reached HTTP health in 8s and returned
authenticated `health` RPC in 15s with a 620 MiB cgroup peak. It used an existing exact
arm64 image and no registry transfer. Its readiness path differed from the incumbent's
and the run disabled plugins and channels. This is an exact-artifact startup result.

The Protopi QA stack has 151 applied Hub migration IDs through `20261212120000` and
zero pending migrations. Its initial bootstrap ran in 3.43s and registered the applied
historical files from the repo. A 0.36s repeat applied zero migrations. The synthetic seed
created 11 orgs and 26 GoTrue users in roughly 5.69s. The Hub gateway bootstrap added
11 gateway rows, 39 persona links and 25 synthetic agents via real
`agents.create` calls.

A scoped SSH tunnel carried the local Hub's private DB/API traffic to Protopi and the
browser's loopback WebSocket traffic to the test Gateway. The synthetic browser
session mounted `/en/home` (“My Agent · MINION”), received the challenge, authenticated
the socket, and completed `health`, `agents.list`, `sessions.list` and other RPCs listed
in the manifest. The gateway container reached Hub via the reverse SSH tunnel.
`/api/internal/channels/resolved` returned 200 with the fixture identity and 401 for an
unauthenticated request. The receipt records HTTP status without a parsed projection
or a second Gateway trace. The candidate service was temporary and Supabase had a
09:13Z expiry. The [replay contract](contracts/replay.md) gives reproducible source checks
and makes fresh scoped runtime evidence an activation gate. This receipt establishes
loopback smoke only.

### Additional local build evidence

| Case | Initial build | Repeat | Scope |
| --- | ---: | ---: | --- |
| Gateway base | 143.75s | 92.72s | Full `pnpm build`, clean outputs on both runs, no container/export |
| Gateway source-only | 94.74s | 93.69s | Same command and pinned lock, changed health handler message |
| Gateway dependency-only | 123.33s | 89.41s | Full clean-output `pnpm build`. Adding direct dev dependency `is-number@7.0.0` took 5.84s with a populated package store. |
| Hub base | 101.39s | 98.39s | Full `bun run build`, Node 22, adapter-node via `DESKTOP=1`, includes client boundary checks |
| Hub source-only | 117.68s | 154.04s | Same adapter-node build, one visible login translation changed with the same lock. |
| Hub dependency-only | 84.17s | 81.91s | Same adapter-node build. Adding direct dev dependency `is-number@7.0.0` took 0.777s with a populated package store. |
| Gateway main entry watch, source-only | 7.057s | 7.379s | File write to group B rebuild. Cold group B start through first output was 8.298s including process startup. Verified the final output carries the new message. |
| Hub migration runner | 3.43s | 0.36s | Protopi synthetic DB bootstrap. The repeat was a no-op. |
| Hub migration-only | 0.111s | 0.114s | One additive synthetic schema/table fixture applied once, repeated as a no-op, then removed with its ledger row. Original fixture schema and ledger restored. |
| Hub HMR | 1.605s | 0.899s | File write to changed DOM marker in the same loaded browser document. Two edits on a running Vite server with hot dependency cache. |
| Protopi arm64 single-file transpile, source-only | 0.038s | 0.031s | Bun `build --no-bundle` on the real health handler, 128 MiB/0.5 CPU scope. Original file took 0.033s/0.031s. Observed repeat produced the same hash, with a different hash across edits. |

The HMR and single-file rows cover narrower outputs than a build or OCI receipt. The Protopi transpile uses no app bundle or native dependency linking. The successful local Hub build targets adapter-node. The Vercel adapter local run on Node 26
was interrupted at 473.81s with tracing incomplete. The node build figures therefore cover
a deployment alternative and have a different packaging denominator. The changed dependency was
used to invalidate inputs without changing application behavior. All full x86_64 runs used
installed dependencies, and some overlapped in the same workstation. These are single-machine
first/repeat timings, with no claim of an empty OS page cache or statistically independent
samples. The isolated stores used for baseline installs were cold. The source, dependency and
migration edit timings use populated stores. Full-input, cold/repeat arm64 and external artifact
transfer remain open once a builder with enough sustained headroom is assigned. During paired
smoke Protopi had 1,610 MiB available and no free swap. The Docker build sets a 12 GiB heap
ceiling. A fixture runtime, single-file benchmark or light local dev build cannot set a
safe full-bundle limit for the host.

The two Gateway
source-only full builds differ by 1.01× and take about 94s. The base cold-to-repeat
Gateway full-build observation was 1.55×. No changed-source incremental result is
implied by either ratio. On the watch path, the same main-entry scope
showed 1.18× and 1.12× relative to cold start. Its 100× threshold would be 0.083s, so
the fastest observed changed rebuild remains about 85× above that partial-build threshold.

For this round the source fixtures changed the Gateway health-handler log message and prefixed
`login_title` with “Fixture” in Hub's English messages. The dependency fixtures ran
`pnpm add -Dw --save-exact is-number@7.0.0` and
`bun add --dev --exact is-number@7.0.0`, respectively, then timed their named build script.
The Gateway watch repo used `pnpm baml:generate` followed by
`TSDOWN_GROUP=b pnpm exec tsdown --watch` with a 4 GiB V8 heap. The migration-only fixture
used the existing Hub runner against the isolated Protopi QA project, applied once and was
removed after verifying the repeat was a no-op. The clean exact fixture still reported 151
migrations, 11 organizations and 26 users after a second seed. Organization RLS was enabled
and the anonymous database role could see zero organizations.

Gateway general CI at the latest DEV SHA took 1,171s in parallel with Docker release.
The artifact job ran 147s and the longest test shard ran 969s. General CI was still
active when the Gateway deploy finished. Its result is separate evidence required for
canonical candidate qualification.
[Gateway DEV CI](https://github.com/NikolasP98/minion-ai/actions/runs/48943782963)
