# Spec 162 local and CI qualification

Use an isolated branch off gateway `DEV` with no live environment or org data. Use repo Node 22 and pnpm. Create fixture state roots outside the source tree and do not reuse deployed SQLite. Inject fake channels and use synthetic authenticated WS principals.

1. Follow T001 first. Inspect the packed manifest and engine range, including compatibility with gateway Node `>=22.12.0` and the actual 22.x runtime. Run only its focused conformance test. Stop per T001 if any proof fails.
2. With the pilot off, run the legacy cases. With it on in fixtures, run accepted first-set/reset, refusal, restart, and cleanup-injection cases in the named tests in [tasks](tasks.md).
3. Use `pnpm vitest run src/gateway/server.flows-lifecycle.e2e.test.ts` for the focused joined SC-1/SC-2 fixture and `pnpm tsgo` for final type checking. Run the other touched file commands in their task rows. Never run root `pnpm test` here.
4. Work through the gate on the implementation PR: both Linux Node shards for the exact PR revision (or its GitHub PR test merge commit with the same head) must execute and pass before an owner can merge. Record the links, not just a generic check mark. No test here uses production data or enables the pilot live.
