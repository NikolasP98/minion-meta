# Spec 170 canonical activation handoff v1

Scope is shared synthetic DEV under the paired release controller. This receipt
defines the next isolated integration and the release window handoff to Kip.
It carries no authority to write either destination.

## Observed destinations

Read-only snapshot at 18:12–18:15 UTC on 2026-12-12.

| Boundary | Observed state and current writers |
| --- | --- |
| Protopi Gateway | `minion_dev_protopi_gw`, container `ca5a20ae07736b9626458f550aeaa57bd0fb5a36bd99b44a553120d6792bf97b`, Linux ARM64 image `sha256:10c300461caa86085aa698f7ce5c29639e0def2caf9ccd59a473badf039b8d34`, source `775811576a46df3d946cde00bcd71e129c8dd086`. Started 18:02:16.105 UTC, healthy, `unless-stopped`, effective 40-second stop timeout. Host network listens on port 18789. The host owns Compose files in `/home/minion/dev`, the external named volume `minion_dev_state` and Tailscale side of the service. Rootful Docker PID 908, zero restarts, 20 running containers including the DEV Gateway. Host available memory was 2,275,376 KiB at the sample. |
| Gateway routine writes | DEV Docker Release calls the reusable deployment from its own commit. Direct dispatch also accepts DEV. Old caller reruns, failure rollback, the repository's existing `DEV_SSH_PRIVATE_KEY`, the `minion` SSH identity and already authenticated sessions remain potential writers. Host administrators and Docker-group members retain emergency authority. Prove Watchtower's exclusion in effective container labels, confirm no active deploy/child session, and inventory timers and other host automation at the release window. [Caller and credential](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/.github/workflows/docker-release.yml#L287-L302) |
| Vercel DEV aliases | `devhub.minion-ai.org` and `minionhub-dev.admin-console.dev` both point to READY preview `dpl_GPNrSyi9C9DdtpWR8UFjn78v9AaA`, commit `b2a39b43d569e38535f23eddc8ddc5992e45fa12`, in `minion-hub`. Both project-domain records are still verified and Git-bound to `dev`. At snapshot Hub published `master` at `4c940acffc7a12b50e117d4a478b587dee076df8` and exposed no `dev` Git ref. Both public login routes returned 302. Git delivery and rerun, project administrators and alias API credentials remain writers until independently fenced. The old deployment URL and Git branch URL require bypass tests. |
| Worktree entry point | Private rootless fixture authority covers its own host scope and synthetic DB. The delta's Docker config ID and its archive SHA cannot stand in for the immutable published OCI digest accepted by the canonical controller. No checked path publishes the exact qualifying delta to a DEV-only OCI location or starts a canonical slot through #419 today. The #419 draft currently pins the existing shared GHCR repository and `minion_dev_state`. Neither grants an arbitrary worktree build its own synthetic state or scope-limited publication. [Controller draft](https://github.com/NikolasP98/minion-ai/blob/60393490779b61fedcc979a6587f364824c2a69f/deploy/compose/schedule-floor.py#L111-L123) |
| Compatibility | The current aliases plus Gateway give a recovery inventory. They lack a Spec 170 qualified generation-zero receipt. The historical Gateway protocol check skipped the missing DEV shared-package declaration and allows tolerated mismatch within its range. It cannot prove both release requirements, authenticated RPC, callback audience, data target or fencing. [Baseline](baseline.md) |

## Authority and cutover order

1. Finish [#1284 review](https://github.com/NikolasP98/minion-meta/pull/1284)
   and qualify the exact combined changes on the merged #1283 fixture base.
   Coordinate with the [#419 R-1 owner](https://github.com/NikolasP98/minion-ai/pull/419).
   Preserve the R-1 recovery floor, schedule data preflight and post-write
   rollback qualification from spec 171. A predecessor image forbidden by
   that schedule floor is also forbidden to this controller.
2. Qualify the exact Gateway and Hub inputs and a compatible retained
   rollback against current authority. The build path must publish the
   verified ARM64 artifact under an immutable DEV digest. Prove that the
   digest resolves to the expected image and source on host. Qualify the
   exact integrated repo gates and cold/warm resource limits and record the
   release's independently checked synthetic Auth, SQL, legacy and schema
   effects. A private S1 observation cannot authorize canonical writes.
3. Kip schedules one window and verifies explicit freeze. Drain DEV deploys,
   outstanding writes and authenticated sessions. Retire the legacy DEV
   writer and its existing shells and Docker/Compose privilege. Install the
   reviewed #419 limited identity and root-owned grant boundary. CI
   publishes a request receipt and operators submit one through the same
   controller. Verify denied legacy reusable, dispatch, rerun and rollback
   mutation throughout a held lease. Preserve PRD credentials and writers.
4. On disposable Vercel aliases demonstrate separate DEV-only project and
   principal, both domains fenced before assignment, old deployments
   unreachable through every origin, disagreeing domains closed, and a Git
   rerun or non-controller credential unable to mutate either domain.
   Provider metadata readback must accompany authenticated probes. Move
   canonical domains only after the rehearsal and approved prerequisites.
   Both domains then target the same protected ingress generation record.
5. Admit a qualified generation zero or begin in maintenance. The single
   controller reserves a generation and fence, holds the Gateway and both
   public routes, and performs the #419 grant handshake below. Probe both
   routes and the tentative pairing before confirming. Confirm the host,
   read back the same serving container, then open ingress once the two aliases
   and both runtimes prove one generation. Users get fresh generation
   credentials. Recheck regular external sign-in, authorized browser RPC,
   authenticated callbacks and stale tab/socket/callback denials.
6. For rollback, first fence and settle effects. Reuse the previous
   artifacts only after checking the current SQL, schema, auth and legacy
   target and the Gateway schedule/queue floor. Restore the verified
   compatible tuple with a new fence and generation. Keep known committed
   writes and effects. If the owner prior-approved disposable synthetic
   state reset, isolate the queues and record each discarded write. An
   ambiguous delivery, delayed alias write or unknown provider state keeps
   maintenance active. Follow the [cutover contract](contracts/cutover.md).

## #419 protected handshake

A routine DEV workflow publishes `protopi-paired-request-<requestRunAttempt>`
with schema version 1, channel `dev`, destination `dev-protopi`, repository,
`sourceSha`, digest, `requestRunId` and `requestRunAttempt`. Independently
verify action run, attempt and artifact IDs, original Docker Release
publisher, source tree and ARM64 OCI receipt. A request does not grant authority.

The protected host adapter writes root-owned `paired-grant.json` with
`operation`, `expected_generation`, `next_generation`, monotonic `fence`,
`image`, `revision`, `expires_at` (UTC epoch seconds), and `mode`
(`tentative` or `recovery`). The rehearsal bounds grant life to 300 seconds.
`next_generation` is exactly one greater than `expected_generation`.
The per-generation request and effect fence is distinct from #419's
operator maintenance hold. The hold denies the release command itself.
Opening a grant never opens the ingress or disables its generation fence.
The host retains a fence high-water across restart. A lower fence, changed
equal fence, expired grant, unauthorized role or wrong digest cannot
mutate. Revocation closes access first and needs an authoritative readback
of no outstanding write before another grant.

Use `release DIGEST REV OP` to prepare and `status OP` to read operation,
next generation, fence, digest, revision, container ID, disposition and
attempt. A non-null attempt in `outstanding` identifies a prepared host
with local authenticated readiness. A null attempt gives no authority to
confirm. The prepared attempt is 32 lowercase hex characters. Record it
and its exact container ID before `confirm DIGEST REV OP ATTEMPT`.
Serving status clears the attempt field. Compare the serving container ID,
operation, generation, fence, digest and revision with their recorded
values and recheck both routes before opening either domain.
A lost reply leaves recorded intent and blocks opposing writes until
authoritative settlement. After grant expiry, an already-open ingress
settles from both pending and acknowledged-but-uncommitted states by
readback of the exact recorded serving container and both
admitted aliases. An unavailable, split or in-flight result requires a
fresh operator-authorized, higher safety fence to close both destinations.
The safety fence receives its own persisted intent and readback keyed to
the unresolved release fence. A proved not-applied hold may retry that
same safety fence under freshly checked operator authority. A provider
must prove that a delayed old open can no longer land before recovery.
Check the lease deadline immediately before open and pass the deadline
to the enforcing adapter. A normal open acknowledgement uses the same fresh authoritative
post-open container, route and ingress evidence as a recovered
acknowledgement. A mismatch stays pending for a fresh safety fence.
Persist the verified acknowledgement and generation in one journal write.
A safety fence can close an ingress that already advanced. The journal
must reconcile that protected generation before issuing another release. `restore DIGEST REV --operation OP` is
operator-only under an approved exact recovery grant. Interrupted
recovery preserves the operation and next generation and advances the
fence after settlement of the original attempt. Persist the independent
recovery authorization, failed request and attempt, current data and
effects, deadline and selected retained pair before the restore. Pin the
restored container on the first authoritative readback and reject a
different container on every retry.

Run `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s ops/dev-pair -p 'test_cutover_journal.py' -v`
for the disposable adapter model. It exercises two alias writes, restart
after lost acknowledgement at each write, outstanding tentative attempt,
alias mismatch, one admitted generation and exact retained recovery.
The protected adapter rehearsal writes and reads a private atomic
`paired-grant.json`, rejects a lower or changed equal-fence grant, and
checks the distinct coordinator and operator invocation arguments. The grant
installer takes the same `floor.root/lock` flock as #419 and reads the current
grant, high-water, revocation, watchdog and host status under it. A
surviving `tentative.json` means the host is outstanding even if the
journal says serving. An opposing grant also needs an exact settled
runtime status from the protected in-lock inspector. The protected
`paired-generation.json` snapshot supplies the shared generation and fence.
Bootstrap and restart adopt the maximum fence and require the journal's
generation to agree with that protected snapshot. The host's
`next_generation` is release intent or host commit only. The
model uses injected commands with no SSH authority, Vercel client,
credentials or ability to admit a real browser request. Real destination adapters, request
and callback generation enforcement, and externally probed ingress remain
before activation.

## Data and capacity gates

Use a reachable synthetic origin with its own GoTrue issuer and tested
session flow. Bind SQL and LibSQL identities and migration effects. The
current aliases' data authority was not accessed in the read-only survey.
The canonical admission table requires both logical target classes on
synthetic data plus schema/tenant evidence. [Item 127](item:127) is owned by Kip and remains at “Needs you” in
version 3. Its intake covers a schema-first rule for DEV Hub and Gateway
and a CI smoke of the production build against the migrated disposable
schema. It has no approved typed missing-migration result or retrieval
authority yet. Bind those decisions before the S2 guard and fallback.
The production-backed DEV reader has separate deployment, facets and
privilege approval. Shipping that reader or querying live PRD data is outside a
synthetic activation. If rollout is synthetic-only, stage and prove that
route and the required denials without opening PRD access. An earlier
activation that omits the second logical class requires an explicit change
to the approved admission contract. [Data contract](contracts/data-targets.md)
· [Admission gates](contracts/validation.md#canonical-admission)

The live sample cannot qualify coexistence. An earlier private setup
crossed below the reserve after image import. Recheck provisioning and
slot launch with current charge and the aggregate reserve. Qualify the
full changed/dependency/migration matrix or an owner-approved variance
under the admission contract. No full build runs on Protopi outside its
verified budget.

## End-to-end measurement

Use one immutable changed-source pair with known authenticated Gateway
behavior. Start the stopwatch before the first agent CLI preflight or
source submission, whichever happens first. Align workstation, runner,
host and ingress clocks and preserve UTC boundaries plus per-process
monotonic seconds. Use one operation ID and release identity across phases.

| Interval | Raw boundaries |
| --- | --- |
| Source to qualified artifact | CLI start, affected and exact checks, native submission and queue, toolchain and dependency work, compile, packaging, immutable publish, complete ARM64 receipt and orchestrator fetch. Record cache prerequisites and actual hits. |
| Gateway-only comparison | Submission through running exact Gateway, required host HTTP and WebSocket smoke and authoritative serving readback. Also report the narrower native compile and build/publication intervals against hosted ARM64 109 s and 403 s. Historic 782 s includes two architectures, manifest and remote Gateway deploy, so describe coverage differences. |
| Paired end-to-end | The same start through ownership checks, transfer/load, host grant, quiesce/switch, both alias or ingress readbacks, external authenticated browser RPC and callback against the running SHA, journal settlement and open ingress. Separate any approval wait. |
| Recovery and repeat | Start rollback at accepted request, record fence/drain, restore, data/effect readback, both routes and authenticated compatible pairing. Repeat with exact inputs, report whether compile, packaging, publication, transfer and import actually ran. |

The 27.320 s private sample begins with a prepared archive, fixture and
incumbent. The revised private guards add preflight and verification, so
even that private interval must be timed again on the new head. Report the
paired result separately from the 782-second Gateway-only reference and
leave the 100× compile target open until demonstrated.
