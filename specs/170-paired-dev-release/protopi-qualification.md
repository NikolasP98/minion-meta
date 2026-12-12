# Protopi follow-up qualification

This follow-up starts from independently reviewed draft #1281 at
`f24940850983325ca76d9dbbeca0c78602273128`. The earlier
[co-located ARM64 replay](evidence/native-runtime-s1.json) remains the evidence
for that head. Spec 170 T006 requires the revised private two-slot replay
on Protopi.

## Initial read-only Protopi gate

On 2026-12-12 at 09:38:02 UTC, the exact engine preflight ran over a strictly
host-key-checked SSH connection. It returned exit 1 with:

```json
{"available_mib": 2097, "blockers": ["newuidmap missing", "newgidmap missing", "available memory is below 2,112 MiB"]}
```

At 09:35:45 UTC, three samples were 2,103 MiB and free swap was 1 MiB.
Earlier samples ranged from 2,113 to 2,122 MiB. The host has rootlesskit,
slirp4netns, the rootless dockerd launcher, subordinate UID/GID ranges for
the operator, and cgroup v2 CPU, memory and PID delegation. The rootful
daemon reports `systemd/2`. The new private fixture directory was absent,
with neither fixture service port listening. The retained `item136-s1` and
`item136-qa` volumes were still listed on the incumbent Docker daemon.

The incumbent `ca5a20ae07736b9626458f550aeaa57bd0fb5a36bd99b44a553120d6792bf97b`
was healthy and retained image
`sha256:10c300461caa86085aa698f7ce5c29639e0def2caf9ccd59a473badf039b8d34`
and start time `2026-12-12T07:03:32.850309823Z`. The sorted running container
ID inventory had SHA-256
`4414d774d3392c8d63f65429b9a8db0fb467c07397ecfb14ff5bc8cec8bb8c0f` at
09:35:45 UTC. The same hash, incumbent identity, start time and both volume
names matched at 09:42:02 UTC. That read measured 2,096 MiB and confirmed the
new scope was still absent. No live engine, tunnel, candidate or Supabase
process was started on Protopi.

## Approved UID/GID helper installation

The owner authorized the helper package and required dependencies. Protopi
identified itself as Debian GNU/Linux 13.3 (`trixie`), `arm64`, with Docker
29.3.0 and `systemd/2`. APT selected `1:4.17.4-2+deb13u1` from
`trixie-security`. Debian identifies this as the fixed release for the
UID/GID mapping utility advisory. [Debian DSA-6661-1](https://security-tracker.debian.org/tracker/DSA-6661-1)

APT's simulation and signed downloads confined the transaction to four packages.
The installation used `--no-install-recommends --no-remove --no-download` and
preserved local conffiles. The transaction completed at 16:30:56.563 UTC on
2026-12-12. `dpkg-query` and package verification confirmed both helpers belong
to `uidmap` and resolve to `/usr/bin` with owner `root:root` and mode `4755`.

| Package | Installed version | Transaction |
| --- | --- | --- |
| `uidmap:arm64` | `1:4.17.4-2+deb13u1` | Installed both helpers. |
| `libsubid5:arm64` | `1:4.17.4-2+deb13u1` | Required dependency installed. |
| `passwd:arm64` | `1:4.17.4-2+deb13u1` | Required dependency upgraded from `1:4.17.4-2`. |
| `login.defs` | `1:4.17.4-2+deb13u1` | Required dependency upgraded from `1:4.17.4-2`. |

The hashes of `/etc/login.defs`, `/etc/subuid` and `/etc/subgid` matched before
and after. Docker PID `908`, activation timestamp, and zero restart count
matched. The healthy incumbent retained the same ID, image and start time
recorded above. All 20 running container IDs, images and start times matched.
The sorted inventory SHA-256 was
`507b9a03f02d8bd148cf5938583ed99b8bf7e2381db1a30c9fd8166b127636b4`.
Both retained fixture volume names remained, and the new scope was absent.
APT's installed notification hook activated PackageKit over D-Bus.
The first post-install service list gained only that unit. At 16:36:13.815 UTC,
after it idled out, the service list again matched the pre-install baseline.
The shared Docker service, all 20 container identities and both retained
volumes still matched.

Between 16:31:12.796 and 16:31:16.834 UTC, exact engine preflight returned five
memory samples of 2,031, 2,016, 2,017, 2,019 and 2,026 MiB. Its only blocker
was memory below the 2,112 MiB floor. The later idle read measured 2,054 MiB.
After the corrected ARM64 run passed, the 16:41:22.882 UTC host read measured
2,066 MiB and again matched the incumbent, service list, container and volume
baseline. The live fixture stayed stopped and the private directory was absent.

## Independent dispositions

| Seam | Implemented boundary and proof |
| --- | --- |
| Reverse callback SSH ownership | The operator verifies the exact master process and control socket, then runs host readback on that same connection with fallback disabled. Protopi's callback proof requires kernel peer credentials matching an SSH session in the remote command ancestry and the registered server PID/start. The operator checks dedicated process scopes and both browser listeners. A test with an actual disposable OpenSSH daemon passed the callback ownership check on the right connection, refused a second authenticated SSH connection and refused fallback after master shutdown. |
| Resource control at creation | A private rootless daemon and its default container placement use a dedicated cgroup slice capped before daemon startup. Service socket, engine identity, scope, controls and TTL are verified. The first bounded container proves placement before the pinned Supabase CLI is invoked. The [runbook](../../ops/dev-pair/README.md#private-protopi-replay) records exact entry points. |
| Fresh volume | A new daemon data root and initially empty volume inventory cover only the new disposable scope. A retained, reused or dangling-linked root is rejected before creation. Shutdown records the retained volume with its data-root inode. It never removes a volume. |
| Inventory | The readback checks the private daemon's whole inventory with labels, controlled network and attachments, operator and host scopes/units, recorded SSH process identity, socket paths and exact loopback listeners. Host shutdown retains a readback taken while the private daemon can still report resources. Unexpected entries and unreadable state leave pending state intact. |

### Disposable ARM64 engine

Native Python tests exercised a real loopback OpenSSH daemon and the journal's
negative inventory cases. The separate engine run at workflow commit
`fcd88fde8cdcc227c65c5a347f5be86f9b989b8f` used Ubuntu 24.04 ARM64 and
checksum-verified Docker 29.10.2 binaries. It set the private engine's classic
image store to preserve the staged config image ID across import. The outer
Docker daemon was used for an independent synthetic control container and
remained running. [Docker image store behavior](https://docs.docker.com/engine/storage/containerd/)

| UTC on 2026-12-12 | Observation |
| --- | --- |
| 09:40:16.153 | Preflight measured 6,797 MiB available. |
| 09:40:20.551 | Private engine in `/user.slice/user-1001.slice/user@1001.service/item136protopi.slice`, capped at 1,677,721,600 bytes, zero swap, two CPUs, and 1,024 PIDs. |
| 09:40:20.870 | A newly created budget probe inherited that parent. Its leaf was `docker-e2b40b86c3b51ed1aca0fdfd0a89b6564942e83b526fa693f6261f0db0071c1c.scope`. |
| 09:40:21.197 | Inventory reported the labelled budget container, network and volume, engine socket, expiry timer and seven cgroup PIDs. Engine shutdown refused while the probe remained live. |
| 09:40:22.911 | A fresh read reported zero containers, networks, sockets, units or processes and the single deliberately retained synthetic volume. The control container retained its exact ID, image and start timestamp. |

The run exercised a labelled BusyBox probe and synthetic Docker volume on its
own private engine. It did not start the Protopi fixture. [Native run 48958903165, job 150583277448](https://github.com/NikolasP98/minion-ai/actions/runs/48958903165/job/150583277448)

The follow-up at workflow commit `8812d413e9996646420ef0fd29d8c749199f07c1`
also inventoried the daemon's internal socket trees. At 09:43:24.375 UTC it
reported nine sockets, including the owned containerd and RootlessKit sockets,
and seven PIDs. The creation probe inherited the same parent in leaf
`docker-ff075381bea2657bdf026f508857af2550082a096abe39f29f42a4ab211597a3.scope`.
At 09:43:27.143 UTC all five resource categories were empty, with the single
synthetic volume retained and the separate control container's ID, image and
start timestamp unchanged. Kernel readback included `pids.max=1024`.
[Native run 48959192342, job 150584184280](https://github.com/NikolasP98/minion-ai/actions/runs/48959192342/job/150584184280)

### Supplemental disposable Supabase run

Run `48959057403` imported Gateway image
`sha256:10c300461caa86085aa698f7ce5c29639e0def2caf9ccd59a473badf039b8d34`
and provisioned the four services in the private capped slice in 55.860 s.
Auth health and cleanup readback passed. The overall job failed its final
control-container assertion. The unrelated control used `--rm` with
`sleep 300` and started at 09:43:44.706 UTC. Its lifetime ended before the
09:48:58.555 UTC check, after an archive import that took about four minutes.
The revised harness uses a 20-minute control lifetime for its 15-minute job
and compares the exact ID, image, start timestamp and running state.
[Failed run](https://github.com/NikolasP98/minion-ai/actions/runs/48959057403/job/150583751577), [Corrected harness](https://github.com/NikolasP98/minion-ai/blob/9400675caecd8ab0d2cc8bc54cea0affda53eb52/run-boundary.sh)

The corrected run passed at workflow commit
`9400675caecd8ab0d2cc8bc54cea0affda53eb52`. Its engine, route helper, fixture
launcher and relay matched the follow-up branch byte for byte. It imported the
same `linux/arm64` Gateway image config by digest at 16:38:45.584 UTC. The
transfer and import were separate from the 66.358-second provisioning interval.

| UTC on 2026-12-12 | Observed result |
| --- | --- |
| 16:39:54.757 | PostgreSQL, GoTrue, Kong and PostgREST all ran under `/user.slice/user-1001.slice/user@1001.service/item136protopi.slice`. The creation probe confirmed 1,677,721,600 bytes, zero swap and two CPUs on that parent. |
| 16:39:54.970 | The loopback Auth health endpoint returned GoTrue `v2.188.1`. The checked project ports and the dedicated rootless Docker inventory matched. |
| 16:40:07.216 | Teardown reported zero containers, networks, sockets, units and processes, with only the labelled synthetic database volume retained. |
| 16:40:07.236 | The separate rootful control was still running with ID `f8830bcd8e7c67d004e4dcd783d56ff7a8a2f1ea41432e7ea12f84ae5cb65367`, image `sha256:b7c873bd97bdc9046fc894e0b216c8aef31e0db4c5b761fb53022e40577ab6c0` and the original start time `16:32:32.605628679Z`. |

This receipt qualifies disposable rootless Supabase startup and cleanup. The
Protopi-only two-slot replay remains gated by the measured host reserve.
[Passed run 48997874241, job 150707316287](https://github.com/NikolasP98/minion-ai/actions/runs/48997874241/job/150707316287)

Local checks passed with `python3 -m unittest discover -s ops/dev-pair -v`
(33 tests), `python3 specs/170-paired-dev-release/prototype/test_pair.py`
(nine tests), `pnpm run ci`, shell syntax and the index and instruction checks.

## Review corrections for draft #1283

| Finding | Revision |
| --- | --- |
| Provisioning and slot accounting | The provisioning worker, its `ExecStopPost` hook, and the project and slot expiry commands run in the verified 1,600 MiB parent. The launcher checks the worker cgroup before executing. Slot launch requires 512 MiB plus the greater of 768 MiB and the parent's remaining charge. The initial floor is still 2,112 MiB. The regression rejects 1,280 MiB available when the parent is charged 500 MiB. |
| Expiry and dead-daemon recovery | The scoped graceful worker validates fixture labels and stops and removes only the observed immutable container IDs. It records an inode-bound drain while the engine is available and checks daemon, process, socket and TCP readback after shutdown. The independent 120-minute hard stop remains armed until closure is verified. Recovery can acknowledge a verified drain after the engine stops. Quarantine retains an unverified root and its volume and leaves the original pending journal unsettled. Missing data alone provides no closure evidence. A new engine scope cannot reconcile that journal. |
| Host TCP inventory | Kernel reads include both reserved ports in `/proc/net/tcp` and `/proc/net/tcp6`. Launch refuses occupied ports, target verification requires exact loopback listeners in the engine cgroup, and teardown checks the kernel again. An unexpected listener keeps reconciliation pending even if the Docker inventory is empty. |

Between 16:49:47 and 16:49:51 UTC, five read-only host samples measured
2,041, 2,038, 2,038, 2,040 and 2,048 MiB. At 16:51:31.623 UTC the revised
preflight read 2,051 MiB and found no reserved listeners. The initial floor
blocked replay at each sample. This checks live headroom with the incumbent
running. A private maintenance replay, if qualified by the same floor after
pausing only the named DEV Gateway, establishes a maintenance-mode result.
Live coexistence needs sustained capacity with the incumbent serving.

The first revised ARM64 runs passed the induced provisioning timeout and
then exposed two failures in the expiry drill. Run `49000717531` timed out
in the harness at 30 seconds while Docker was still inside its 35-second
container stop deadline. With that observation window corrected,
run `49001207076` reached the stop and refused the post-stop inventory
comparison. The readback still listed the four expected Supabase containers.
The worker now tracks immutable container IDs across the stop and gives each
scoped client wait time to observe its systemd deadline. The focused test
accepts reordered labels for the same ID and refuses a same-name replacement.
[First diagnostics](https://github.com/NikolasP98/minion-ai/actions/runs/49000717531/job/150716559310), [Stop readback](https://github.com/NikolasP98/minion-ai/actions/runs/49001207076/job/150718132942)

Run `49001842405` exercised the revised code with the exact ARM64 Gateway
image and all four Supabase services. The intentionally timed-out worker
and its hook both ran inside the verified parent. The induced timeout
cleaned up in 9.766 seconds, the real project provisioned in 64.579 seconds,
and graceful expiry from a running Gateway and data stack took about 37
seconds. At 17:13:16.583 UTC, the kernel and daemon readback showed no scoped
containers, networks, units, processes, sockets or listeners. The sole
retained volume was `supabase_db_minion-hub-item136-s1`. At Gateway startup,
parent peak was 1,718,546,432 bytes against a `memory.max` of 1,677,721,600
bytes, with 28,619 `max` events and zero OOM events or kills. The overall job
failed when the test attempted an immediate new wildcard bind after closure
and got `EADDRINUSE`. The readback had already confirmed zero listeners. A
separate exact-code lane tests the deliberate post-close collision without
the previous Auth connection.
[Graceful expiry and provisioning log](https://github.com/NikolasP98/minion-ai/actions/runs/49001842405/job/150720194717)

The clean lane passed at workflow commit
`f0b01c0d69f914eb6f2677485e3949f176c1b3ed`. Both lanes match the fixture
launcher, engine, route helper, relay and unit test blobs. On the clean
ARM64 host, wildcard IPv4 and IPv6 listeners appeared in direct kernel
readback on the two reserved ports before engine creation and after a
verified close. The lane recovered a closed receipt from a previously
verified drain. A second fresh scope refused graceful expiry with an
unknown container. The actual hard-stop unit ended that scope, and both
inventory and recovery then refused to certify it. Quarantine preserved
the volume with `settles_pending: false`. The rootful control matched its
original container ID, image, start timestamp and running state.
[Hard-stop, TCP and recovery log](https://github.com/NikolasP98/minion-ai/actions/runs/49002423590/job/150722055091)

## Protopi replay

The first attempt kept shared DEV serving. Five preflight readings after
artifact verification were 2,133, 2,134, 2,133, 2,137 and 2,135 MiB, with no
reserved listeners. The private engine started at 17:15:55 UTC, verified its
limits, and imported the pinned archive between 17:16:00 and 17:17:20 UTC. Provisioning
refused 1,804 MiB against the unchanged 2,112 MiB floor before starting
any services. The private scope was stopped and quarantined with no live
fixture units or listeners. The incumbent's ID, image, start timestamp,
health, restart policy and named volume matched. Shared Docker and the 19
unrelated container and service snapshots matched. Docker varied the order
of the same mount records on consecutive reads, so the maintenance replay
compares a canonical mount ordering without exposing configuration values.

For the authorized maintenance replay, the original container's exact
identity, restart policy, canonical config fingerprint and `minion_dev_state`
volume were captured. The operator checked DEV Docker Release and manual
deploy runs, checked that no current fixture owned the scope, and armed a
separate 14-minute host restoration timer. At 17:18:34.328 UTC the operator
stopped only `minion_dev_protopi_gw`. The last idle readings were 2,178–2,190
MiB and the five post-stop readings were 2,611–2,637 MiB. The known failed
coexistence provisioning gate justified the maintenance window even though
an idle-only reading passed. The resource limits and the provisioning floor
were kept in force.

| UTC on 2026-12-12 | Maintenance observation |
| --- | --- |
| 17:18:46–17:20:07 | A fresh private ARM64 engine imported the existing archive, SHA-256 `0738c5e5073d1c034245f12e2ed5f5c275dfb7471759440e99250e4d54aaad87`, and verified config image `sha256:10c300461caa86085aa698f7ce5c29639e0def2caf9ccd59a473badf039b8d34`, Gateway revision `775811576a46df3d946cde00bcd71e129c8dd086`. This measures local import of an exact artifact. |
| 17:20:07–17:21:36 | Provisioning passed at 2,371 MiB and the service completed in 79.921 seconds, with a 166.4 MiB peak charged to the private parent. PostgreSQL, GoTrue, Kong and PostgREST all ran below `/user.slice/user-1000.slice/user@1000.service/item136protopi.slice`. The host refused callback ownership from a separate authenticated SSH connection. |
| 17:21:36–17:22:34 | The guarded bootstrap applied only to the private synthetic database and seeded two tenants. The verified ledger was `20261212120000`, SHA-256 `a1c15df108a5e96fd361b5e1e8d2bc5262bb6477598f5f568f6e9632b44920d6`. |
| 17:23:04–17:23:19 | Gateway A started. An actual wrong relay route produced a refusal and the journal matched the original pending receipt byte for byte. The corrected relay then reached the CDP ownership gate. The workstation launcher had moved Chromium into `app-org.chromium.Chromium-1707668.scope`. The gate refused the foreign scope before authenticated browser or callback smoke. No A, B or rollback observation was admitted. |
| 17:23:44.976–17:24:01.739 | The exact original DEV Gateway restarted and became healthy. Its local `/health` returned HTTP 200 and its WebSocket sent `connect.challenge` on port 18789. The canonical config fingerprint, restart policy and state volume matched. All 19 unrelated container identities, start times and health, system service identities, and the shared Docker daemon's PID `908` and zero restarts matched. |

The restoration watchdog was cancelled after the healthy readback. The
replay left the original synthetic admission pending. The workstation's
escaped disposable browser was stopped by its exact profile, executable,
PID and CDP listener. On Protopi, the operator verified that the private
engine, its slice and reserved TCP listeners had stopped, then cancelled
the three leftover fixture timers. Docker 29.3 had created the private
`engine-exec/libnetwork` directory with mode `0600`, blocking socket
inspection. The operator enabled owner-only search on that retired runtime
directory and quarantined the whole scope, keeping the synthetic database
volume at `minion-item136-s1-protopi-quarantine-bngsio3h/scope` with
`settles_pending: false`. The final read verified the volume was present and
found no active fixture units or reserved listeners. This is a quiescent
quarantine receipt, with full active inventory and a successful Protopi
A→B→A still open.

The [runbook](../../ops/dev-pair/README.md#private-protopi-replay) uses the
direct Chromium binary with desktop session-bus access disabled for the
disposable profile. The workstation test verified the actual CDP inode in
the expected cgroup and listener disappearance on scoped stop. Engine startup
precreates only the private network runtime directory with mode `0700` so
normal inventory can read it on the affected Docker version.

## Completed private replay

The native hard and full teardown jobs passed against fixture blob-identical
workflow commit `6f2fbd4550ecd7d926fd954e686ed154b272d250`.
[Full stack](https://github.com/NikolasP98/minion-ai/actions/runs/49003845545/job/150726637719), [TCP and hard recovery](https://github.com/NikolasP98/minion-ai/actions/runs/49003845545/job/150726637994)

The next Protopi preparation refused a stale failed transient engine unit
before the incumbent was paused. The operator confirmed the unit belonged
to the private fixture, cleared its failed state, and archived the unstarted
scope after verifying there was no daemon or data root. The corrected
browser then passed CDP ownership before any host fixture work. The
successful maintenance run stopped the named DEV Gateway at 17:35:20.377 UTC.
Available memory rose from failing readings of 2,101–2,104 MiB to
2,593–2,625 MiB. The trusted native archive imported from 17:35:32.091 to
17:36:52.372 UTC. Provisioning started at 2,155 MiB, finished in 57.195
seconds, and stayed within the existing limit. The active inventory
included all four labelled services, the project network, eight sockets,
29 cgroup processes and the two owned loopback TCP listeners. The corrected
private network runtime directory was mode `0700` on Docker 29.3.

The Gateway was revision `775811576a46df3d946cde00bcd71e129c8dd086` from
image `sha256:10c300461caa86085aa698f7ce5c29639e0def2caf9ccd59a473badf039b8d34`.
The Hub was revision `4c940acffc7a12b50e117d4a478b587dee076df8` from archive
SHA-256 `8906af9a1e4747a86de9539f312dc155f22592f3a1e066ba4ce46635979a5418`.
Both the foreign SSH session and wrong relay were refused. The wrong relay
left the pending journal byte for byte unchanged. A, B and restored A then
settled at generations 1, 2 and 3 with authenticated browser RPC and
callback allow and deny evidence. Bracketed smoke took 5.454, 4.172 and
4.168 seconds. The restored A reused candidate
`8dec97525776d3a10cbe27ccf6a8d56e6cec23c09b931a029365c1094bd4fc19`
with a fresh Gateway container and the same Hub, artifact, Auth, SQL,
LibSQL and schema identities. Rollback applied no database changes.

Graceful expiry began at 17:40:04.527 UTC and recorded a verified drain.
Two inactive containerd sockets prevented the automatic final receipt.
The original shared container started at 17:41:01.673 UTC and was healthy
by 17:41:17.845 UTC. HTTP `/health` returned 200 and WebSocket returned
`connect.challenge`. The exact config fingerprint, restart policy, state
volume, all 19 unrelated container and service snapshots and the shared
Docker daemon's identity matched. After restoration, the operator verified
the two containerd sockets and the two former callback sockets were inert,
preserved them in the quarantined scope, and acknowledged the inode-bound
verified drain. The final inventory at 17:42:07 UTC showed zero fixture
containers, networks, units, processes, sockets and TCP listeners, with
only the deliberately retained synthetic volume. This run exercises the
private maintenance route and its recovery path. Coexistence and shared
activation remain separate gates.

## Gates

Before a live Protopi replay, require 2,112 MiB available for the 1,600 MiB
fixture budget and 512 MiB host reserve. Inventory the incumbent and unrelated
workloads, then prove the private engine, fresh volume and both host-side
reverse sockets before staging. The UID/GID helper installation is complete.
This follow-up does not qualify hosted HTTPS/WSS, the exact-pair repository
gates, item 127, S3 or any shared DEV activation.
