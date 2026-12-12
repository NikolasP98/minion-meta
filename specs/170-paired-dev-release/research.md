# Release and DEV design evidence

## Current ownership

| Boundary | Observed source or runtime | Implication |
| --- | --- | --- |
| Gateway image | The Gateway DEV workflow uses native arm64 and amd64 jobs, exports per-platform registry caches and assembles a manifest. The same ref's deploy call consumes the release receipt. PRD still uses the default-branch `workflow_run` mechanism. | A local DEV lane can skip the amd64 job, registry push and manifest transfer. Keep the registered PRD workflow isolated. [Docker workflow](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/.github/workflows/docker-release.yml) |
| Protopi activation | CI uses a dedicated `minion` deploy identity. The running `minion_dev_protopi_gw` is a host-network Compose service. Compose lives in `/home/minion/dev`. The service mounts the existing `minion_dev_state` volume and the host Tailscale socket. CI preserves host-owned Compose and skips global prune. | Pin staging to a new service identity, bind/port, config, data, and lifecycle. Leave the incumbent volume and network credentials with the incumbent. Never run two writers against one state. [Registry](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/.github/servers/production.json) |
| Existing local-build path | Registry entry `prd-tenant-faces` uses `local_build: true`. Protopi uses `false`. The pinned workflow assigns validated `source_sha` to `prepare.outputs.ref`. Its local branch fetches that SHA and then compares and hard-resets the deployment checkout against `origin/<SHA>`, which normally has no remote-tracking ref. | The path can fail before the Compose build. Success was unobserved and the lane does not run on Protopi. The sampled PRD rolls out to Netcup Swarm. Reuse verified immutable-image and rollback primitives where applicable. [Workflow outputs](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/.github/workflows/deploy-production.yml#L77-L83), [Local reset](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/.github/workflows/deploy-production.yml#L511-L526) |
| Gateway compatibility | Workflow reads source Gateway protocol and calls the shared npm package from a channel dist-tag. The package fails outside the accepted range, warns when the frontend leads within range, and allows equal. The workflow exits successfully when the declaration cannot be loaded. On DEV run 48943782678 it logged the skipped path for `@minion-stack/shared@next`. The checked out Hub uses shared 0.9.0, which accepts 1–3; Gateway source reports 3. | Exact artifact compatibility requires the deployed Hub's contract and feature requirements, the Gateway's accepted callback contract, running build identities, and authenticated end-to-end checks. A protocol number alone cannot attest required methods, callbacks or schema. [Gate](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/scripts/check-protocol-compat.mjs), [DEV gate receipt](https://github.com/NikolasP98/minion-ai/actions/runs/48943782678/job/150537678243) |
| Hub alias | The Dec 12 baseline observed Vercel project `minion-hub` mapping both `devhub.minion-ai.org` and `minionhub-dev.admin-console.dev` to Git branch `dev`. Both pointed to July 25 deployment `dpl_GPNrSyi9C9DdtpWR8UFjn78v9AaA`, SHA `b2a39b43d569e38535f23eddc8ddc5992e45fa12`. Git listed `master` without a current `dev` ref. | The mapping has no admitted generation. Rehearse authority on disposable aliases. Qualify the incumbent or start in maintenance. |
| Hub data | `db-migrate.ts` only applies on Vercel production or a forced run and tracks `public.hub_migrations` separately from the root-owned Supabase ledger. Hub QA uses Postgres 17, GoTrue, a checked-in schema-only dump, a migration-ID-only ledger, synthetic fixtures and a legacy SQLite compatibility database. | Use Hub's runner and QA seed for DEV, preserving the migration authority and FACES policies. The snapshot refresh command opens PRD and is excluded from the DEV procedure. [Runner](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/scripts/db-migrate.ts), [QA stack](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/docs/qa-stack.md) |
| Hub QA gateway | `dev:local --gateway` starts a synthetic gateway from an overridable image, creates isolated auth and seeded org assignments, and configures Gateway→Hub metrics callbacks. It assumes `127.0.0.1:18789` with host networking and fixed Compose project/service names. Protopi's live DEV gateway already owns that port. | Reuse fixture logic, parameterize instances and network destinations before simultaneous hosting, and supply no live provider keys. Candidate rollback must preserve its own state and production access boundaries. [Gateway bootstrap](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/scripts/qa/gateway-bootstrap.ts) |

## Build cache design

The sampled Gateway workflows used native GHA runners with registry BuildKit scopes
`-cache:amd64` and `-cache:arm64`, both `mode=max`. DEV and main shared a scope for
each architecture.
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

Vercel restored its prior build cache in the observed warm logs. Timed Bun installs
there were below 0.5 seconds, with Vite/SvelteKit builds and output tracing still executed.
The local full Gateway build cleared compiled outputs while reusing installed dependencies.
Vite HMR and tsdown watch measure incremental dev work. They have different guarantees
from a Vercel bundle or immutable release image. Vercel's prebuilt input path is a
qualification candidate. It must prove packaging identity, routing, environment scope,
and migration behavior before any release use. Existing PRD migration ownership stays.

## Boundaries that require enforcement

The pinned reusable DEV rollout runs the caller's workflow version. Direct dispatch
also accepts DEV. Both its activation and its failure rollback reach the host outside
the future controller. Vercel Git assignment is an independent alias writer. The
[cutover contract](contracts/cutover.md) therefore requires enforcement at both
destinations, including old requests that outlive a workflow change.
[Caller workflow](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/.github/workflows/docker-release.yml#L281-L302),
[Dispatch](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/.github/workflows/deploy-production.yml#L41-L60),
[Failure rollback](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/.github/workflows/deploy-production.yml#L761-L794)

Hub is a long-lived SPA with a five-minute update poll and relative API/token routes.
The pinned Gateway callback client uses the Hub origin in `gateway.hubMetrics`.
An alias change can leave an old tab with an old socket while its next relative API
request lands on a new Hub. Gateway callbacks have the corresponding risk if they use
the mutable Hub alias. Version compatibility and a pinned browser WS endpoint cannot
prove generation consistency across those surfaces.
[Hub SPA](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/svelte.config.js#L51-L59),
[Token route](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/src/routes/api/servers/%5Bid%5D/token/+server.ts#L42-L77),
[Callback client](https://github.com/NikolasP98/minion-ai/blob/775811576a46df3d946cde00bcd71e129c8dd086/src/gateway/channel-hydrate.ts#L70-L98)

Hub shares its Supabase URL between browser and server clients and uses separate
SQL and legacy data connections. The QA predicate gives loopback mode, and the
production migration pipeline can apply one SQL file at a time. Worktree inputs
cannot select privileges on any of these surfaces. The [data target contract](contracts/data-targets.md)
sets the separate synthetic and reviewed reader constraints and records the pending
item 127 dependency.
[Migration transactions](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/scripts/db-migrate-core.ts#L31-L49)
