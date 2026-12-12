# Paired DEV replay evidence

## Offline source checks for the recorded trial

From the meta root, set `ITEM136_HUB_GIT` to a Hub Git checkout containing
`4c940acffc7a12b50e117d4a478b587dee076df8`. The original workspace copy,
`.local/item-136/hub`, is one option. The command reads committed objects and the
historical [receipt](../evidence/synthetic-pair.json). It needs no service or credentials.

```bash
ITEM136_HUB_GIT=.local/item-136/hub python - <<'PY'
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

receipt = json.loads(Path("specs/170-paired-dev-release/evidence/synthetic-pair.json").read_text())
hub, database = receipt["hub"], receipt["database"]
ref = hub["revision"]
repo = os.environ["ITEM136_HUB_GIT"]

def git(*arguments):
    return subprocess.check_output(["git", "-C", repo, *arguments])

def sha256(content):
    return hashlib.sha256(content).hexdigest()

assert git("rev-parse", f"{ref}^{{tree}}").decode().strip() == hub["sourceTree"]
assert sha256(git("show", f"{ref}:bun.lock")) == hub["bunLockSha256"]
harness = git("show", f"{ref}:scripts/qa/gateway.ts")
port_line = b"export const GATEWAY_PORT = 18789;"
assert harness.count(port_line) == 1
harness = harness.replace(port_line, b"export const GATEWAY_PORT = 18891;")
assert sha256(harness) == hub["fixtureHarnessFileSha256"]
ledger = git("show", f"{ref}:supabase/qa/baseline/ledger.sql")
paths = git("ls-tree", "-r", "--name-only", ref, "--", "supabase/migrations")
versions = set(re.findall(rb"INSERT INTO public\.hub_migrations VALUES \('(\d+)'", ledger))
versions.update(re.findall(rb"^supabase/migrations/(\d+)_[^\n]+\.sql$", paths, re.M))
assert len(versions) == database["ledgerVersions"]
assert max(versions).decode() == database["latestVersion"]
assert sha256(b"\n".join(sorted(versions)) + b"\n") == database["newlineDelimitedOrderedLedgerSha256"]
print(f"Hub source tree, lockfile, port override and expected {len(versions)} migration IDs verified")
PY
```

This reconstructs expected source identities. The checked-in runtime summary records an
historical Vite and SSH loopback trial with cached arm64 image, one Gateway and one
synthetic data setup. Its callback fields record HTTP status. The receipt lacks a
parsed nonempty projection and a second Gateway trace. The ID hash attests neither
execution nor schema effects. The revised PR makes no additional runtime observations.

## Runtime replay required for admission

Before any canonical activation, commit an executable replay entry point and a sanitized
receipt bundle from a fresh, disposable synthetic deployment. This gate remains open.
Bind the replay to fixed Hub/Gateway source and artifact IDs, Auth/SQL/legacy targets,
seed and invariant definitions, selected private scope, and explicit loopback ports,
tunnel direction/endpoints or protected external origins. Prove each listen address and
origin constraint before sign-in. Use short-lived synthetic credentials held outside
commands and evidence. Record teardown and release all allocated resources when done.

1. Provision two independent synthetic Gateways A and B, a fixture Auth issuer, SQL and
   legacy targets, and two disjoint org memberships. Seed at least one distinct channel
   projection for each Gateway, separate tenant allow/deny principals, and a synthetic
   FACES administrator. Record deterministic fixture IDs and Gateway-to-org links.
2. Bootstrap and apply migrations, record required schema-effect probes and run seed
   again. Assert exact fixture identities and memberships, pending versions, ambiguous
   migration disposition and isolation checks. A count alone cannot attest identity.
3. From a browser outside the host, sign in on the protected fixture origin over HTTPS.
   Capture an authenticated WSS challenge and read RPC for the expected Gateway and org.
   Record both runtime identities, dataset identity, generation and correlated request
   IDs. Test a second principal's denied tenant request and a FACES DEV credential denial.
4. Trigger actual Gateway-originated callbacks from both identities. For
   `/api/internal/channels/resolved` parse each response and assert the exact nonempty
   projections of its fixture-linked orgs, with no projections belonging only to the
   other Gateway. Verify the unauthenticated and stale-generation cases fail before
   data access. Test Hub API tenant authorization separately because hydration covers all
   orgs linked to one Gateway. [Hydration route](https://github.com/NikolasP98/minion_hub/blob/4c940acffc7a12b50e117d4a478b587dee076df8/src/routes/api/internal/channels/resolved/+server.ts#L10-L50)
5. Capture paired readback during the disposable cutover, then run the fencing and
   recovery cases. Include the scoped route, expected and observed target/generation,
   allow/deny decision, sanitized parsed identifiers, proven schema invariants and
   delivery/rollback disposition for each step. Preserve the allow/deny transcript and
   replay instructions beside the evidence.

Run the separate cold/warm artifact and transfer gate before activation. The historical
fixture excludes production data, hosted HTTPS/WSS, Vercel production output, full
authenticated tenant coverage, migration rollback and provider traffic.
