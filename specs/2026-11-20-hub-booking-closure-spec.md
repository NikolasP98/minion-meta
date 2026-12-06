---
id: 2026-11-20-hub-booking-closure-spec
title: Appointment lifecycle — two-layer statuses, hardened state machine, payment track, Por cerrar, Desagendar, Archivar, board view
stage: spec
status: draft
pass: 1
created: 2026-11-20
updated: 2026-11-20
repos: [minion_hub]
verdict: pending
type: feature
tags: [ui, data]
---

# Closing appointments

## 0. Product

An appointment whose day has ended and that is still open shows as "Por cerrar" and is listed in
one "Pendientes" tray, where the receptionist completes it, unschedules it ("Desagendar", also used
for "No vino") or archives it. Unscheduled appointments keep the client, the payment, the package
session and the reserved supplies, and wait to be re-booked. "Archivar" is the main close;
"Anular cita" (today's cancel, which refunds the session) moves to a "Más…" submenu. The word
"Cancelar" (in Peru: "to pay") leaves appointment actions and statuses.

The canonical [Spec Kit specification](134-booking-closure/spec.md) contains the AS-IS evidence
(FACES: 101 open past appointments, 56 of 107 cancelled/no-show appointments followed by nothing),
TO-BE invariants, DELTA and acceptance scenarios.

## Verification

- The [Slice 1 delivery boundary](134-booking-closure/spec.md#slice-1-delivery-boundary-2026-12-06)
  defines the mapping-only, disabled release. The tray, daily inbox count and
  completion shortcut follow the payment gate and 135-S1 (stock checkpoints).

## Out of scope

Money refunds (existing paid-cancel flow), auto-archiving, renaming generic dialog buttons, closing the
57 stale FACES appointments by hand (the tray replaces that list once live).

## Human gates

Tagged `data`: the owner approves this spec before code and merges each PR.
