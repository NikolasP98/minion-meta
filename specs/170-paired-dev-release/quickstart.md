# Stage a synthetic pair from a worktree

Use the [S1 worktree CLI and replay](../../ops/dev-pair/README.md) with full
Hub and Gateway commits and an operator-owned fixture directory. It integrates
both commits, stages artifacts and rehearses admission and rollback on private
Protopi endpoints. See the [S1 verification](s1-verification.md) for proofs and
the open qualification gates.

## Exercise the S0 prototype

Use the isolated meta worktree and Python 3 on Linux.

```bash
PYTHONDONTWRITEBYTECODE=1 python specs/170-paired-dev-release/prototype/test_pair.py -v
state_dir=$(mktemp -d)
python specs/170-paired-dev-release/prototype/pair.py --state-dir "$state_dir" status
```

The fresh status is generation 0. The test driver creates exact synthetic manifests and
receipts in separate disposable directories. It invokes the public CLI and verifies one
winner during a race, rejection of the same staged receipt when the caller advances its generation,
unchanged artifact reuse, both directions
of compatibility, a digest mismatch, and schema-safe rollback. The state file contains
the two refs, build hashes and the DB target/instance/schema with the latest generation
and owner. The fixture compares those inputs. Its local receipt does not attest live RPC
or browser behavior. Delete the temporary directory to remove status state.

For normal Hub work, use `minion run hub` from the meta worktree or follow Hub's
`AGENTS.md` and run `bun run dev:local` from its worktree. Both default to synthetic local
data on a host where the QA project owns the loopback ports. The worktree pair CLI is
synthetic-only. The existing operator command `minion run hub --prd` runs against its
configured backend and cannot grant release authority. The product's PRD-backed DEV
choice requires a separate reviewed deployment under the [data contract](contracts/data-targets.md). Use the
[contract](contracts/validation.md) for each slice's scope and evidence. Shared
DEV activation requires the S2 and S3 gates.


## Inspect the time-boxed Protopi trial

The fixture project is `minion-hub-item136-qa` under
`~/.local/state/minion-item136-qa` on Protopi. It runs the pinned Hub Supabase CLI
behind the `item136-qa-local` bridge. Ports 54421 and 54422 have loopback-only
bindings. The temporary app, gateway and SSH tunnel were stopped after smoke.
The timer `item136-qa-expire.timer` stops this fixture Supabase stack and retains
its volumes. Inspect scope and expiry from an authorized Protopi shell:

```bash
systemctl --user list-timers --all item136-qa-expire.timer
docker ps --filter label=com.supabase.cli.project=minion-hub-item136-qa --format '{{.Names}} {{.Ports}}'
```

Use the approved Hub repository QA bootstrap and seed against this isolated database.
Never refresh the committed schema snapshot as part of fixture setup. The
[synthetic runtime receipt](evidence/synthetic-pair.json) records the historical loopback
smoke. The [replay contract](contracts/replay.md) reproduces its expected source identities
offline. Hosted runtime replay, exact artifact transfer, and rollback evidence all gate
canonical promotion separately.
