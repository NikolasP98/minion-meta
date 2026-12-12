# Protopi follow-up qualification

This follow-up starts from independently reviewed draft #1281 at
`f24940850983325ca76d9dbbeca0c78602273128`. The earlier
[co-located ARM64 replay](evidence/native-runtime-s1.json) remains the evidence
for that head. Spec 170 T006 requires the revised private two-slot replay
on Protopi.

## Read-only Protopi gate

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

Local checks passed with `python3 -m unittest discover -s ops/dev-pair -v`
(33 tests), `python3 specs/170-paired-dev-release/prototype/test_pair.py`
(nine tests), `pnpm run ci`, shell syntax and the index and instruction checks.

## Gates

As a condition of a live Protopi replay, make the two rootless ID-mapping
helpers available under an owner-approved host change, remeasure host
reserve, inventory the incumbent and unrelated workloads, and prove the
private engine/volume and both host-side reverse sockets before staging.
This follow-up does not qualify hosted HTTPS/WSS, the exact-pair repository
gates, item 127, S3 or any shared DEV activation.
