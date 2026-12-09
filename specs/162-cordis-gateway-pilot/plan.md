# Implementation plan: Agent Builder data-method reload

**Spec** [162](spec.md) · **Scope** Slice 1, FR-01–05 and SC-1/SC-2 only
**Plan branch** `NikolasP98/spec-162-pilot-plan` → meta `dev`
**Build** `minion-ai` (`minion/`), isolated branch from fetched `origin/DEV`, one implementation PR to `DEV`

## Summary

Make an accepted `fileWriteDir` edit swap the three synchronous Agent Builder handlers between turns. Keep the old path as the default. Separate the adapter-owned generation from loader re-registration and preserve the existing boot-owned message-ledger hooks. [Research](research.md) records the source decisions.

## Technical context

- TypeScript, Node `>=22.12.0` and pnpm 10.29.3 at gateway commit `54dd2b6cebe`. CI's Node lane uses 22.x. Qualify the packed `cordis@4.0.0-rc.15` before wiring it. Only `src/plugins/lifecycle/` may import Cordis.
- Storage is the existing state directory, synchronous SQLite and admitted file roots. No schema or persisted config authority. Keep the message ledger in its original owner. See [state](data-model.md) and [interfaces](contracts/lifecycle.md).
- Test in synthetic orgs with local temp files, fixture auth and fake sockets. Focused `pnpm vitest run <files>` and `pnpm tsgo` locally. Never run root `pnpm test` on this machine. Full Node test shards run **in CI only**, on the final PR revision before merge.
- No relay/scheduler remount, new cross-org authority, dependency injection, real customer data, production DB reads, WhatsApp child or crash-recovery work. This plan does not authorize deployment or enable the switch in a live gateway.

## Constitution check

| Gate | Application before and after design |
| --- | --- |
| Spec before code, evidence and acceptance | Use reviewed spec 162 from meta `dev`. Tasks cite FR/SC and include their own tests. Runtime evidence comes only from the build; planning reads source. |
| Slice-scoped delivery | One implementation PR based on `DEV` from isolated checkout, with reviewable commits. No local full-suite shortcuts or unrelated scope. |
| Security and data | Preserve the existing authorization, path and ledger-fencing policies, including on the pilot path. Owner merge and deployment gates remain. No new UI route or strings. |

## Structure and delivery

1. Check the exact packed pin and Node support first. No implementation beyond the probe until it passes. If it fails, stop this build and report the spec's three options.
2. Implement the process-owned adapter plus pure root/config handling. Boot pins stable handlers behind existing RPC authorization. The process owner retains generation, receipts and SQLite handle ownership across module copies. Old and new do not overlap.
3. Reconcile supported config changes in watcher and inline paths. Make cache misses idempotent for the pilot and keep the core-owned hook entries when the global runner is rebuilt. These are separate tasks and tests.
4. Run [qualification](quickstart.md) with the switch off and on. Attach focused results, the two full Linux Node CI shards and exact head to the draft implementation PR. Do not merge; obtain owner review.

Implementation lives in `src/plugins/lifecycle/`, `extensions/flows/src/`, `src/gateway/`, and the existing core hook seam in `src/infra/message-ledger-hooks.ts`. Tests sit beside those paths, plus one focused gateway acceptance file. This meta PR contains only the plan, tasks and their supporting documents.
