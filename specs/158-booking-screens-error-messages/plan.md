# Implementation Plan: Booking screens say why a change failed

**Spec**: [spec.md](./spec.md)
**Hub repo and base**: `NikolasP98/minion_hub`. Branch `fix/booking-screens-error-messages`.
- If Slice A's PR is open, branch from Slice A's branch and open this PR as a draft that names Slice A as the base to land first.
- Once Slice A merges, rebase onto `master` and re-run the proof.
- Never edit Slice A's or Slice A2's branch or workspace.

**Scope**: client only.
- No load function, API route or reply shape changes.
- No layout change, so there is no FigCraft step. The PR body says so.
- If the fix turns out to need a server change, stop and ask the coordinator.

In this plan, `src/...` and `messages/...` are hub paths. Line numbers are at hub `master` `d5616b95`.

## 1. Helper (Create)

`src/lib/components/scheduling/kit/write-refusal.ts`. It is pure and has no Svelte state. It sits
next to `voidRefusalKey` in the scheduling area, which reads the same two reply shapes.

```ts
import * as m from '$lib/paraglide/messages';

/** Refusal codes the booking write routes send in `code` (POS) or `error` (scheduling). */
const CODES: Record<string, () => string> = {
  conflict: m.sched_detail_conflict,
  referenced: m.sched_detail_service_remove_blocked,
  last_service: m.sched_visit_last_service,
};

/** Rule 7, client half: a refused write becomes one localised sentence, never a status number. */
export function refusalMessage(
  status: number,
  body: unknown,
  fallback: () => string = m.sched_write_failed,
): string {
  if (status === 403) return m.no_permission();
  if (status === 404) return m.sched_write_not_found();
  const b = body && typeof body === 'object' ? (body as { code?: unknown; error?: unknown }) : {};
  const code = typeof b.code === 'string' ? b.code : typeof b.error === 'string' ? b.error : '';
  return (CODES[code] ?? fallback)();
}

/** Reads a refused reply's JSON body; a non-JSON or empty body becomes `null`. */
export const refusalBody = (res: Response): Promise<unknown> => res.json().catch(() => null);
```

The server's own `message` text is never shown, because it is English developer text.

## 2. Messages (Modify)

`messages/en.json` and `messages/es.json` get three keys, kept in alphabetical position:

| Key | en | es |
|---|---|---|
| `sched_visit_last_service` | An appointment must keep at least one service. | Una cita debe conservar al menos un servicio. |
| `sched_write_failed` | The change could not be saved. Please try again. | No se pudo guardar el cambio. Inténtalo de nuevo. |
| `sched_write_not_found` | This appointment no longer exists. | Esta cita ya no existe. |

Reused keys, unchanged: `no_permission`, `sched_detail_conflict`, `sched_detail_service_remove_blocked`.

## 3. Sites (Modify)

**`src/lib/components/scheduling/BookingDetailDrawer.svelte`**
- Sites 1–7 (`:597`, `:671`, `:690`, `:784`, `:874`, `:892`, `:910`). Replace
  `if (!res.ok) throw new Error(String(res.status));` with:
  ```ts
  if (!res.ok) {
    err = refusalMessage(res.status, await refusalBody(res));
    return;
  }
  ```
  The `finally` blocks still clear the busy flags. Leave the existing 409 branches at `:592-596`
  and `:776-782` as they are.
- Site 8 (remove service, `:715-723`).
  - Add `let removeFailure = $state<string | null>(null);` and reset it in `openRemove`.
  - In `confirmRemoveService`, read the body once on any non-OK reply. Keep `track(...)` for the
    409. Set `removeFailure = refusalMessage(res.status, body)`, then throw as today.
  - The dialog at `:1847` becomes
    `failureMessage={removeFailure ?? m.sched_detail_service_remove_blocked()}`.
- Site 9 (add over a conflict, `:795-802`). Same pattern, with `overrideFailure`, reset when
  `conflictOpen` is set to true. The dialog at `:1859` becomes
  `failureMessage={overrideFailure ?? m.sched_book_unavailable()}`.
- Do not touch: status change `:505-531` (spec 134), the load `:300-366` (Slice A).

**`src/routes/(app)/pos/appointments/PageBody.svelte`**
- Site 10, `:607-609`: `toastError(m.sched_move_failed(), refusalMessage(res.status, await refusalBody(res)))`.
- Site 11, `:920-923`: `toastError(m.pos_appt_ctx_split_failed(), refusalMessage(res.status, await refusalBody(res)))`.
  This replaces the `j.message ?? HTTP` detail.

**`src/lib/components/scheduling/kit/booking-mover.ts`**
- Site 12, `:105-116`: keep the 409-with-conflicts return and the `property` branch. The other
  branch becomes `refusalMessage(res.status, j)`.
- Site 13, `:170-177`: `config.onError(refusalMessage(res.status, await refusalBody(res)))`.

## 4. Tests

| Action | File | What it proves |
|---|---|---|
| Create | `src/lib/components/scheduling/kit/write-refusal.test.ts` | The 403 and 404 replies in both the scheduling shape `{error}` and the POS shape `{code, error: <English>}`. 409 `conflict`, `referenced`, `last_service` in both shapes. 400 `{message: 'booking is not part of a merged visit'}` gives the generic sentence. `null` body. A custom fallback. No result matches `/\b\d{3}\b/` or contains English server text. |
| Modify | `src/lib/components/scheduling/booking-detail-drawer.mounted.test.ts` | Its stubbed `fetch` answers 403 to reorder, 403 and 409 `referenced` to remove service, and 500 to add product. Each case asserts the visible sentence and that no 3-digit status is visible. |
| Modify | `src/lib/components/scheduling/kit/booking-mover.test.ts` | A 403 move calls `onError(m.no_permission())`. A `property` refusal still calls `cal_move_property_refused`. A 409 with conflicts still returns them. |
| Keep green | `consumption-confirm-dialog.mounted.test.ts`, `calendar-*.mounted.test.ts`, `booking-*.mounted.test.ts` | TO-BE invariants |

## 5. Proof

1. Run `bun run test -- src/lib/components/scheduling` (focused tests), then `bun run check`,
   `bun run lint:design` and `bun run lint:tokens`. Run each as its own command and read its exit
   code; do not pipe it.
2. Click-through on a local hub (127.0.0.1 only, never production):
   - as a role without `scheduling:edit`, remove a service and check the dialog text;
   - drag an appointment to a taken or forbidden slot and check the toast detail.

   If no signed-in local stack can start (earlier workers found the QA database does not decrypt),
   record the blocker under Not covered in the PR body.
3. CI on the PR is green.

## 6. Rollback

One PR, reverted as one commit. No data or schema is involved.

## 7. Coordination

- **Slice A:** same two files, different lines. Land Slice A first.
- **Spec 134:** owns status-change text.
- **Hub #693:** recapture its `String(res.status)` baseline if it lands after this PR.
