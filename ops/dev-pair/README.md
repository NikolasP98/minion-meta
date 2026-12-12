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

1. Read the [Protopi qualification receipt](../../specs/170-paired-dev-release/protopi-qualification.md)
   before starting. On an owner-qualified host, use the new mode-0700 directory
   `~/.local/state/minion-item136-s1-protopi` with private `a`, `b` and
   `supabase` subdirectories. Install the reviewed `gateway-fixture.sh`,
   `protopi_engine.py`, `fixture_routes.py` and `relay.mjs` there. Generate
   mode-0600 synthetic slot tokens and prepare the pinned Supabase config with
   project ID `minion-hub-item136-s1` and Auth and SQL ports 55421/55422.
   This scope owns a private engine socket and a previously absent data root.
   Leave the retained `minion-item136-s1` scope and its volumes in place.
   Both the engine preflight and project start require 2,112 MiB available.
   The engine's 1,600 MiB, zero-swap, two-CPU parent must exist before
   the daemon starts. The daemon's socket, rootless identity and volume root
   are checked before commands run. A fresh labelled probe verifies default
   placement before the pinned Supabase CLI runs on the private network.
   The provisioning worker, its `ExecStopPost`, and the fixture's stop and
   expiry services are charged to that same parent. Port checks read the
   host's IPv4 and IPv6 listener tables, including wildcard binds. The
   running project needs one owned IPv4 loopback listener per reserved port.

   ```bash
   helper="$HOME/.local/state/minion-item136-s1-protopi/gateway-fixture.sh"
   "$helper" engine-preflight
   "$helper" engine-start
   # Load the previously verified arm64 archive into this explicit daemon socket.
   docker --host "unix://$HOME/.local/state/minion-item136-s1-protopi/engine.sock" load -i "$GATEWAY_ARCHIVE"
   "$helper" provision-supabase "$SUPABASE_CLI"
   ```

   Put the pinned Supabase executable in a systemd-safe path using letters,
   digits, `.`, `_`, `/` and `-`. Keep the shim and `supabase-go` together.
   The engine schedules graceful expiry at 110 minutes. Its slice has an
   independent hard-stop timer at 120 minutes. The checked startup applies
   four service caps inside the existing parent and requires loopback binds.

2. Create mode-0700 bridge, `bridge/live`, `bridge/control` and `bridge/legacy`
   on the workstation. Start the exact SSH master and HTTP relay in dedicated
   user scopes from separate terminals in the reviewed checkout.

   ```bash
   mapfile -d '' -t tunnel < <(python3 -B ops/dev-pair/fixture_routes.py tunnel-args "$bridge")
   systemd-run --user --scope --unit=item136-protopi-tunnel "${tunnel[@]}"
   ```

   ```bash
   systemd-run --user --scope --unit=item136-protopi-relay \
     node "$PWD/ops/dev-pair/relay.mjs" tcp:5199 "unix:$bridge/live/hub.sock"
   ```

   Write mode-0600 `tunnel.json` with the master's actual `pid` and
   `start_ticks` (field 22 of `/proc/PID/stat`, recorded as a string). Write
   mode-0600 `route.json` with `backend: "protopi"`, `relay` containing the
   actual `pid` and `start_ticks`, and `scope_id` from `gateway-fixture.sh
   engine-scope` on Protopi. Register both remote callback listeners
   through the same master. The proxy command makes a dead master fail
   instead of opening another connection.

   ```bash
   ssh -F /dev/null -o BatchMode=yes -o StrictHostKeyChecking=yes \
     -S "$bridge/ssh.sock" -o ProxyCommand=/bin/false nikolas@protopi \
     /home/nikolas/.local/state/minion-item136-s1-protopi/gateway-fixture.sh register-tunnel
   ```

   The host proves each private reverse listener's kernel peer belongs to the
   serving SSH session and matches its registered PID and start ticks. The
   operator also checks the SSH command and master socket owner and brackets
   smoke with the observed routes. For the disposable co-located alternative,
   retain the original `minion-item136-s1` directory and
   `item136fixture.slice` on that isolated runner. Set `backend` to `local`,
   omit SSH, and use `fixture_routes.relay_args(bridge, work, True)`.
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
   NODE_ROOT` under `systemd-run --user --scope --unit=item136-protopi-hub`. Start the exact image with `gateway-fixture.sh a IMAGE_ID
   GATEWAY_REVISION` on Protopi. The launcher requires a cross-slot lease, four
   bounded project containers, a hard parent of 1,600 MiB and two CPUs, and
   an independent 20-minute expiry. It preserves 512 MiB of host reserve
   beyond the larger of the 768 MiB Gateway cap and the remaining growth of
   the entire parent (`memory.max - memory.current`). Measure parent peak and
   OOM events during qualification. Per-service caps alone cannot establish
   capacity for the engine and all services at their simultaneous maxima.
6. Start a dedicated fixture browser under
   `systemd-run --user --scope --unit=item136-protopi-browser`. Bind CDP to
   `127.0.0.1:9229` with a private fixture profile. On the workstation, the
   desktop Chromium launcher can move itself into a desktop app scope. Use
   the Chromium executable directly with the session bus disabled for this
   disposable profile. For the tested workstation:

   ```bash
   systemd-run --user --scope --unit=item136-protopi-browser \
     env -u CHROME_DESKTOP -u CHROME_WRAPPER -u CHROMIUM_USER_FLAGS \
     DBUS_SESSION_BUS_ADDRESS=unix:path=/dev/null /usr/lib/chromium/chromium \
     --headless --ozone-platform=headless --disable-background-networking --no-first-run \
     --remote-debugging-address=127.0.0.1 --remote-debugging-port=9229 \
     '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1' \
     --user-data-dir="$bridge/browser" about:blank
   ```

   Set `BU_CDP_URL=http://127.0.0.1:9229` for the named Browser Harness and
   verify the listener belongs to this scope before opening a maintenance
   window or beginning admission.
   Run `observe-fixture.py PENDING STAGED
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
7. Stop the scoped slot with `gateway-fixture.sh stop a` or `stop b`. Run
   `expire-supabase "$SUPABASE_CLI"` through that same helper. Stop the named
   fixture slot and Supabase expiry timers before `engine-stop`. It reads
   the private daemon's entire inventory while available, removes only the
   labelled fixture network after confirming it has no attached endpoints,
   and writes verified drain evidence before stopping the engine. It checks
   engine and TCP listener absence before writing the closed receipt. The
   synthetic DB volume remains intact. The graceful timer first stops only
   the exact labelled project containers, then uses the same verified drain
   path. The hard fallback stays armed until closure is verified.

   Stop the named operator browser, Hub, relay and tunnel scopes. Check the
   host with `gateway-fixture.sh inventory-v2` over a regular verified SSH
   connection. The cleanup receipt checks registered PIDs, control groups,
   scoped units, owned sockets, loopback listeners, labels and network
   inventory. Unknown results stay pending. After a failed first apply,
   `reconcile-empty --bridge BRIDGE` requires this readback before clearing
   generation zero. Later failed operations require fresh incumbent proof.
   If the daemon stopped after verified drain and before the final receipt,
   `engine-recover` can certify the same stopped root. If no verified drain
   exists, `engine-quarantine` requires the private processes and live
   endpoints to be absent, then moves the entire scope into a private sibling
   archive, including its data. Its inventory remains unknown and the old
   journal remains pending. A later replay uses a fresh root, bridge and
   journal. A new engine's scope ID cannot settle the previous bridge's
   pending admission. Keep all retained roots intact.

The slots share one synthetic database and preserve its rows in rollback.
A different data or ledger identity is refused before transition. Migration
effects, hosted access and distributed fencing have separate qualification in the
[cutover contract](../../specs/170-paired-dev-release/contracts/cutover.md).
