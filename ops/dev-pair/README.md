# Paired DEV worktree fixture

This is the S1 implementation for [Spec 170](../../specs/170-paired-dev-release/spec.md).
It accepts synthetic inputs only. The worktree entry point stages exact commits,
and an operator rehearses admission and rollback in private slots on Protopi.
Fixture state is local to the operator and cannot change a shared DEV destination.

## From an isolated worktree

Use Python 3.11+ for the journal, Python 3.12+ for the Hub launcher, Git with `merge-tree --write-tree`, and a state directory
outside both source trees. Commit the work you intend to test and update the
explicit base inputs from the intended DEV branches. The Git CLI runs no source
hooks or source build code.

```bash
pair="$PWD/ops/dev-pair/pair.py"
state="$HOME/.local/state/minion-item136-s1-worktree-v2"
gateway=/absolute/path/to/gateway-worktree
hub=/absolute/path/to/hub-worktree
preflight=$(mktemp)

"$pair" --state-dir "$state" preflight \
  --gateway-worktree "$gateway" --gateway-base "$GATEWAY_BASE" \
  --gateway-revision "$(git -C "$gateway" rev-parse HEAD)" \
  --hub-worktree "$hub" --hub-base "$HUB_BASE" \
  --hub-revision "$(git -C "$hub" rev-parse HEAD)" >"$preflight"

id=$(jq -er .id "$preflight")
"$pair" --state-dir "$state" status
```

The private plan directory contains `gateway.git` and `hub.git` with
`refs/dev-pair/integrated`. Export those refs with `git archive` into disposable build directories. The Hub
launcher refuses Git checkouts and autoloaded env files. Run a new preflight
after every settled generation change, even when reusing the exact binaries.
Inspect `sources.*.paths` to select focused checks, and run them in an unprivileged
namespace before staging. Treat the printed qualification commands as a checklist.
Run the exact integrated checks required by the
[validation contract](../../specs/170-paired-dev-release/contracts/validation.md)
before requesting access to a shared destination.

Stage with `stage --preflight-id "$id" --inputs inputs.json --gateway-artifact
gateway.bundle --hub-artifact hub.bundle`. The input JSON has the following shape.

```json
{
  "target": "synthetic",
  "slot": "a",
  "data": {
    "auth": "<Auth identity from probe>",
    "sql": "<SQL identity from probe>",
    "legacy": "<legacy identity from probe>"
  },
  "schema": {"version": "<14-digit ledger version>", "ledger_sha256": "<ordered ledger SHA-256>"},
  "builds": {
    "gateway": {"revision": "<integrated SHA>", "sha256": "<file SHA-256>", "mode": "oci-identity"},
    "hub": {"revision": "<integrated SHA>", "sha256": "<file SHA-256>", "mode": "node-output"}
  }
}
```

The OCI descriptor contains `imageId`, `platform: "linux/arm64"` and the exact
`revision`. Read them from the immutable local image and verify its transferred
archive independently. Hub staging accepts the complete local adapter-node
runtime archive with `build/`, its `node_modules/` closure, `package.json` and
`release.json` with the integrated Hub `revision`. The runtime archive is copied
to private storage, extracted with confinement checks and mounted read-only.
Stages are tagged `unqualified-fixture-input`. Record exact integrated test
results separately and pass canonical admission before shared use.

## Private Protopi replay

1. Reserve a private `~/.local/state/minion-item136-s1` host directory with
   mode-0700 `a` and `b` subdirectories. Install the reviewed `relay.mjs`,
   `fixture_routes.py` and `gateway-fixture.sh` there, and generate one mode-0600 synthetic `token` per
   slot. Prepare a fresh pinned Supabase config in the dedicated workdir with project
   ID `minion-hub-item136-s1`, network `item136-s1-qa` and Auth API / SQL binds
   `127.0.0.1:55421` and `127.0.0.1:55422`. The managed provisioner requires
   2,112 MiB available before service creation (1,600 MiB for the pair plus
   512 MiB reserve) and an empty fixture container and volume inventory. Supply
   an already configured fixture daemon whose default parent is
   `item136fixture.slice` with 1,600 MiB memory, zero swap and two CPUs. The
   launcher verifies a directly created probe is in that slice before starting
   Supabase, then checks every fixture service's cgroup. It
   installs host-owned expiry first, then starts only Auth, PostgreSQL,
   PostgREST and Kong in a time-bounded systemd job. It applies the per-service
   caps and checks the project ports. Place the pinned Supabase executable at
   an absolute path containing only letters, digits, `.`, `_`, `/` or `-` for
   systemd's post-stop command. Keep `supabase-go` with the `supabase` shim
   when using the two-binary distribution. An interrupted or failed provision
   triggers project-scoped stop. Retained synthetic volume backups stay intact.

   ```bash
   "$HOME/.local/state/minion-item136-s1/gateway-fixture.sh" provision-supabase "$SUPABASE_CLI"
   ```

2. Create mode-0700 bridge, `bridge/live`, `bridge/control` and `bridge/legacy` directories on
   the workstation. Start the named SSH client with strict host key checking
   and `ExitOnForwardFailure=yes`. Forward `-L
   "$bridge/api.sock:127.0.0.1:55421"` and `-L
   "$bridge/sql.sock:127.0.0.1:55422"` as separate arguments to `nikolas@protopi`.
   Forward browser Auth to local `127.0.0.1:54421`, and the A/B Gateway Unix
   sockets and TCP 18891/18892 to the corresponding host slot. Reverse-forward
   each remote `callback.sock` to workstation `127.0.0.1:5199`. Store the SSH
   process PID and field 22 from its `/proc/PID/stat` as `pid` and
   `start_ticks` (a string) in mode-0600 `bridge/tunnel.json`.
   On the workstation run `relay.mjs tcp:5199 "unix:$bridge/live/hub.sock"`.
   Register the relay in a mode-0600 `route.json` as
   `{"backend":"protopi","relay":{"pid":123,"start_ticks":"456"}}`, using
   the actual relay PID and process start ticks (field 22 of `/proc/PID/stat`).
   The smoke observer checks the exclusive local listeners and required SSH
   forwards. For a disposable co-located operator and runner, set
   `backend` to `local`, omit SSH, and use the exact ordered
   `fixture_routes.relay_args(bridge, work, True)` relay arguments. The `local`
   selector uses only the fixed fixture directory and local daemon.
   Protopi can collect readback for diagnostics. S1 settlement currently
   requires the co-located route proof while remote SSH callback ownership
   and the shared-host replay remain open.
3. Provision the trusted target record before running candidate code. Obtain
   SQL system ID and PostgreSQL database OID for `postgres` from the labelled
   fixture container. On that verified GoTrue instance create a disposable
   probe user with random UUID marker in app metadata `item136_marker` and
   project name in `item136_project`. Keep its short-lived access token for a
   read-only `/auth/v1/user` check. Create `bridge/legacy/legacy.db` with mode
   0600, with one committed row in `item136_fixture_identity(project, marker)`
   using the same project name and a distinct UUID marker. Use the SQL and Auth
   keys from this exact fixture. Create mode-0600 `bridge/target.json` with:

   ```text
   project (minion-hub-item136-s1), encryption_key (64 hex digits)
   auth: issuer, probe_user, marker, probe_access_token, anon_key, service_role_key
   sql: system_id, database_oid (both strings), password
   legacy: marker
   ```

   Place the synthetic slot tokens in `bridge/token-a` and `bridge/token-b`
   with mode 0600. The trusted launcher checks the registered SSH process,
   host labels and binds, actual GoTrue probe user and signed issuer, SQL
   cluster/database, and the resolved private LibSQL file and marker. It derives
   the scoped application environment after verification. Keep the target JSON,
   tokens and app credentials out of archives and evidence. Bootstrap and
   migrate require the pinned script's stock disposable SQL connection. A
   different guarded password is refused before either script launches.
4. Use `hub-fixture.sh bootstrap HUB_TREE BRIDGE_DIR NODE_ROOT` on the
   disposable Hub source and repeat the same command with `seed-pair`.
   Save the JSON seed line as the seed receipt. Use `hub-fixture.sh probe`
   with the same arguments to record the measured `data` and `schema` values
   for stage. Use `hub-fixture.sh build` with the same arguments. Create
   `release.json` containing the integrated Hub revision and archive the built
   output and dependency closure with `tar --hard-dereference -C "$hub_tree"
   -cf "$hub_bundle" build node_modules package.json release.json`.
5. Stage and run `begin-admit --candidate-id ID --generation N`. Serve the
   staged `hub` archive via `hub-fixture.sh serve-built HUB_ARCHIVE BRIDGE_DIR
   NODE_ROOT`. Start the exact image with `gateway-fixture.sh a IMAGE_ID
   GATEWAY_REVISION` on Protopi. The launcher requires a cross-slot lease, four
   bounded project containers, at most 1600 MiB and 2 CPUs aggregate, 512 MiB
   headroom beyond the 768 MiB Gateway cap, and an independent 20-minute expiry.
6. Configure the named Browser Harness and run `observe-fixture.py PENDING STAGED
   SEED BRIDGE >observation.json`, followed by `reconcile --observation
   observation.json`. The observer brackets both browser and Gateway callback
   smoke with independently measured launch IDs, exact running artifacts,
   and verified launch and live data tuples. It checks that the Hub HTTP socket
   and protected identity socket share the same supervisor, and that browser
   HTTP/WebSocket listeners, Gateway Unix socket and callback forwarding belong to
   the expected serving routes. The Hub candidate shares fixture
   loopback but runs with its own PID and mount boundaries, without the
   supervisor's control socket. An old, wrong, restarted, or unknown result
   leaves pending state intact. After A, re-preflight at the new generation,
   then stage and verify B.
   Use `begin-rollback --generation N` and verify the prior slot with fresh
   readback. These are private operator observations, with no shared writers.
7. Use `gateway-fixture.sh stop a` or `stop b` on Protopi to stop only the scoped
   labelled slot. Run `expire-supabase "$SUPABASE_CLI"` in the same host helper
   to stop the exact fixture project. Close the named Hub, tunnel and browser
   context, and verify their owned sockets have disappeared. After a failed first
   apply only, run `reconcile-empty --bridge BRIDGE`; it actively verifies an
   empty host inventory, sockets, loopback ports and the registered SSH process
   before clearing pending state at generation zero. Later failed operations
   require fresh proof that the incumbent still serves. TCP absence requires a
   confirmed connection refusal. Unknown results stay pending across CLI restarts.

The slots share one synthetic database and preserve its rows in rollback.
A different data or ledger identity is refused before transition. Migration
effects, hosted access and distributed fencing have separate qualification in the
[cutover contract](../../specs/170-paired-dev-release/contracts/cutover.md).
