---
id: 148-caja-automatica
title: Automatic cash register — the day opens with the first sale and closes itself at midnight
stage: live
status: approved
verdict: approved
pass: 1
created: 2026-11-24
updated: 2026-11-24
repos: [minion_hub]
tags: [pos, money]
related: [147-agenda-closures]
---

# Feature Specification: Automatic cash register ("Caja automática")

**Feature Branch**: `feat/148-caja-automatica` (hub, base `master`), one slice

**Created**: 2026-11-24

**Status**: Approved by the owner on 2026-11-24 (chose "Automatic daily (Recommended)": org setting; first sale opens; midnight job closes with counted = expected and sends the day's tickets; Abrir/Cerrar hidden; manual close still possible. "Spec Kit + audit, then live").

**Input**: FACES front desk, WhatsApp voice note, 2026-11-24 (transcribed):

> "¿te acuerdas de lo de cierre de caja y abrir caja? … anula esa vaina, por las puras, ni lo uso. ¿Me lo puedes hacer como el SUSII? … el SUSII es automático, no tengo que abrir la caja, sino desde hoy medianoche ya comienza a correr y solito se abre el día, y solito se cierra aunque yo no haga nada … me olvidé de cerrar hace cinco días."

## AS-IS (hub `origin/master`, FACES prod read-only, 2026-11-24)

- **A sale needs a shift the cashier opened.**
  - `createTicket` locks the actor's open shift and refuses without one (`pos.service.ts:2285-2291`, `no_open_shift`).
  - Refunds (`:2612`) and corrections (`:2992`) need it too.
  - Shifts are per user: there is one open shift per user (`pos_shifts_one_open_per_user`).
- **Closing a shift is the SUNAT commit point.**
  - `closeShift` (`pos.service.ts:385-466`) computes the expected amount per payment method.
  - For methods that don't take tendered cash, the counted amount is set to the expected amount.
  - The close then calls `emitShiftTickets`, which sends the tickets to SUNAT, because FACES runs in `emission.mode = 'shadow'`.
- **FACES shifts stay open for days.** In prod: 20/11 → 24/11, 17/11 → 18/11, 6/11 → 7/11. The owner's own shift was open from 9/11 with 0 sales until it was closed by hand on 24/11. Tickets reach SUNAT only when somebody remembers to close.
- **Cash is rarely counted.** Almost every close has `counted == expected`. Cash is 0 on most days. On 16/11 the expected cash was 1900 but 0 was counted.
- **Infra exists.**
  - Scheduled jobs: `vercel.json` `crons` (e.g. `/api/finances/sync/daily`), with `CRON_SECRET` bearer auth through the `isCronAuthPath` allowlist (`src/lib/server/cron-auth-path.ts`).
  - Settings: `pos_settings` row, read through `getPosSettings` (`pos/settings.ts:69,210`).

## TO-BE

1. **Setting (P1).** POS settings get **Caja automática** (on/off; default off, so every other org keeps today's behaviour). FACES is switched on after deploy (owner-approved).
2. **Opens itself (P1).** With the setting on, a sale, refund or correction with no open shift for the actor opens one in the same transaction, with a zero float. No dialog, and no `no_open_shift`. *Acceptance*: a first sale of the day with no shift succeeds and the ticket carries a new shift.
3. **Closes itself (P1).** An hourly job (`0 * * * *`) closes, within the hour after each org's local midnight, every open shift of every automatic org that opened before that local midnight. It uses the normal close path, with `counted = expected` for every method and the note "Cierre automático". This sends the shift's tickets to SUNAT exactly as a manual close does. *Acceptance*: the job closes yesterday's shift; a second run is a no-op; a shift opened after midnight is untouched.
4. **Nothing to do (P1).** In automatic mode the POS banner reads "Caja automática · hoy" with the day's income, and does not ask to open. "Cerrar caja" stays available as a secondary action for a manual cash count. The open-shift-after-hours inbox rule is silent for automatic orgs.

### Invariants

- Manual mode (default) is byte-for-byte today's behaviour.
- Auto-open happens inside the same transaction and lock (`FOR SHARE`) as the sale. Concurrent first sales by the same user create at most one shift (the existing unique index); a losing insert re-reads the winner.
- The auto-close reuses `closeShift` (no second close implementation). Emission stays post-commit and error-tolerant.
- The job route accepts only the `CRON_SECRET` bearer. It processes orgs with the setting on, and each org independently, so one failure never stops the others.
- Toggling the setting needs the same right as editing other POS settings.

### Out of scope

- Removing shifts or the per-user model.
- Per-org close times (FACES = Lima midnight; the job uses each org's POS timezone if one exists, otherwise America/Lima).
- Retro-closing past shifts (none are open after the owner's 9/11 shift was closed by hand).
- FigCraft proposal: bypassed for speed at the owner's "then live"; the banner change is copy-level.

## DELTA

| # | Transition | Proof |
|---|---|---|
| D1 | `pos_settings.shift_mode text not null default 'manual' check in ('manual','auto')` migration + Drizzle + `PosSettings.shiftMode` + update validation | settings unit test; migration-seed pairing check |
| D2 | `openShiftOf` callers in sale/refund/correction: in auto mode, insert a shift when none (in-tx, conflict-safe) | unit test: auto org first sale opens a shift; manual org still `no_open_shift`; race → one shift |
| D3 | `GET /api/pos/shifts/auto-close` (cron, `isCronAuthPath`) + `vercel.json` cron `0 5 * * *`; closes via `closeShift({counted: expected, note: 'Cierre automático', shiftId})` | route test: 401 without secret; closes only pre-midnight shifts of auto orgs; idempotent |
| D4 | Settings UI toggle; ShiftBanner auto copy (no open prompt, secondary close); `shift-open-after-hours` rule skips auto orgs; i18n es/en | mounted test for banner in auto mode |
| D5 | After deploy: set FACES `shift_mode = 'auto'` | read-back |

## Definition of done

Hub PR green, independent code audit (money/SUNAT-tagged) fixed, merged, deployed, cron visible in Vercel, FACES switched on, and a first automatic open verified on prod.

---

# Slice 2 — shift integrity, SUNAT consistency, cash count (2026-11-29)

**Status**: Approved by the owner 2026-11-29: "proceed" (after-midnight sales); "find a cheap way to keep this data consistent with SUNAT, and a way to actually verify that the processing was successful"; "Cash count only if a cash transaction was completed during the shift."

## AS-IS (FACES prod, read-only, 2026-11-29)

- **Auto mode works for opening.** Since 25/11 every FACES shift was opened by a sale (empty `opening_float`), one per day with sales. No shift exists on 28/11, a day with no sales. Staff still closed 25–27/11 by hand, so the hourly close has not had to run yet.
- **SUNAT, environment `beta` only.** `emission.mode='shadow'` sends to SUNAT's test environment; nothing is declared to production SUNAT yet.
- **38% of emissions are rejected, and it is deterministic.**
  - All 53 error rows (all-time; 7 since 24/11) carry the same SUNAT fault: `soap-env:Client.3105` "El XML debe contener al menos un tributo por línea de afectación".
  - Every rejected ticket (53/53) has a line with `total = 0`: a price-0 control, or a 100% discount. No accepted ticket (0/86) has one.
  - `ubl.ts` `lineXml` writes every line as IGV 1000 with `TaxExemptionReasonCode 10`. A 0-value line therefore has no valid tributo.
  - No errored ticket was ever accepted later. A retry of these would fail again.
- **Tickets that are never sent, by design.** Tickets paid only with methods marked `sunat: false` (FACES: cash, PLIN-SEBAS, transferencia-sebas) are skipped (`emissionAllowedByMethods`). Five such tickets since 24/11. This is a business setting, not a bug.
- **Verification exists per ticket but nobody sees it.** `pos_emissions` stores SUNAT's CDR answer (`response_code 0` + "ha sido aceptada"). There is no rollup and no alert, and errors wait for a manual "Reintentar".

## TO-BE

5. **Zero-value lines are not declared.**
   - A line whose total is 0 is left out of the XML.
   - A ticket whose lines are all 0 has nothing to declare, so it gets no emission row; it is counted as skipped, with the reason "sin monto".
   - Totals are unchanged, because those lines added nothing.
   - *Open for the accountant (not blocking, beta only):* whether a 100%-discounted product must instead be declared as a free transfer (tributo 9996 at its list price).
6. **The hourly job keeps SUNAT consistent.** On each run, the job also re-sends unemitted live tickets of shifts closed in the last 7 days, through the existing `emitShiftTickets`. A ticket whose last error is a SUNAT validation fault (`soap-env:Client…`) is not re-sent automatically, because it would fail the same way. Only transient faults (server, network, timeout) are retried.
7. **Verification you can see.** "Pendiente SUNAT" is a daily inbox item for POS managers, built on the existing inbox rules. It counts live, SUNAT-eligible tickets older than 1 h that have no accepted emission, split into "rechazados" (with SUNAT's message) and "por enviar". Zero means every declarable sale has SUNAT's acceptance on file.
8. **After-midnight sales land in today's shift.** In auto mode, when a sale, refund or correction finds the actor's open shift opened before local midnight:
   - It closes that shift in the same transaction, using the same math as `closeShift` with counted = expected.
   - It then opens today's shift.
   - Yesterday's tickets are sent by the next hourly run (TO-BE 6), so the sale never waits on SUNAT.
9. **Cash count only when there was cash.**
   - A close asks for a cash count only if the shift had at least one payment in a method that takes tendered cash (`takesTendered`).
   - Manual close without cash: a plain confirmation, with no count fields.
   - Auto close with cash: closes with counted = expected and marks the shift "conteo pendiente". The next person with POS rights who opens the POS is asked "¿Cuánto efectivo había al cierre del {fecha}?". The answer replaces `counted.cash` and is audited (who, when, difference). It can be dismissed for the session but stays pending.

### Invariants (slice 2)

- Manual mode is unchanged, except that the count fields are hidden when there was no cash (TO-BE 9).
- Each emission still happens once per ticket. A retry goes through the same admission as "Reintentar" (I5).
- No new SUNAT calls for validation faults.
- The in-transaction close of a stale shift and the hourly close cannot both close the same shift: both take `FOR UPDATE`, and a close of an already-closed shift is a no-op.

## DELTA (slice 2)

| # | Transition | Proof |
|---|---|---|
| D6 | `ubl.ts`: zero-total lines omitted; all-zero ticket skipped with reason | golden-XML test: mixed ticket omits the 0 line; all-zero ticket → skipped |
| D7 | auto-close job re-emits unemitted live tickets of shifts closed ≤7 d; skips `Client.` faults | service test: transient error retried, `Client.3105` not |
| D8 | inbox rule "Pendiente SUNAT" (rejected / por enviar) | rule unit test |
| D9 | `lockedOpenShiftInTx` auto: stale (pre-local-midnight) shift closed in-tx, new one opened | unit test: sale after midnight lands in a new shift; old shift closed with expected |
| D10 | `pos_shifts.cash_count_due boolean default false` + close dialog hides count without cash + "conteo pendiente" prompt + count endpoint (audited) | mounted + route tests |
| D11 | After deploy: re-send the 53 rejected FACES beta tickets once (they will pass after D6) | read-back: accepted count |
