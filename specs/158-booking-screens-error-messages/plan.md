# Implementation Plan: Booking screens say why a change failed

**Spec**: [spec.md](./spec.md)
**Hub repo and base**: `NikolasP98/minion_hub`, branch `fix/booking-screens-error-messages`.
- If Slice A's PR is open, branch from Slice A's branch and open this PR as a draft that names Slice A as the base to land first.
- Once Slice A merges, rebase onto `master` and re-run the proof.
- Never edit Slice A's or Slice A2's branch or workspace.

**Scope**: client only.
- No load function, API route or reply shape changes.
- No layout change, so there is no FigCraft step; the PR body says so.
- If the fix turns out to need a server change, stop and ask the coordinator.

In this plan, `src/...` and `messages/...` are hub paths. Line numbers are at hub `master` `d5616b95`. After the rebase onto Slice A they move; the quoted code, not the line number, identifies each site.

## 1. Helper (Create)

Create `src/lib/components/scheduling/kit/write-refusal.ts`. It is pure, with no Svelte state. It follows the shape of `voidRefusalKey` (`src/lib/components/scheduling/calendar-context-menu.ts:158-165`), which also maps `(status, body)`.

```ts
import * as m from '$lib/paraglide/messages';

/** Refusal codes the booking write routes send in `code` or `error`. */
const CODES: Record<string, () => string> = {
  conflict: m.sched_detail_conflict,
  referenced: m.sched_detail_service_remove_blocked,
  last_service: m.sched_visit_last_service,
};

/** Rule 7, client half: a refused write becomes one localised sentence, never a status number. */
export function refusalMessage(status: number, body: unknown): string {
  if (status === 403) return m.no_permission();
  const b = body && typeof body === 'object' ? (body as { code?: unknown; error?: unknown }) : {};
  const fromCode = typeof b.code === 'string' ? CODES[b.code] : undefined;
  const fromError = typeof b.error === 'string' ? CODES[b.error] : undefined;
  return (fromCode ?? fromError ?? m.sched_write_failed)();
}

/** A refused reply's JSON body; a non-JSON or empty body becomes `null`. */
export const refusalBody = (res: Response): Promise<unknown> => res.json().catch(() => null);
```

The helper checks `code` and `error` separately. A body whose `code` is unknown but whose `error` holds a known code still maps; SC-001 covers this. The helper never shows the server's own text.

## 2. Messages (Modify)

Add two keys to `messages/en.json` and `messages/es.json`. Append them right after `sched_detail_service_remove_blocked` (`:6968` in both files):

| Key | en | es |
|---|---|---|
| `sched_visit_last_service` | An appointment must keep at least one service. | Una cita debe conservar al menos un servicio. |
| `sched_write_failed` | The change could not be saved. Please try again. | No se pudo guardar el cambio. Inténtalo de nuevo. |

These existing keys are reused unchanged: `no_permission`, `sched_detail_conflict`, `sched_detail_service_remove_blocked` and `sched_detail_service_overlap_message`.

## 3. Sites (Modify)

Add `import { refusalMessage, refusalBody } from './kit/write-refusal';` to the drawer. Add the matching `$lib/components/scheduling/kit/write-refusal` import to the POS page. Add `./write-refusal` to the mover.

**`src/lib/components/scheduling/BookingDetailDrawer.svelte`**

- **Site 1 (`:592-597`).**
  - The 409 branch becomes `err = refusalMessage(409, await refusalBody(res)); return;`. A `conflict` code still reads `m.sched_detail_conflict()`, which is today's fallback text.
  - The `!res.ok` line becomes `{ err = refusalMessage(res.status, await refusalBody(res)); return; }`.
- **Sites 2, 3, 5, 6, 7 (`:671`, `:690`, `:874`, `:892`, `:910`).** Each `if (!res.ok) throw new Error(String(res.status));` becomes:
  ```ts
  if (!res.ok) {
    err = refusalMessage(res.status, await refusalBody(res));
    return;
  }
  ```
- **Site 4 (`:776-784`).**
  - In the 409 branch, `conflictMessage = m.sched_detail_service_overlap_message();` replaces the `j.message ?? …` expression. The dialog still opens.
  - The `!res.ok` line becomes the same block as above.
  - Delete the now-unused `const j = await res.json()…` read at `:777`.
- **Sites 1–7, `catch` blocks.** `err = e instanceof Error ? e.message : 'error'` becomes `err = m.sched_write_failed();`. This applies at `:601`, `:674`, `:694`, `:787`, `:877`, `:895` and `:913`. The `finally` blocks stay as they are.
- **Site 8 (`:715-723`, dialog `:1843`).**
  - Add `let removeFailure = $state<string | null>(null);`.
  - The first line of `confirmRemoveService` becomes `removeFailure = null;`.
  - On any non-OK reply, read the body once: `const j = await refusalBody(res);`.
  - Keep `track('visit_service_remove_blocked', …)` for the 409. Read `references` from `j`, cast as today.
  - Set `removeFailure = refusalMessage(res.status, j)`, then `throw new Error('refused')`. The throw is what keeps `ConfirmDialog` open and makes it show `failureMessage` (`ConfirmDialog.svelte:62-67`); the error's own text is never shown.
  - The dialog prop becomes `failureMessage={removeFailure ?? m.sched_write_failed()}`. A thrown network error therefore reads the generic sentence, not "already paid".
- **Site 9 (`:795-802`, dialog `:1854`).**
  - Use the same pattern, with `overrideFailure`. Reset it at the top of `confirmAddOverride`.
  - The dialog prop becomes `failureMessage={overrideFailure ?? m.sched_write_failed()}`.
- **Do not touch:**
  - status change, `:505-531` (spec 134);
  - load, `:300-366` (Slice A);
  - `ConsumptionConfirmDialog` (spec 134).

**`src/routes/(app)/pos/appointments/PageBody.svelte`**

- **Site 10 (`:607-609`).** The detail becomes `refusalMessage(res.status, await refusalBody(res))`. The 409 branch above it (`m.pos_appt_drop_conflict()`) stays.
- **Site 11 (`:920-923`).** Replace the `j.message ?? HTTP` detail with `refusalMessage(res.status, await refusalBody(res))`, and remove the local `j` read.

**`src/lib/components/scheduling/kit/booking-mover.ts`**

- **Site 12 (`:105-116`).** Keep the 409-with-`conflicts` return and the `j.error === 'property'` branch, in that order. The property body carries `code`, which is not in `CODES`. Only the else-branch becomes `refusalMessage(res.status, j)`.
- **Leave `reorderVisit` (`:170-177`) unchanged.** It has no UI caller.

## 4. Tests

| Action | File | Cases |
|---|---|---|
| Create | `src/lib/components/scheduling/kit/write-refusal.test.ts` | Mocks `$lib/paraglide/messages` with these keys: `no_permission`, `sched_detail_conflict`, `sched_detail_service_remove_blocked`, `sched_visit_last_service`, `sched_write_failed`. It covers every SC-001 case and asserts that no result matches `/\b\d{3}\b/` or contains the English input text. |
| Modify | `src/lib/components/scheduling/kit/booking-mover.test.ts` | Add the same five keys to the existing message mock (`:8-12`); each returns `'<key>'`, so `:126` and `:136` expect `'<sched_write_failed>'`. Update two `moveBooking` assertions to the generic sentence: `:126` (`'boom'`) and `:136` (`'HTTP 500'`). Leave `:278` (`'nope'`) as it is, because it covers the unchanged `reorderVisit`. Add a 403 move case that expects `onError('<no_permission>')`. The existing property case and conflicts case must still pass. |
| Modify | `src/lib/components/scheduling/booking-detail-drawer.mounted.test.ts` | See the harness steps below. |
| Keep green | `consumption-confirm-dialog.mounted.test.ts`, `calendar-*.mounted.test.ts`, `booking-*.mounted.test.ts` | The TO-BE invariants. |

**Drawer test harness changes.**
- Add `writeReply?: (method: string, url: string, body: unknown) => Response | undefined` to `Net`. The `fetch` stub at `:79-82` calls it for non-GET requests before answering `{ ok: true }`. Add a `throws` flag that makes only non-GET requests reject, for the network-error case; detail reads keep working.
- Add a detail fixture with `visit.members` of length 2 and `referenced: []` on each row, so the reorder, separate and remove controls render (`BookingDetailDrawer.svelte:1203-1243`). Give it one `products` row, so remove product and quantity render.
- Mount with `canEdit: true`.
- Cases:
  - reorder → 403. The `.bad` line reads `<no_permission>`.
  - remove service → 409 `{ error: 'referenced', references: ['ticket'] }`. The dialog's `role="alert"` reads the "already paid" text.
  - remove service → 409 `last_service`. The alert reads the last-service text.
  - remove service → 403. The alert reads `<no_permission>`.
  - remove product → 500. The `.bad` line reads the generic sentence.
  - separate → a rejected `fetch`. The `.bad` line reads the generic sentence.
- This test does not mock messages; it sees the real English strings (`messages/en.json`): "You don't have permission for this.", "Already paid, invoiced or consumed — cancel it or separate it instead", "An appointment must keep at least one service.", "The change could not be saved. Please try again."
- "Remove" names several buttons; scope queries to the services list or the dialog.
- Assert only on the `.bad` line or the dialog alert.

## 5. Proof

Run each command as its own step, never piped, and read its exit code.
0. `bun run i18n:compile`. It generates `src/lib/paraglide` with the new keys. CI runs it before tests (`.github/workflows/ci.yml:67`).
1. `bunx vitest run src/lib/components/scheduling`.
2. `bun run check`, `bun run lint:design`, `bun run lint:tokens`.
3. Click-through on a local hub bound to 127.0.0.1, never production.
   - Use a role whose capabilities include `pos:create` but not `pos:edit`. The POS calendar shows it the service controls and drag (`pos/appointments/PageBody.svelte:274`); the central write gate refuses its writes with 403 (`rbac.service.ts:1080-1095`).
   - Run the four actions in the spec's SC-005 table on `/pos/appointments` and compare each with its expected text. (a) remove a service (site 8) and (b) drag (site 12) are required; (c) drop an unscheduled service (site 10) and (d) split (site 11) run if the seed data allows.
   - If no signed-in local stack can run (earlier workers found that the QA database does not decrypt), record the concrete blocker under Not covered in the PR body.
4. CI on the PR is green.

## 6. Rollback

This is one PR, which can be reverted as one commit. No data or schema is involved.

## 7. Coordination

- **Slice A:** same two files, different lines. Land Slice A first.
- **Spec 134:** owns status-write text.
- **Hub #693:** re-capture its `String(res.status)` baseline if it lands after this PR.
