# DEV pair test contract

## Inputs and output

The CLI accepts full committed Gateway and Hub refs from their respective worktrees and
stages synthetic targets only. A controller-owned immutable staged record contains the
requested, base, complementary and integrated refs and artifact digests, platform and
toolchain fingerprint, complete build inputs, contracts, Auth/SQL/legacy target IDs,
schema-effect receipts, prior generation, operator, timestamps and qualification receipts.
The operation journal holds activation state and rollback deadlines. Keep credentials out
of both records. Validate the deployed identities against the admitted record.

Suggested commands for the planned CLI:

```text
minion dev-pair preflight --gateway-worktree ./minion --hub-worktree ./minion_hub --db local
minion dev-pair stage --preflight <preflight-id>
minion dev-pair status
minion dev-pair promote --candidate <candidate-id> --expect-generation <n>
minion dev-pair rollback --expect-generation <n>
```

## S0 acceptance

From the exact PR tree, run `PYTHONDONTWRITEBYTECODE=1 python specs/170-paired-dev-release/prototype/test_pair.py -v`
on Linux with Python 3 and no credentials. Each test creates a fresh temporary directory.
The test harness supplies the exact A/B synthetic refs, build hashes, protocol contracts,
schema hash and named synthetic evidence. The receipt binds sorted compact JSON of
`{"pair": <manifest>, "prior_generation": <integer>}` using SHA-256. The receipt remains
caller-generated test data. The fixture exercises local state and performs no network,
Git integration, schema verification or service control.

| Case | Expected public CLI outcome |
| --- | --- |
| Empty, first promotion, replacement, rollback | Status starts at generation 0 with no pair. A, B and prior A are observed at generations 1, 2 and 3. |
| Compatible identical submission | Fresh receipt for the installed pair returns identical state at the current generation. |
| Two contenders at generation 0 | One succeeds and one reports a stale generation. |
| Same staged B retried after A advances | Reusing B's generation 0 files with caller generation 1 fails with `stale candidate receipt`. Editing only the receipt's generation fails its digest. State bytes stay unchanged. Fresh fixture evidence for generation 1 succeeds. |
| Invalid contract, receipt, schema, target or unexpected manifest fields | The requested transition is refused before changing the current pair. Cases cover both compatibility directions, required RPCs, changed Gateway revision, PRD target, in-place schema change, and an unknown manifest field. |
| Rollback across fixture DB identities | The current pair stays active and the CLI requires external retention proof. |

This proof covers local compare-and-swap, exact fixture digest/generation binding and
atomic state replacement. Live freshness additionally requires a trusted staged-record
issuer and the base, complementary artifact and complete input comparisons above.

## S1 acceptance

Run `python3 -m unittest discover -s ops/dev-pair -v` with Python 3.11+, Git and
Node on Linux. Use Python 3.12+ for the guarded Hub runtime launcher.
The [S1 CLI](../../../ops/dev-pair/README.md) integrates explicit committed bases
and revisions into private bare repositories. It stages both artifact digests,
the slot, synthetic target identities and the observed SQL ledger. It rejects
dirty worktrees, merge conflicts, stale and corrupt records, incomplete observations
and data/schema identity changes. The readback contract requires independently
observed Hub launch and archive, Gateway container start and image, and data
and ledger identities to bracket both browser and callback smoke. The
supervisor endpoint stays outside the Hub candidate's PID and mount namespace.
The co-located smoke path requires a single owned browser/callback relay and
matches its Hub HTTP socket to the protected supervisor and its Gateway socket
to the serving container's cgroup. A wrong or changed route preserves pending
state. Supabase startup requires a daemon probe already under the hard parent
cgroup budget. A provisioning timeout must remove its labelled services.
Protopi uses a separate rootless engine and fresh data root. The selected
reverse callback socket must belong to the server side of the registered SSH
master. The workstation smoke listeners and browser must belong to their
fixture scopes. Cleanup includes both hosts' process, socket and unit readbacks
and the private engine's labelled inventory. The retained volume stays in the
closed engine root.
The [historical S1 trial](../s1-verification.md)
and [review disposition](../s1-review-disposition.md) describe the prior runtime
and the new disposable regressions. Before completing S1, replay the guarded
launcher and readback as an integrated private pair on Protopi. The S1 journal
uses operator-owned evidence and cannot authorize shared destination writes.

## Canonical admission

All gates apply to the exact pair of integrated commits and deployed artifacts. Record
the two source revisions, full build identities, configuration and target fingerprints
on the same qualification bundle. An upstream CI green on a different head, an image
build result, and quick affected tests cannot substitute for these checks.

| Gate | Pass condition |
| --- | --- |
| Exact repository checks | Use Gateway's required CI qualification for the integrated commit (including required validation, tests, protocol and artifact jobs) and Hub's `bun run check`, `bun run test`, `bun run build` and required CI. For changed UI require `bun run a11y`, the QA page gate on the affected routes, design and token lint, RBAC/route contracts and Paraglide checks. A cold build is not a waiver for checks. Any equivalent must be owner-approved in advance with named coverage, exact inputs and comparable evidence. [Gateway policy](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/CONTRIBUTING.md#ci-scope-and-cancellation), [Hub policy](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/AGENTS.md#L34-L42), [Hub a11y](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/AGENTS.md#L188-L201) |
| Freshness and artifacts | Ref movement, conflicts, dirty worktrees and affected-test failures stop staging. A persisted candidate with a stale generation, either changed base or changed complementary/input identity fails before mutation. Re-preflight and requalify to get a new ID. Read back both running artifact IDs and integrated revisions. Reuse only bytes qualified against the complete matching input fingerprint and constraints. |
| Runtime replay | Pass [runtime replay](replay.md#runtime-replay-required-for-admission) on private disposable endpoints. Verify external sign-in over HTTPS/WSS, challenge, successful authorized RPC, a nonempty exact callback projection, a second Gateway with disjoint org scope, and tenant allow/deny results. Preserve the sanitized correlated evidence. |
| Ownership and fencing | During a held lease, old reusable, direct, rerun and rollback paths cannot mutate Protopi. Old Git integration and revoked alias authority cannot mutate either Vercel alias. Probe disagreement between aliases, bypass origins, old relative Hub token/API calls, old socket writes, and both generations' callbacks. Qualify an incumbent or begin in maintenance. Apply [cutover](cutover.md). |
| Recovery | Inject a crash or lost acknowledgement after every external write, including between alias updates. Prove recovery across restart before another operation. Verify partial migration-series handling, committed write retention or owner-approved fixture discard, delivery recovery fence and 40-second shutdown, and refusal on ambiguous effects or expired rollback. |
| Data targets and schema | Run [both target classes](data-targets.md) on separate synthetic data. Verify Auth/SQL/legacy swaps and mutation denials, named schema invariants or repair markers, positive deficit, independent error classes, least-privilege reads and FACES administrator denials. The fallback needs authorized route and compatible reachable destination. |
| Cold and warm qualification | Before first activation, complete the resource-qualified cold/warm matrix for the chosen artifact and both supported staging routes if both can promote. Measure separate build, publication, transfer, activation and paired smoke phases from the [fixed boundary](../baseline.md#paired-promotion-measurement). Preserve throughput evidence and any owner-approved variance in the run budget. |

Independent Standards and Spec re-review and owner approval are required before any
canonical cutover. The current PR authorizes the fixture and documents future gates.
