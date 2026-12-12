# DEV pair test contract

## Inputs and output

The eventual CLI accepts full committed gateway and Hub refs from their respective worktrees.
No credentials enter the pair manifest. A record contains requested and integrated refs,
build IDs/digests, platform and toolchain fingerprint, exact artifact inputs, Hub/Gateway
contracts, database class and instance, schema ledger fingerprint, prior generation,
operator, stage timestamps, receipt links, activation status and rollback deadline. Verify
the runtime-reported identities and deployment metadata against the committed record.

Suggested commands for the planned CLI:

```text
minion dev-pair preflight --gateway-worktree ./minion --hub-worktree ./minion_hub --db local
minion dev-pair stage --preflight <preflight-id>
minion dev-pair status
minion dev-pair promote --candidate <candidate-id> --expect-generation <n>
minion dev-pair rollback --expect-generation <n>
```

For S0, run the fixture command described in [quickstart](../quickstart.md).

## Test matrix

| Gate | Pass condition |
| --- | --- |
| Source and scope | Clean committed refs and present objects. Ref movement, unresolved conflicts, dirty worktree and affected-test failure stop preflight/staging. Preserve all other worktrees and refs. |
| Artifact | Both running builds match immutable output identity and integrated revisions. Repeated identical submissions may reuse only qualified bytes under matching input fingerprint and runtime constraints. |
| Transport and callbacks | From the staged browser, sign in as a synthetic persona, resolve the expected DEV host, connect through challenge/auth, complete a required read RPC, and record the Hub's authorized callback response. Perform one negative cross-org callback and one wrong-contract pair. |
| Schema and UI | Apply existing/pending migrations to a synthetic candidate state. Re-run and verify deterministic ledger and seed. Confirm DB target indicator, missing-required-migration state, unrelated errors, safe fallback navigation and auth isolation. |
| Readiness | Probe candidate and incumbent independently. Probe canonical alias externally after convergence against both build IDs. Verify app readiness, WS/RPC and browser, including a tab loaded before activation. |
| Race and rollback | Two operators and a CI attempt share a generation. Exactly one commit succeeds. Inject crashes after lock acquisition, gateway activation and alias update. Reconcile before accepting more writes. Test retained-schema rollback and expired/unavailable rollback. |
| Production containment | Deploy records, routes and secrets stay DEV-scoped. Verify network and fixture data identities before applying SQL. Compare touched GitHub/Vercel targets to approved list. |
