# Release and DEV design evidence

## Current ownership

| Boundary | Observed source or runtime | Implication |
| --- | --- | --- |
| Gateway image | The Gateway DEV workflow uses native arm64 and amd64 jobs, exports per-platform registry caches and assembles a manifest. The same ref's deploy call consumes the release receipt. PRD still uses the default-branch `workflow_run` mechanism. | A local DEV lane can skip the amd64 job, registry push and manifest transfer. Keep the registered PRD workflow isolated. [Docker workflow](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/.github/workflows/docker-release.yml) |
| Protopi activation | CI uses a dedicated `minion` deploy identity. The running `minion_dev_protopi_gw` is a host-network Compose service. Compose lives in `/home/minion/dev`. The service mounts the existing `minion_dev_state` volume and the host Tailscale socket. CI preserves host-owned Compose and skips global prune. | Pin staging to a new service identity, bind/port, config, data, and lifecycle. Leave the incumbent volume and network credentials with the incumbent. Never run two writers against one state. [Registry](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/.github/servers/production.json) |
| Existing local-build path | Registry entry `prd-tenant-faces` uses `local_build: true`. Protopi uses `false`. The local-build branch compares Git refs, fetches and hard-resets its deploy checkout to the moving remote ref, runs the normal Compose build and restarts. Current PRD sampling deploys Netcup Swarm. | The existing branch is useful evidence of capability and cost constraints. Its checkout, build, and ownership semantics cannot implement a candidate pair. Reuse the immutable identity and rollback primitives from the GHCR and Swarm path where applicable. [Deploy workflow](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/.github/workflows/deploy-production.yml) |
| Gateway compatibility | Workflow reads source Gateway protocol and calls the shared npm package from a channel dist-tag. The package fails outside the accepted range, warns when the frontend leads within range, and allows equal. The workflow exits successfully when the declaration cannot be loaded. On DEV run 48943782678 it logged the skipped path for `@minion-stack/shared@next`. The checked out Hub uses shared 0.9.0, which accepts 1–3; Gateway source reports 3. | Exact artifact compatibility requires the deployed Hub's contract and feature requirements, the Gateway's accepted callback contract, running build identities, and authenticated end-to-end checks. A protocol number alone cannot attest required methods, callbacks or schema. [Gate](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/scripts/check-protocol-compat.mjs), [DEV gate receipt](https://github.com/NikolasP98/minion-ai/actions/runs/48943782678/job/150537678243) |
| Hub alias | Vercel project `minion-hub` maps both `devhub.minion-ai.org` and `minionhub-dev.admin-console.dev` to Git branch `dev`. Their live assignment points to July 25 deployment `dpl_GPNrSyi9C9DdtpWR8UFjn78v9AaA`, SHA `b2a39b43d569e38535f23eddc8ddc5992e45fa12`. Git lists `master` and no current `dev` ref. | Treat the current alias as unqualified for the current Gateway until exact paired smoke passes. Determine canonical alias ownership on a disposable alias before transferring both aliases to coordinated activation. Keep previews separate. |
| Hub data | `db-migrate.ts` only applies on Vercel production or a forced run and tracks `public.hub_migrations` separately from the root-owned Supabase ledger. Hub QA uses Postgres 17, GoTrue, a checked-in schema-only dump, a migration-ID-only ledger, synthetic fixtures and a legacy SQLite compatibility database. | Use Hub's runner and QA seed for DEV, preserving the migration authority and FACES policies. The snapshot refresh command opens PRD and is excluded from the DEV procedure. [Runner](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/scripts/db-migrate.ts), [QA stack](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/docs/qa-stack.md) |
| Hub QA gateway | `dev:local --gateway` starts a synthetic gateway from an overridable image, creates isolated auth and seeded org assignments, and configures Gateway→Hub metrics callbacks. It assumes `127.0.0.1:18789` with host networking and fixed Compose project/service names. Protopi's live DEV gateway already owns that port. | Reuse fixture logic, parameterize instances and network destinations before simultaneous hosting, and supply no live provider keys. Candidate rollback must preserve its own state and production access boundaries. [Gateway bootstrap](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/scripts/qa/gateway-bootstrap.ts) |

## Build cache design

Gateway builds run in two native GHA runners with registry BuildKit scopes `-cache:amd64`
and `-cache:arm64`, both `mode=max`. DEV and main share a scope for each architecture.
GHA pnpm-store cache in general CI keys by runner OS, scope suffix and lockfile hash.
It is separate from registry BuildKit build layers. Gateway Dockerfile copies manifests and
lock first, but also copies all of `scripts/` before the dependency install. Broad source
copy and `GIT_COMMIT` precede the bundled build with compile-time Git identity, so changing
those inputs can miss the compiled layer. High cost also sits in context transfer, package
installation, recursive permissions, export/compression and both registry writes. Moving
Git identity to later packaging requires proving that all consumers see the correct runtime
revision. Never use labels alone to declare that old compiled bytes are the new commit.

Prioritize separating immutable toolchain/CLI layers, package-manager data and workspace
manifest inputs, compile, and final runtime packaging. Use a persistent per-arch builder
with disjoint trust scopes for untrusted previews. Bind reusable exact artifacts to the
full input fingerprint including platform ABI, base digest, workspace manifests and lock,
native tool versions, generated inputs, source trees, build flags and expected output
hash. Feature PR cache writes must be isolated from caches trusted for canonical releases. Cache solely
by its input identity. Verify the registry source and content digest before reuse. Run
reproducibility checks on two clean builders. [Gateway Dockerfile](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/Dockerfile), [GHA pnpm cache](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/.github/actions/setup-pnpm-store-cache/action.yml)

Vercel clones each source and restores its own prior build cache. It ran Bun installs
below 0.5 seconds in the sampled warm builds but still completed Vite/SvelteKit builds
and output tracing. The local fixture compares repeated full builds with outputs retained.
Vite HMR and tsdown watch measure incremental dev work. They have different guarantees
from a Vercel bundle or immutable release image. Vercel's prebuilt input path is a
qualification candidate. It must prove packaging identity, routing, environment scope,
and migration behavior before any release use. Existing PRD migration ownership stays.

## Data selection, browser origin and item 127

The S2 frontend reads a target marker from server-owned deployment configuration and
validates it against the resolved target class. Bind the synthetic database identity to a provisioned instance marker and expected Auth issuer. The existing loopback/port predicate identifies QA mode for local use and is insufficient as the deployment identity on a shared host. The picker or link navigates to a separate,
explicitly named deployment that already has the intended target. It never changes a
live session's database. User-visible copy shows `Database: Local fixtures` or
`Database: Production` separately from gateway version/channel.

Local Supabase has independent Auth issuers, signing keys, cookie origins and users.
Hub's browser and server Supabase clients currently read the same `PUBLIC_SUPABASE_URL`.
Loopback works only with an explicit local/SSH test arrangement. A user-facing fallback
requires a real, reachable protected HTTPS Hub origin and Supabase browser API there,
with private connectivity for SQL and approved Auth redirect URLs. Prefer testing a
private Protopi Hub origin that proxies only the needed Supabase API routes behind
authorized operator access. This keeps SQL and service keys private and routes a browser
without relying on its loopback. A Vercel-hosted Hub targeting that backend additionally
needs a private, qualified Vercel server-to-database route and testable egress identity.
Never expose raw Postgres, default QA demo credentials, or accept a token from another
target's Auth issuer. Treat access approval, OAuth callback/cookie behavior, WSS and
session restart as real deployment gates. Block direct PRD-target writes in DEV unless
an existing authorization allows them. The spec and the tests use synthetic fixtures
for both labeled targets.

Before wiring the UX, match the reported item 127 to its authoritative proposal and
reuse its typed guard or agree an additive interface with its owner. The GitHub issue
number 127 and Spec Kit number 127 are different namespaces from this task's intake
items. The guard computes required migration identities at build time and checks a
small allowlisted read-only ledger result on the server. A positively known set
difference may emit `SCHEMA_BEHIND`; absent grants, a missing/unknown ledger without a
known baseline, a DB outage, and arbitrary SQL exceptions may not. Log the detail
privately. The link carries a supported logical route, dropping tenant-specific IDs,
arbitrary redirects and secrets. Re-authenticate on the target. Fall back to its safe
section landing if there is no fixture mapping. Test server and browser authorization
for each mapped route. Existing FACES tenancy and PRD migration path stay authoritative.
