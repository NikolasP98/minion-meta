# S1 Protopi fixture qualification

The live trial below is historical evidence for
`465e0976d0c89e0285d800d67fe53e1c1768cdaf`. Independent review matched the retained
archives, browser/callback traces, original journal, schema ledger and phase
timestamps. These observations predate the guarded launcher, dependency archive,
and independent running-slot readback. Initial A logged a boot hydration failure
and later passed its callback probe. See the
[S1 review disposition](s1-review-disposition.md) for the revised proof and open gates.

S1 uses the [worktree entry point](../../ops/dev-pair/README.md) from Spec 170
at merged meta commit `0348a007aa8475c18dcb6b457de72b6707b966d5`. This trial covers
the private two-slot fixture. The PR targets `minion-meta:dev` and adds no writer
to the incumbent, CI deploy path, or Vercel.

## Exact inputs

| Role | Base, requested and integrated | Git tree | Executed artifact |
| --- | --- | --- | --- |
| Gateway | `775811576a46df3d946cde00bcd71e129c8dd086` | `748e1603ee9b5637bff2fe75b98f393e9fde5546` | Cached Protopi OCI image `sha256:10c300461caa86085aa698f7ce5c29639e0def2caf9ccd59a473badf039b8d34`, verified embedded config and revision label. |
| Hub | `4c940acffc7a12b50e117d4a478b587dee076df8` | `639e7d6e20adbfee17581aec8b390c826f82db8b` | Adapter-node output from `DESKTOP=1 bun --env-file=.env.s1 run build`, Node 22.23.1 and Bun 1.3.4. Packaged `build/` archive SHA-256 `7ca7d633dd4372e6885cdfa1a76a2bee6dab1c413a242053bfa1985755755311` (32,290,899 bytes). |

The source preflight ID was
`2c70fc1c8e10b21a37ff6550ce98555c92c18b6d8d55280aefb518b4c65d784d`.
These inputs are a no-change control. The Git tests separately exercise a
changed committed worktree, a dirty tree and a merge conflict. The workspace
preflight and artifact stage perform no changes to either repository.

The Hub build passed its bundled client boundary and canary checks. An initial
empty-environment build failed because two pinned static public PostHog keys
were absent. The successful run supplied the Hub's synthetic QA environment
in an unshared network namespace. The Vercel adapter was outside this trial.

The focused exact-source checks ran in offline namespaces. Gateway Vitest
passed 25 channel hydration and channel health monitor tests. Hub Vitest passed
44 tests for the DEV backend guard, identity authority and password login.
These checks cover the scoped fixture trial. The full exact-pair repository
checks remain part of canonical admission.

## Historical Protopi build and transfer

UTC on 2026-12-12. Each build start was taken immediately before invoking the
build entry point. Transfer timing covers `scp` of the same archive on the same
tunnel direction and does not include archive creation or hash verification.

| Phase | Start | End | Seconds | Result |
| --- | --- | --- | ---: | --- |
| Gateway arm64 clean output, populated dependencies | 07:50:58.426831 | 07:51:48.874056 | 50.447 | V8 heap exhausted in tsdown group A. |
| Gateway arm64 repeat in same workspace | 07:51:48.883299 | 07:52:35.297146 | 46.414 | Same failure before a complete artifact. |
| Hub adapter-node build and client gates | 07:59:30.229121 | 08:02:02.666541 | 152.437 | Passed, synthetic environment. |
| Protopi OCI export and zstd compression | 07:54:49.758841 | 07:56:16.774361 | 87.016 | 1,918,926,337-byte archive. |
| First OCI transfer | 07:56:20.709103 | 08:01:10.656162 | 289.947 | Archive verified. |
| Repeat OCI transfer | 08:01:14.746633 | 08:04:24.545654 | 189.799 | Same bytes and SHA-256. |
| B fixture admission with operator smoke | 08:04:49.755526 | 08:05:53.522252 | 63.767 | Browser and callback observed, journal at 2. |
| Restore and recheck A | 08:05:53.638482 | 08:06:29.509541 | 35.871 | Browser and callback observed, journal at 3. |

The native trial used a prepopulated dependency tree, arm64 Node 22.22.2, pnpm
10.29.3, one CPU, a 768 MiB Node heap, and a 1,180 MiB cgroup limit with no
additional swap. The cgroup peaked at 1,237,319,680 bytes. The 1.087× ratio is
time-to-failure only. A follow-up increased the heap to 896 MiB under a
1,300 MiB cgroup cap. It aborted in group A after 58.624 seconds and recorded
zero cgroup OOM kills. The host comparison found the same 24 workload
identities and healthy Gateway incumbent.

The trial's cached image can be instantiated without publishing it. Archive
transfer and artifact verification measure exact reuse. Both copies matched
`0738c5e5073d1c034245f12e2ed5f5c275dfb7471759440e99250e4d54aaad87`, and the
archive's embedded arm64 OCI config recomputed the image ID. The repeat transfer
was 1.528× as fast by duration (6.62 vs. 10.11 MB/s, decimal), with no cache flush
or throughput attribution. B admission and A recovery include operator time
after readiness and use the already built local artifacts. The registry
pipeline and Vercel remain separate measurements.

The Protopi build used `docker run --network=none --cpus=1 --memory=1180m
--memory-swap=1180m` with the exact cached image and read-only mounts for a
`git archive` from the pinned Gateway revision and the pnpm 10.29.3 npm tarball.
Inside the container the workspace started with no `dist`. It linked the image's
populated `/app/node_modules`, unpacked pnpm in a temporary directory, set
`NODE_OPTIONS=--max-old-space-size=768` and ran `timeout 360 pnpm build` twice in
the same workspace. Artifact transfer used `docker image save` piped into
`zstd -T1` on Protopi and two workstation `scp` reads of the same archive.

## Native ARM64 compile follow-up

The [native receipt](evidence/native-arm64-s1.json) records three successful
full `pnpm build` runs on a dedicated GitHub-hosted ARM64 runner. The runner
used two CPUs, a 6,018 MiB container cap, a 4,096 MiB V8 heap and the same
immutable dependency image. Each run regenerated 2,652 output files with
preinstalled locked dependencies. [Native runner and output verification](https://github.com/NikolasP98/minion-ai/actions/runs/48951460802)

| Compile scope | Seconds |
| --- | ---: |
| First clean-output build | 111.673 |
| Unchanged repeat | 105.001 |
| One source-file edit, repeated full build | 105.331 |

The source-only repeat was 1.060× faster than the first compile. Measured
against the 1.09-second 100× target derived from the historical 109-second
DEV arm64 compile, it remains 96.6× over target. Each case regenerated
outputs. Dependency-empty and changed-dependency runs, migration-only effects,
OCI packaging and publish, and hosted paired smoke have distinct boundaries.
The 1.528× same-archive transfer ratio remains a transfer measurement.

## Synthetic runtime and rollback

The [sanitized receipt](evidence/s1-protopi.json) binds both staged artifact
hashes and source inputs to the private runtime observations. A and B reused
the same Hub and arm64 binaries with separate Gateway containers, independent
synthetic principals and disjoint org/token/Telegram records. Both callbacks
returned one exact expected projection. Anonymous and mismatched Gateway
identities returned 401. The Gateway boot log also reported the expected
single hydration account for B and for the restored A.

The workstation browser used Hub password authentication over an SSH loopback
fixture and loaded the regular `/en/home` route. It observed each slot's challenge,
protocol 3 connection, Gateway version `2026.8.7+7758115` and successful `health`,
`agents.list` and `sessions.list` RPCs. Each user could select their own org (200)
and was refused the other org (403) and its Gateway token (404). The synthetic
personal agent is absent from the Gateway container and the incidental
`skills.status` RPC returned an error. Hosted HTTPS/WSS is outside this proof.

The journal refused a mismatched slot and preserved pending state. Its local
generation advanced from 0 to 1 for A, 2 for B and 3 for restored A after the
operator applied and observed each slot. The fixture's one-Gateway-at-a-time
rehearsal kept shared DEV running throughout. Local recovery tested the previous
artifact pair with the same data and ledger identity. External route changes,
concurrent open socket fencing and crash recovery after distributed writes
remain S3 work.

The dedicated project `minion-hub-item136-s1` ran Auth/SQL on Protopi loopback
55421/55422 and LibSQL inside the Hub worktree. The pinned QA bootstrap restored
its baseline, applied 64 newer PostgreSQL migrations and seeded its fixture
matrix. Repeat PostgreSQL migration applied zero; the 151-version ordered
ledger digest stayed identical at `20261212120000`. The named effects checked
were both Gateway and owner columns on `channels` and enabled RLS on
`channels` and `organization_members`. Repeating seed kept the same two
principal-to-Gateway assignments, and both rows remained after rollback.
The two historical migration-version collisions and legacy LibSQL missing-table
warnings remain visible. Item 127 needs to supply the authoritative
schema-effect and repair-marker contract for S2. The trial applied no schema
rollback.

Protopi had 1,864 MiB available and no free swap at baseline. During the A
fixture, the Gateway used about 315 MiB, the new PostgreSQL and Auth containers
used about 100 and 19 MiB, and 1,374 MiB remained available. Before and after
inspection found the same 24 running incumbent/unrelated containers and
images. Shared DEV Gateway `ca5a20ae0773` stayed healthy with the same image and
start time `2026-12-12T07:03:32.850309823Z`. The trial's Gateway, Supabase, Hub,
and tunnels were stopped, and Supabase kept only its disposable synthetic
volume backup.

S1 keeps the hosted runtime, successful full arm64 matrix and complete
exact-pair repository gates open. S2 is gated on item 127, including the
separate reviewed reader, schema incompatibility and safe fallback proofs.
S3 requires disposable proof of single writer, generation fences, recovery
and rollback, followed by approval for any shared DEV or Vercel activation.

The re-review guard check at 08:32:45–08:32:47 UTC on December 12, 2026
measured 1,841–1,844 MiB available on Protopi and zero free swap. The revised
provisioner reserves 2,112 MiB for the capped pair and host headroom. It also
requires a fresh fixture volume inventory. The retained synthetic
`supabase_db_minion-hub-item136-s1` volume remains intact. The revised
two-slot replay requires adequate headroom and a fresh disposable volume.
No Protopi service was started or changed for this follow-up.

## Native ARM64 runtime follow-up

The isolated replay uses a disposable Ubuntu 24.04 ARM64 GitHub Actions VM
with two CPUs and 7,905 MiB of RAM. The fresh Docker daemon had no containers
before the drill. Its operator-configured `item136fixture.slice` set
`memory.max=1677721600`, `memory.swap.max=0` and `cpu.max=200000 100000` before
startup. These limits inherit through container creation. The Hub build ran
separately in a private network namespace before fixture provisioning.

The source inputs were Gateway `775811576a46df3d946cde00bcd71e129c8dd086` and
Hub `4c940acffc7a12b50e117d4a478b587dee076df8`. Docker verified the exact
`linux/arm64` Gateway OCI config
`sha256:10c300461caa86085aa698f7ce5c29639e0def2caf9ccd59a473badf039b8d34`
and its revision label. Hub used Node 22.23.1 and Bun 1.3.4. The native Hub
compile from 08:52:38.220Z to 08:54:46.267Z took 128.047 seconds and produced
archive SHA-256 `8e4ef4865a035a04686298760ccf7ec195c450caab90f8f9482c1c0d22bab0c9`
after packaging. That is a separate compile measurement from OCI transfer
and fixture replay. [Native run 48954284570](https://github.com/NikolasP98/minion-ai/actions/runs/48954284570/job/150568509725)

The 08:55:07.398Z–08:55:17.786Z timeout drill used the real provisioning worker
and its `ExecStopPost` path with an eight-second deadline. Its CLI substitute
created one real project-labelled container and blocked. Kernel readback
placed the container in
`/item136fixture.slice/docker-ffa890170627a25889002cdb1d5b6c4a9e180d2c876bb50202cd37c3217519cc.scope`.
Systemd recorded `timeout` after 10.386 seconds including stop. Docker inventory
confirmed zero scoped containers at 08:55:17.803Z. The full provision command
then refused the npm installation path before starting the pinned CLI.
[Parent and timeout readback](https://github.com/NikolasP98/minion-ai/actions/runs/48954284570/job/150568509725)

The next complete provisioning attempt used Supabase CLI 2.101.0 with its
shim and Go binary co-located at a systemd-safe path. It measured 7,014 MiB
available at preflight. The real managed provision ran from 09:09:30.985Z to
09:10:19.660Z (48.673 seconds by systemd), including the pre-creation daemon
probe, four service cgroup readbacks and per-service caps. The guarded live
SQL/Auth/LibSQL check, database bootstrap and disjoint synthetic seed finished
at 09:10:45.004Z. The Hub archive for this VM was
`82332a7e57e92901efa3e07b53034d7466fab06fe59c4f1ad75407cc35737605`.

With slot A launched and pending, the live observer rejected a relay wired to
the wrong HTTP socket and a byte comparison confirmed the same pending journal
at 09:11:24.203Z. Restoring the approved relay passed the independent pre-smoke
readback and the HTTP sign-in and tenant checks. The browser did not observe
the WebSocket challenge in the following 40-second window. This attempt left
A unsettled and stopped before its callback probe, B and rollback. Cleanup
confirmed zero scoped containers at 09:12:24.410Z.
[Native run 48955559431](https://github.com/NikolasP98/minion-ai/actions/runs/48955559431/job/150572598160)

The next replay waited for Gateway's listening log and set the synthetic
public Auth provider and URL during Hub compilation. Both inputs changed
between attempts, so the missing challenge's cause remains unisolated. This
replay passed on the same VM class. The [sanitized native receipt](evidence/native-runtime-s1.json)
records the exact workflow ref, four Supabase cgroups, data and ledger digests,
Hub launch and archive, and each Gateway container and owned socket identity.
The runtime uses the same admission, readback and target code as the draft.
The runner adds browser diagnostics without changing the observed assertions.
[Successful native run 48956502998](https://github.com/NikolasP98/minion-ai/actions/runs/48956502998/job/150575645986)

| Phase on the disposable VM | UTC on 2026-12-12 | Result |
| --- | --- | --- |
| Hub compile | 09:17:28.746–09:19:44.140 | 135.394 s before archiving. |
| Induced timeout | 09:20:08.530–09:20:18.829 | 10.278 s by systemd, then zero scoped containers. |
| Actual Supabase provision | 09:20:18.877–09:21:10.703 | 51.825 s by systemd, with 7,030 MiB available at preflight. All four services were in the verified parent cgroup. |
| Guarded DB bootstrap and seed | 09:21:37.723 | Verified live Auth, SQL and LibSQL identities and two disjoint synthetic actors. |
| Substituted relay and recovery | 09:22:22.902–09:22:24.336 | Pending A was byte-identical after rejection. Restoring the approved relay passed independent A callback proof, with 200 for the expected projection and 401 for anonymous and mismatched identities. |
| A, B and restored A | 09:22:32.050, 09:22:49.341, 09:23:00.159 | Generations 1, 2 and 3. Bracketed browser and callback took 6.536, 3.626 and 3.531 s respectively. |
| Scoped cleanup | 09:23:18.269 | Zero scoped containers, exit 0. |

Each settlement passed authenticated `/en/home`, tenant and token denials,
protocol 3 challenge/connect with a successful read RPC, and callback projection
and deny checks. Rollback reused the same staged A candidate, Hub and Gateway
artifacts and verified data/ledger. It started a fresh A Gateway container and
applied no database rollback. These are co-located synthetic loopback timings.

The local observer also refused an actual Node relay with a substituted
destination while a journal attempt was pending. The observer emitted no
receipt, and a separate CLI read returned the original pending operation and
generation. That test stubs only the Gateway control response, and stops
before browser or callback smoke. The positive local HTTP test sends a real
request through the socket owned by the same process as Hub readback.

Protopi still requires a host-qualified parent, adequate memory, an empty
dedicated volume inventory and trusted remote callback ownership. Read-only
inspection at 08:57:42Z showed 1,834 MiB available and zero free swap. The
same 24 incumbent and unrelated container and image identities were present.
Shared DEV Gateway `ca5a20ae0773` remained healthy with the same image and
start time. A later read at 09:20:07Z showed 2,102 MiB available and zero free
swap. Four containers from the separate `minion-hub-item136-qa` project were
absent by that read. The other 20 workload identities, incumbent start time
and retained S1 volume matched. Both Protopi inspections were read-only. Native VM evidence
applies only to the disposable VM. Protopi acceptance, the hosted and
shared-host qualification, item 127 and S3 ownership remain open.
