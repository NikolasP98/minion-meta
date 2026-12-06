# EGM round 1: implementation readiness of spec 158 (r1, commit 691dc72d)

**Reviewers.** Two fresh-context reviewers, run in parallel, read-only, checked against hub `master` `d5616b95`:
- `egm:egm-implementation-readiness`, with the implementation-readiness standard;
- `egm:egm-codebase-details`, with the same standard.

**Gate: NOT PASSED.**

| Reviewer | Blocker | Major | Nit |
|---|---|---|---|
| Readiness | 0 | 10 | 7 |
| Codebase | 1 | 11 | 8 |

The reports are condensed below. Each finding was resolved in r2.

| Finding | Source | Resolution in r2 |
|---|---|---|
| Site 13 (`reorderVisit`) has no UI caller (`booking-mover.ts:74-77`) | CD-B1, IR-12 | Dropped from the site list; 12 sites. Listed under "checked and dropped". |
| FR-001 conflicts with keeping the English `j.message` in the 409 branches at `:592-596` and `:776-782` | IR-3, CD-M1 | Both branches localised. Site 1 uses `refusalMessage(409, …)`; site 4's dialog uses `m.sched_detail_service_overlap_message()`. Recorded under TO-BE and Not covered. |
| The 404 sentence names the wrong cause at site 10; group routes give 400, not 404 | IR-4, CD-M2 | No 404 key. 404 falls to the generic sentence. |
| "Already paid" still shows on a network error or retry (FR-004) | IR-2, CD-M3 | Reset at the top of the confirm handler. The fallback is `m.sched_write_failed()`. |
| `ConsumptionConfirmDialog.svelte:202` ("Mark completed") is not listed | IR-5, CD-M4 | Dropped explicitly: it is a status write owned by spec 134. |
| Helper name differs between spec and plan | IR-10, CD-M5 | Both say `refusalMessage(status, body)` and `refusalBody(res)`. |
| The mover test mock lacks keys, so the file would fail to import; old English assertions | IR-1, CD-M6 | Five keys listed. Exact assertions `:126` and `:136` updated; `:278` (`reorderVisit`) kept. |
| The drawer test stub cannot express refusals | IR-9, CD-M7 | `writeReply` hook, a `throws` flag, a two-member visit fixture, remove product instead of add product, and assertions scoped to `.bad` and `role="alert"`. |
| `bun run test -- path` does not focus | IR-6, CD-M8 | `bunx vitest run src/lib/components/scheduling`. |
| No paraglide compile step | IR-7, CD-M9 | Step 0: `bun run i18n:compile`. |
| Reply inventory incomplete (PATCH, POS schedule route, `requireOrgCapability`, module off, property) | CD-M10 | Inventory table added. Module-off 403 recorded under Not covered. |
| Possible mis-read of `code ?? error` | CD-M11 | `code` and `error` are checked separately, and a test case covers it. #700 does not touch the hand-built 409s (diff read). |
| Click-through role cannot reach the controls | IR-8 | Role with `pos:create` but not `pos:edit`, on `/pos/appointments`. |
| Network errors show "Failed to fetch" | IR-15 | The drawer `catch` blocks use `m.sched_write_failed()`. |
| Nits: alphabetical order, `voidRefusalKey` location, Spanish quote, unused `fallback` parameter, scoped digit check, 401, third mover caller, `:968` line, POS-shape test | IR-11/13/14/16/17, CD nits | All applied. |
