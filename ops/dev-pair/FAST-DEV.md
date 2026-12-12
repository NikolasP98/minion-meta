# Agent worktree deploy to the private Protopi fixture

Use the provisioned private fixture from [Spec 170](../../specs/170-paired-dev-release/fast-artifact.md).
Start with a verified incumbent in the scoped journal, the exact base ARM64
image loaded in the private classic Docker store, and the checked Hub,
browser, relay and SSH scopes running. The fixture uses synthetic data.

## Prepare the artifact

The reviewed lane accepts one approved version-source change and one exact
builder artifact. Both the worktree and build submission must run the same
Git tree policy check before staging or packaging.

```bash
python3 "$fast/fast_artifact.py" --worktree "$gateway" --base "$base" --revision "$revision"
```

Any path other than `src/version.ts` requires the full build path. The version
marker is optional for build and apply. The reviewed run used a fixture-only
marker to verify the result independently through WebSocket. The
[item 136 builder workflow](https://github.com/NikolasP98/minion-ai/blob/f18d0fb/.github/workflows/item136-fast-delta.yml)
shows the checked Git bundle, package versions, resource limits, read-only
dependency reuse, one-layer packaging and Docker import test. It uses
the [offline build script](build-arm64-delta.sh) and the
[delta packer](arm64-delta.py). The archive relies on the resident parent
layers of the exact base image in the
[Docker 29.3 classic loader](https://github.com/moby/moby/blob/docker-v29.3.0/daemon/internal/image/tarexport/load.go#L100-L129).

Download the immutable builder result to the operator workstation. The
independently reviewed [approval](fast-artifact-approval.json) pins the
runner, source tree, base, candidate ID, layer and compressed and
uncompressed archive identities and sizes. A changed candidate needs a new
reviewed approval. A same-directory checksum carries no import authority.
Install the exact `fast_host.py`, `fast_artifact.py` and approval and `gateway-readiness.mjs` alongside
the existing host fixture helpers in the owned disposable root before
bootstrap. Use the matching combined checkout for `fast` and `pair_tools`.

## Admit and roll back

Run from the clean Gateway worktree that produced the artifact. Use the
trusted paired fixture tools from the qualified checkout and an empty
mode-0700 evidence directory per operation.

```bash
python3 "$fast/fast-private.py" apply \
  --pair-tools "$pair_tools" --state-dir "$journal" --bridge "$bridge" \
  --seed "$seed" --generation "$generation" --evidence "$evidence" \
  --artifact "$delta" --hub-worktree "$hub" --hub-artifact "$hub_bundle"
```

The CLI acquires an engine-wide transition lease and checks the incumbent's
immutable container, Hub process, owned browser and callback routes, and
synthetic data identities before preparing a stop. It verifies the
integrated version-only Git tree and archive lineage before sending a byte.
The owned host import repeats the bounded verification against its own
resident base and loads the verified file handle. An already-loaded exact
image is reused. Startup waits for authenticated loopback Gateway health
and rechecks the exact running container before browser smoke. Admission
requires fresh bracketed browser and callback
observations. Pass `--expect-version` to require a named authenticated
Gateway version in addition to the image identity.

Use the named journal generation to roll back to its previous candidate.

```bash
python3 "$fast/fast-private.py" rollback \
  --pair-tools "$pair_tools" --state-dir "$journal" --bridge "$bridge" \
  --seed "$seed" --generation "$generation" --evidence "$evidence"
```

Rollback verifies the exact retained image before any stop. On a failed
probe, retain the pending record and invoke recovery with the same journal
and generation.

```bash
python3 "$fast/fast-private.py" recover \
  --pair-tools "$pair_tools" --state-dir "$journal" --bridge "$bridge" \
  --seed "$seed" --generation "$generation" --evidence "$recovery_evidence"
```

A pre-acquire nonce persists before the first SSH command. The same
scope, journal and nonce can obtain the same lease after a lost reply.
The engine keeps a closure record for every cancelled or released nonce
for the whole scope. A delayed begin cannot revive a cancelled intent.
If a reply was lost before admission or after settlement, run
`recover` with the journal's current generation to close just that intent.
Recovery of an actual pending transition restores and re-observes the
prior image against the same synthetic state. Unknown slot identity, pending launch or route leaves the
lease and journal pending for scoped investigation or expiry. The
Gateway timer is armed after exact container creation and before start.
At its deadline it can stop only that container ID in the recorded
engine and slot, even if a lost transition still owns the routine lease.
The private fixture owner may use the engine's independent hard expiry. Canonical
admission requires the separate Spec 170 ownership and runtime gates.
