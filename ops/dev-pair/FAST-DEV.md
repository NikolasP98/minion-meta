# Agent worktree deploy to the private Protopi fixture

Use the provisioned private fixture from [Spec 170](../../specs/170-paired-dev-release/fast-artifact.md).
Start with a verified incumbent in the scoped journal, the exact base ARM64
image loaded in the private classic Docker store, and the checked Hub,
browser, relay and SSH scopes running. The fixture uses synthetic data.

## Prepare the artifact

From the clean Gateway worktree, pass its exact descendant commit and the
pinned base commit to the native builder. The
[item 136 builder workflow](https://github.com/NikolasP98/minion-ai/blob/f18d0fb/.github/workflows/item136-fast-delta.yml)
shows the checked Git bundle, package versions, resource limits, read-only
dependency reuse, one-layer packaging and Docker import test. It uses
the [offline build script](build-arm64-delta.sh) and the
[delta packer](arm64-delta.py). The archive relies on the resident parent
layers of the exact base image in the
[Docker 29.3 classic loader](https://github.com/moby/moby/blob/docker-v29.3.0/daemon/internal/image/tarexport/load.go#L100-L129).

Transfer the build result directory to the operator workstation. Keep
`candidate.tar.zst`, its checksum and `provenance.json` together. A lockfile,
package, plugin UI or deployment input change uses the complete build path.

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

The CLI checks the resident base and worktree before staging the pair. It
loads a missing candidate into the owned rootless engine and leaves an
already-loaded exact image alone. It starts the alternate slot and
requires a fresh correlated browser and callback observation before
admission. For a fixture build with a pre-agreed version marker, pass
`--expect-version` to measure that version in an authenticated connection.

Use the named journal generation to roll back to its previous candidate.

```bash
python3 "$fast/fast-private.py" rollback \
  --pair-tools "$pair_tools" --state-dir "$journal" --bridge "$bridge" \
  --seed "$seed" --generation "$generation" --evidence "$evidence"
```

Keep pending state on failed probes and follow the paired fixture recovery
runbook. Rollback uses the previously staged build identities and the same
verified synthetic schema. Both commands emit UTC phase boundaries and
monotonic durations. Canonical admission requires the separate Spec 170
ownership, repository and schema gates.
