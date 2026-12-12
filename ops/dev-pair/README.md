# Paired DEV worktree fixture

This is the S1 implementation for [Spec 170](../../specs/170-paired-dev-release/spec.md).
It accepts synthetic inputs only. The worktree entry point stages exact commits,
and an operator rehearses admission and rollback in private slots on Protopi.
Fixture state is local to the operator and cannot change a shared DEV destination.

## From an isolated worktree

Use Python 3.11+, Git with `merge-tree --write-tree`, and a state directory
outside both source trees. Commit the work you intend to test and update the
explicit base inputs from the intended DEV branches. The Git CLI runs no source
hooks or source build code.

```bash
pair="$PWD/ops/dev-pair/pair.py"
state="$HOME/.local/state/minion-item136-s1-worktree"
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
`refs/dev-pair/integrated`. Clone those refs into disposable build directories.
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
    "auth": "item136-s1-auth",
    "sql": "item136-s1-postgres",
    "legacy": "item136-s1-libsql"
  },
  "schema": {"version": "<14-digit ledger version>", "ledger_sha256": "<ordered ledger SHA-256>"},
  "builds": {
    "gateway": {"revision": "<integrated SHA>", "sha256": "<file SHA-256>", "mode": "oci-identity"},
    "hub": {"revision": "<integrated SHA>", "sha256": "<file SHA-256>", "mode": "node-output"}
  }
}
```

An OCI identity descriptor must name the immutable local image ID and source SHA.
Compare both with `docker image inspect` and verify the archive's bytes separately.
An adapter-node output is a build artifact for this local fixture. Vercel output
has a separate build identity. A Vite source bundle can support a development
trial and carries its own mode.

## Private Protopi replay

1. Reserve a private `~/.local/state/minion-item136-s1` host directory, with private
   `a` and `b` subdirectories. Generate a separate synthetic token in each slot.
   Start the Hub-pinned Supabase CLI in a new workdir using the Hub QA configuration
   with project ID `minion-hub-item136-s1`. Use dedicated Docker network
   `item136-s1-qa` and loopback Auth API/SQL ports 55421/55422. Verify bindings and
   install a workspace-scoped expiry before creating data. Leave the existing QA
   stack, shared DEV, and unrelated containers alone. Check host memory before
   starting resource-intensive work.
2. Make a mode-0700 workstation bridge directory. Forward `api.sock` and `sql.sock`
   to `127.0.0.1:55421` and `127.0.0.1:55422` on Protopi, and forward browser-side
   loopback Auth at 54421 to the same Auth API. Forward `gateway-a.sock` and
   `gateway-b.sock` and the workstation's 18891/18892 from the private host slot
   sockets. From each remote slot's `callback.sock`, reverse-forward to workstation
   loopback 5199. Use SSH with explicit loopback addresses and
   `ExitOnForwardFailure=yes`. Run `relay.mjs tcp:5199 "unix:$bridge/hub.sock"` on
   the workstation. Use exclusive ports and a fresh bridge.
3. Generate the Hub QA env with the project-specific CLI status and the repo's
   `scripts/qa/env.ts` procedure. Give the disposable Hub clone a mode-0600
   `.env.s1` with Auth/SQL at namespace ports 54421/54422, local legacy
   `file:./data/qa/minion_hub.db`, and synthetic app encryption credentials. Keep
   deployment/provider credentials outside this clone. Use `hub-fixture.sh
   bootstrap HUB_TREE BRIDGE_DIR NODE_ROOT`. Pass the verified fixture SQL system
   identifier in private `target.json` as `sqlSystemIdentifier` with `project`
   equal to the fixture project ID. Copy the two synthetic slot tokens to private
   `token-a` and `token-b` files in the bridge. Run `hub-fixture.sh seed-pair` with
   the same arguments and save its JSON line as the seed receipt.
4. Run `hub-fixture.sh build` and `hub-fixture.sh serve-built` with the same
   arguments. Copy `relay.mjs` and `gateway-fixture.sh` into the approved remote
   fixture directory. Run `gateway-fixture.sh a IMAGE_ID GATEWAY_REVISION` on
   Protopi. Use only a reviewed locally available arm64 image with a verified
   OCI revision label. Run at most one Gateway slot at a time when host memory
   permits only one. Before reusing a slot, remove its stale `gateway.sock`
   after checking that its named fixture container has stopped.
5. After staging the desired slot, run `begin-admit --candidate-id ID --generation
   N`. Save its pending operation ID. Use the named local Browser Harness and run
   `verify-slot.sh BRIDGE_DIR SEED_RECEIPT SLOT`. Run `callback-smoke.mjs` inside
   the slot's container with `docker exec -i item136-s1-gateway-a node
   --input-type=module - a ORG_ID <ops/dev-pair/callback-smoke.mjs` on the host.
   The slot token is read inside the container and excluded from the receipt.
6. Run `observe-fixture.py PENDING STAGED SEED BROWSER CALLBACK >observation.json`
   on the sanitized probe outputs. Send `reconcile --observation observation.json`
   only after observing the expected slot.
   The JSON carries the pending `operation` ID, staged `candidate` ID, `slot`,
   `scope: "synthetic-loopback"`, `artifacts` mapping both roles to their SHA-256,
   and `checks` with `browser_rpc`, `callback_allow` and `callback_deny` each true.
   A mismatch leaves the attempt pending. Repeat for B and then use
   `begin-rollback --generation N` and replay A. If the prior slot is the one still
   serving and passes the same probes, reconciling that observed slot clears the
   pending attempt at the existing generation. The journal makes the result visible
   across CLI restarts. Observations are operator attestations in S1.
7. Stop only labelled fixture containers and the scoped Supabase project. Close
   the fixture tunnels and browser context, remove short-lived token and cookie
   files, and compare the incumbent and unrelated workload identities and states.

Both trial slots use the same fixture database. The rehearsal changes the selected
workload and preserves fixture rows. It does not run down-migrations, migrate the
incumbent, or establish recovery for a changed or incompatible schema. Synthetic
retention and migration-effect gates are in the
[cutover contract](../../specs/170-paired-dev-release/contracts/cutover.md).
