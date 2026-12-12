# S1 independent review disposition

Independent Standards and Spec 170 review assessed
`465e0976d0c89e0285d800d67fe53e1c1768cdaf`. This follow-up preserves the
[historical live receipt](evidence/s1-protopi.json) and treats it as evidence
for that head. At this revision there are disposable guard and controller
proofs. The revised full two-slot Protopi route remains an integrated acceptance
gate.

| Finding | Correction and scoped proof |
| --- | --- |
| Blocker 1. Before-action target authorization | The launcher accepts only a disposable source archive. A trusted operator process verifies registered SSH forwards, the labelled Protopi project and loopback binds, GoTrue issuer and scoped probe user, SQL cluster and database OID, and the private LibSQL path and marker. It derives fixed synthetic connection settings. Tests substitute each peer identity before every candidate action and assert no build, serve, migration or seed is invoked. A read-only local PostgreSQL drill separately verified both SQL identities and unchanged database, role and table catalog hashes. GoTrue substitution tests use a synthetic HTTP fixture and LibSQL tests use actual disposable SQLite bytes. |
| Blocker 2. Independent running identity | The Hub launcher snapshots a complete archive including dependencies, confines archive extraction, serves it read-only, and reports the measured archive, tree and managed live PID. The operator readback checks the actual running Gateway container, mount, OCI config and revision independently and samples ledger and concrete data targets under the Hub supervisor. It binds both measurements and scoped browser/callback evidence to the operation. A disposable running Node server proved that readback reports its launched archive. The journal tests reject stale, wrong-artifact and wrong-target measurements. Staging explicitly marks inputs unqualified. |
| Major 1. Preflight freshness | Plans bind the prior generation, incumbent and both explicit committed source/base inputs. Staging checks the embedded plan ID, both worktrees and integrated refs, plus the incumbent stored bytes. At generation advance, a pre-existing plan and previously staged candidate are rejected and a fresh plan is required. |
| Major 2. State before worktree validation | State beneath either original checkout or Git directory is rejected before creating state. Git read-only source checks disable optional locking and fsmonitor. Tests cover both worktrees, both Git directories and unrelated dirty worktree preservation. |
| Major 3. First pending failure | Reconciliation to empty invokes a fresh scoped inventory and local socket/TCP/registered SSH readback. Any remaining or unknown state leaves the attempt pending. Tests verify refusal, successful clean first abort and restaging across separate CLI processes. Later attempts require fresh incumbent proof, with the generation unchanged on that recovery path. |
| Major 4. Aggregate fixture boundary and cleanup | A single cross-slot host lease and daemon inventory block dual Gateway startup. The launcher checks fixture service caps, aggregate CPU/memory, headroom, and project expiry before creating a container. It installs a scoped systemd slot expiry and exposes labelled stop, peer and cleanup readbacks. The offline host control test simulates another active slot and proves no create action. Actual restart/expiry and station-to-host cleanup under the revised wrappers still need end-to-end replay. |
| Platform checks | The CLI requires Python 3.11 or later and a Git supporting `merge-tree --write-tree`. The Hub launcher requires safe tar filters (use Python 3.12+). CI exercises the offline fixture suite plus shell and Node syntax. |

Shared DEV, Vercel and production stayed outside the revision and tests.
Historical A → B → A, exact OCI transfer and bounded heap failures remain
usable within the recorded scope. Hosted HTTPS/WSS, complete arm64 and
exact-pair qualification, FACES denials, item 127 and its trusted reader,
authoritative schema effects, S3 ownership and distributed fences remain
separate from local journal admission.

## Re-review corrections

The re-review assessed `41ef07cf6e8dd216fc91db83a3649db90ea7fdc6`.

| Finding | Correction and proof |
| --- | --- |
| Protected supervisor and stable smoke bracket | The candidate runs in a nested PID and mount namespace with fixture loopback access. A real local nested sandbox drill attempted to read and unlink the supervisor socket and checked that its original inode stayed bound. The trusted observer now reads launch identity, exact runtime artifacts and verified launch/live data before and after both probes. The journal rejects either launch or data changing in that interval. A disposable process replacement test preserved pending state. |
| Uncertain TCP absence | Empty readback treats only connection refusal as absence. Tests inject timeout and would-block results into the CLI readback and verify pending state is unchanged. |
| Guarded bootstrap connection | The pinned Hub bootstrap defaults to the stock loopback SQL connection. The launcher compares the guarded connection to that exact URL before launching bootstrap or migrate. Tests cover stock acceptance and alternate-password refusal. The exact pinned script connected to disposable local PostgreSQL and created its three expected fixture roles. That credential drill stopped at the missing vector extension on the plain PostgreSQL image. |
| Managed Supabase startup | The project requires an empty disposable inventory and measured headroom. Host-owned expiry precedes service creation. A time-bounded systemd job owns caps and cleanup, with a post-stop fallback for interrupted provisioning. A local signal test used disposable service stubs and proved expiry registration precedes startup and an interrupted startup triggers only the scoped project stop. A separate real local systemd timeout invoked its post-stop helper with `SERVICE_RESULT=timeout`. |

The revised live replay stopped at the host check. Protopi samples were
1,841–1,844 MiB available, with zero free swap, below the 2,112 MiB
provisioning requirement. The historical synthetic database backup also
remains in the original fixture scope. A fresh scope needs adequate host
headroom and an empty volume inventory. This follow-up made no Protopi
writes. The [native ARM64 receipt](evidence/native-arm64-s1.json)
records the separate full-compile and historical OCI transfer measurements.

## Runtime route and startup follow-up

The third independent review assessed
`9869341001ad16e369b96455403d85c091e6ccd0`. The earlier supervisor, cleanup
and guarded-SQL checks still run.

| Finding | Correction and proof |
| --- | --- |
| Serving endpoint correlation | The observer verifies the exclusive browser HTTP and slot WebSocket listeners and the relay's registered process start and exact arguments. The HTTP relay and protected readback sockets report the same supervisor peer. The Gateway socket peer must belong to the live exact-image container cgroup. The co-located callback socket must belong to the same relay that owns browser ingress. The observer brackets both actions with these identities and the journal requires a stable bracket. Local tests check HTTP through the measured supervisor socket, refuse a real unrelated TCP listener, and preserve pending state on inconsistent route receipts. A Protopi SSH callback observation cannot settle the journal until the host-side reverse listener is independently bound to the trusted tunnel. |
| Startup resource boundary | The provisioner verifies the daemon's default parent and actual cgroup membership of a freshly created disposable probe before using the pinned CLI. The parent caps memory at 1,600 MiB, swap at zero and CPU at two cores throughout startup. The worker checks each service's cgroup before accepting startup. Expiry still precedes creation. A real ARM64 systemd timeout drill used the production worker and post-stop command, started a labelled disposable container and verified zero scoped containers after cleanup. See the [native runtime receipt](s1-verification.md#native-arm64-runtime-follow-up). |

The [native replay](evidence/native-runtime-s1.json) confirmed both guards
with real seeded services. It preserved the pending journal on a wrong route,
proved cleanup on a provisioning timeout, and completed correlated browser and
callback checks at every A → B → A settlement. The replay reused the exact
staged A candidate at generation 3. Protopi still requires its own resource
boundary and remote callback listener proof before acceptance.
