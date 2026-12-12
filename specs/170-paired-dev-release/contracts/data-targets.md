# DEV database choices

The picker shows the verified database class for the current deployment, separately
from gateway channel and version. The choice navigates to a separately authorized origin
and starts its own session. A browser never switches the storage target of a running
process or transfers a session across target classes.

## Synthetic worktree lane

The pair CLI accepts only the synthetic target. Build and stage from disposable,
unprivileged sandboxes with deny-by-default egress, including a scoped package and
source mirror where builds require it. Permit only the assigned synthetic Auth/API,
Postgres, and legacy store plus test dependencies. Require separate fixture identity
for each service. Resolve and verify all three targets before launch and verify the
running configuration before qualifying a candidate. Keep staging artifact ingestion
separate from canonical publication. The run has no prod secrets, prod service network
reachability, deployment credentials, Docker/Tailscale sockets, or shared privileged
host mounts. Only the separate host/controller enforcer owns those handles needed to
operate the synthetic service. A literal `--prd` flag or environment value has no
release authority.

For externally hosted fixtures, use their own GoTrue issuer, normal sign-in, scoped
callback URLs, private SQL and controlled API egress. The loopback QA user-switch/login
helper remains loopback-only. An external route requires authenticated HTTPS and WSS
qualification from outside Protopi. These properties do not follow from the recorded
tunnel smoke. [Pinned QA predicate](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/src/server/dev-backend.ts#L34-L53)

## Reviewed PRD-backed DEV reader

Preserve the explicit production database choice through a separately reviewed immutable
reader deployment on a distinct authorized origin. An owner authorizes exact artifacts,
reviewed source and build policy, operators, allowed routes, issuer and all data identities.
Build it without PRD credentials or reachability. After independent approval, provision
only the reviewed immutable runtime through a restricted read facade. The worktree CLI,
mutable previews, synthetic controller and shared build cache have no route to this
deployment's credentials or publication authority. Publish only after independent readback
of expected Auth issuer/audience, SQL cluster and database identity, and legacy store
identity. On a swap or ambiguous identity, refuse service before data access.

- **Auth.** Use the approved production issuer for user authentication through a
  server-held session exchange. Do not pass production bearer tokens or backend keys
  to the browser in this reader lane. Disable the synthetic login helper and keep
  PRD authorization, cookie scope and session boundaries in force.
- **SQL and legacy data.** Expose reviewed org- and role-checked reads only through
  the facade. Require only data-plane read grants and read-only SQL transactions.
  Enforce the same principal and tenant restrictions on legacy reads. For schema
  inspection, provide a dedicated least-privilege read interface with a fixed ledger and
  invariant allowlist. The normal production build migration path and shared write
  credentials are outside this authority.
- **Effects.** Deny all mutations, including DDL, ledger writes, seeding, Auth admin,
  legacy writes and queues. Enforce this at route, credential and network boundaries.
  Exclude service-role and migration/seed credentials from the runtime and disable
  forced or automatic migration execution for the reader. It issues no DEV Gateway
  credentials or callback authority. Enforce FACES identity and tenant boundaries
  before rendering or resolving either dataset. Existing production tenant and
  gateway policies continue on the normal PRD path.

If existing shared Hub configuration cannot enforce these restrictions, expose only the
synthetic choice until the reader boundary is qualified. Test both logical target classes
using separately provisioned synthetic services. Swap Auth issuer, SQL target and legacy
target independently. Attempt a migration, seed, data write, `--prd` promotion and
DEV token exchange. Verify an authenticated FACES administrator gets no DEV Gateway
credential and cannot read another tenant. Check these denials at the data layer as well
as at the routes. [Migration runner](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/scripts/db-migrate.ts#L39-L68),
[GoTrue clients](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/src/server/supabase.ts#L7-L28)

## Item 127 and the missing-migration result

The authoritative [Orca intake](item:127) is owned by Kip. At version 3 it
awaits the owner's decision on the schema-first rule for DEV Hub and
Gateway and CI proof that the production build still runs against the
migrated disposable schema. The intake does not yet approve a typed
missing-migration result or evidence contract for the fallback. Bind
those decisions before S2 guard implementation. Data target discovery
and synthetic fixtures can be qualified independently.

A verified target must positively lack a required version against a known baseline to
produce `SCHEMA_BEHIND`. Separate that from unverifiable shape or identity, missing
ledger, missing grant, outage or arbitrary SQL failure. Where history is ambiguous,
an ID must be backed by named affected-schema invariants or an authoritative repair
marker. In particular, the pinned runner admits legacy collisions at `20260725030000`
and `20261204120000`. A single ledger record cannot establish both SQL files ran.
An unproven effect remains an explicit incompatible/unknown state until the contract
can classify it. [Historical collisions](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/scripts/db-migration-versions.ts#L1-L44),
[Hub CI repair probes](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/.github/workflows/ci.yml#L561-L584)

Show the fallback link only after the current user is authorized for the logical route,
the guard confirms a positive deficit, and the server can verify an allowlisted HTTPS
destination is serving the compatible synthetic generation. Carry only safe logical route
and parameters. Drop tenant IDs, sessions, credentials, write intent and arbitrary redirects.
Require a fresh destination session. Use the safe section landing for an authorized
logical route with no corresponding synthetic record, and hide the link for denied routes
or an unqualified destination. Test each outcome separately, including wrong issuer and
legitimate SQL errors that must not suggest a migration.
