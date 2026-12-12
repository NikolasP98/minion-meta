# Canonical DEV cutover contract

This contract covers the synthetic paired DEV service. Canonical activation depends on
owner approval, the [admission checklist](validation.md#canonical-admission), and proof
that both destinations enforce these rules.

## Establish one writer at both destinations

1. Inventory DEV writers before granting the controller authority. Include the reusable
   rollout from a caller commit, direct `workflow_dispatch`, reruns, failure rollback,
   host logins and automation, Vercel Git integration, alias API tokens and project admins.
   Record the observed mapping of both aliases and existing Gateway. Qualify the incumbent
   against the full pair checks to admit generation zero, or start in explicit maintenance.
   A historical alias mapping alone supplies only recovery context.
2. Freeze DEV admissions and drain or cancel existing deploy jobs. On Protopi revoke the
   legacy DEV deploy identity's direct ability to run mutable SSH commands, invoke Docker
   or write Compose, service and route configuration. Terminate its existing sessions
   and wait for all their jobs, privileged child processes and queued writes to settle.
   Disable any autonomous replacement path for the service. CI and operators submit
   requests to the controller. Only the DEV controller's host enforcer can modify the
   canonical service, state or route. Verify this at the host using an old workflow,
   direct invocation and rerun during a held controller lease. Ending a workflow or
   rotating a key alone cannot attest that an existing session stopped.
3. Remove independent assignment of both DEV domains from branch and Git integration
   settings and revoke routine alias write access. Put the canonical aliases in a
   dedicated DEV-only project whose writer can target only that project. If project
   permissions cannot enforce the boundary, isolate the project and its credentials in
   a separate control account. Neither the controller nor a staging principal receives
   PRD authority. Verify on disposable aliases that an old Git delivery, its rerun,
   direct alias calls and non-controller credentials cannot mutate either alias. Record
   provider and host readbacks of the resulting grants. Platform or host emergency
   administration is a break-glass procedure that first freezes and fences the lane.
   If pre-existing access or an outstanding write cannot be ruled out, stay fenced.
4. Both aliases point to one protected DEV ingress with a single durable active-generation
   record. Routine promotion updates that record through the controller and leaves the
   aliases on the ingress. Initial transfer and later provider repair still require two
   external alias writes. Fence both public domains before the first write and until
   both resolve to the expected ingress. Retire direct access to old canonical deployments,
   including deployment URLs and cached-edge paths that could still accept requests.
   Verify the fence at both domains and old origins during disagreement. If the deployment
   platform cannot prove this control, canonical activation stays disabled.

The separate PRD trigger, deploy credentials, projects and routing retain their existing
authority. DEV ownership probes use synthetic services and disposable aliases.

## Fence requests and effects as a pair

The controller owns a durable, monotonic fencing token for each activation or recovery
operation, separate from the serving generation. The host adapter checks the token and
operation identity at every mutation. Both aliases and the Gateway consult the authoritative
generation and admission fence. Admission is fail-closed when the control record is
unreadable, the aliases disagree, or an operation is unresolved. Requests to private
release origins bypass the browser route only for scoped synthetic qualification probes.

- **Hub HTTP and token issuance.** The admitted manifest selects the immutable Hub and
  Gateway endpoints together. Bind browser requests to the bootstrapped release generation
  and its authenticated session. The trusted ingress sends a generation-bound assertion
  to the immutable Hub over an authenticated private path. The Hub checks generation and
  session before running any application endpoint, including relative API calls, server
  actions, and Gateway token issuance. Fresh initial requests can bootstrap the current
  generation. Stale or missing generation on existing app sessions requires reload and
  reauthorization before protected work. Keep generation-specific assets inert and
  protected responses out of shared caches.
- **Gateway WebSocket and RPC.** Require Hub-issued, expiring Gateway credentials with
  the same generation, endpoint audience, user and org scope. Fence the Gateway locally
  before activation. Check generation and admission on RPC and again at mutations or
  effect dispatch. Close old sockets at cutover, invalidate old generation grants and
  drain work already admitted. A pre-cutover socket may never mutate the next generation.
- **Gateway callbacks.** Configure a release-specific private Hub callback origin and use
  a credential scoped to the Gateway identity, generation and callback audience. Hub
  verifies it and derives allowed orgs from that Gateway's binding. A mutable default Hub
  alias and client-supplied org are insufficient callback authority. Old callbacks either
  complete under an admitted drain or fail before data access after the fence. New
  callbacks can access only the next pairing after admission.

In tests keep an old tab and socket open while pausing between steps. Exercise an old relative
token fetch, a protected API request and a write on the old socket. Send old and new
callbacks and probe both aliases during mismatch. Observe rejection or maintenance,
unchanged protected state and no mixed-generation requests. Reopen public admission only
after both aliases, both runtimes and all credentials resolve to one generation.

## Journal and recover external effects

Serialize transitions under a durable lease. Persist operation ID, fence token, expected
generation, candidate ID and prior artifacts, each write's intended target and observed
precondition before attempting it. Use the same operation ID for retries. After each
write persist the provider or host readback, runtime identity and external probe result
before advancing. Inject a crash or lost acknowledgement after every stop/start, route
or alias write, including between alias updates. Treat an unacknowledged write as
outstanding until an authoritative readback and settlement proof establish its state.
Do not issue an opposing write or admit another operation while a delayed write could
still take effect. If the provider cannot prove settlement, keep the ingress fenced.

Read the persisted candidate's generation, both integration bases, complementary
artifact and complete input fingerprint under the lease. Compare them to the current
records and attestations. A changed input, base or generation invalidates the staged ID.
Run fresh preflight, build as required and requalify to issue a new candidate ID.
Changing the expected generation argument cannot refresh an existing candidate.

## Rollback and retained state

Stage all migrations against a separate synthetic target. If migration A commits and B
fails, retain the failed candidate and its per-file results for diagnosis. Rebuild that
disposable target or forward-repair it and requalify before using it. The live database
and old pair are outside this migration lane.

Fence new work and drain admitted writes before changing the serving tuple. Record the
last verified recovery point with SQL and schema identities, compatible SQL data effects,
GoTrue state and signing/session policy, legacy data state, and Gateway queues, their
delivery checkpoints and unfinished effects. Require delivery recovery fence `1` and
verify the effective 40-second stop budget at replacement and rollback, including the
container stop configuration. Preserve prior state and receipts through the retention
window. [Protopi registry](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/.github/servers/production.json#L54-L66)

- **Compatible state.** Restore the prior artifacts against current state only when
  their schema and effect readers accept that state, writes stay visible, and admitted
  side effects can be accounted for without replay. Mint credentials in a new serving
  generation even when using the old artifact pair.
- **Disposable state.** For a synthetic candidate explicitly marked discardable before
  cutover, return to the verified retained tuple. Report the candidate writes that will be
  discarded, invalidate its sessions and isolate its queues. Require delivery evidence
  that no unknown outside effect can escape or replay.
- **Non-disposable or ambiguous state.** Hold maintenance when retention expired,
  a committed write cannot be preserved, queue ownership is unclear, or an external
  delivery is unresolved. Recover forward under the same journal with explicit owner
  approval. Never down-migrate or replay ambiguous work.

Test a multi-file migration failure, a post-cutover committed write with both rollback
policies, and a restart while reconciling the journal. Assert exact tuple identities,
visibility of preserved writes and one known disposition per admitted effect.
