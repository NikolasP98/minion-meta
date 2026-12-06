---
id: 2026-12-06-hub-booking-closure-activation
title: Activate Por cerrar only after the appointment closure guards and workflow
stage: proposal
status: draft
created: 2026-12-06
updated: 2026-12-06
repos: [minion_hub]
tags: [data, ui]
---

# Activate Por cerrar after the closing workflow is ready

## AS-IS

[Spec 134 slice 1](../specs/134-booking-closure/spec.md#slice-1-delivery-boundary-2026-12-06)
 ships the midnight status mapping with an empty organization allow-list. The
existing move path changes time without writing appointment status. If an
organization turns on the mapping early, dragging a stored `to_close` visit
to a new date leaves it in `to_close`. The existing no-show action still
writes a history row using the old workflow. The old inbox rules remain.

## TO-BE

Staff move a past visit through Desagendar and reassignment. A newly assigned
future visit is not shown as Por cerrar. Keep payment, any package session,
and stock reservations intact during the move. Make `no_show` historical
only when Desagendar replaces the old no-show action.

## DELTA

- Implement and test Desagendar and reassignment, including a visit with
  several services and a previously stored `to_close` row.
- Add the Pendientes tray, daily inbox count and completion action after the
  payment gate and spec 135 slice 1. Prove that a priced unpaid appointment
  cannot complete through any existing or new path, and that a stock
  checkpoint prevents double issue when completing an old visit.
- The release owner re-runs the production mapping on release day and sets
  `HUB_BOOKING_LIFECYCLE_134_ORG_IDS` for the approved organizations on both
  the Hub and jobs worker only after those checks. Clearing the list stops
  new transitions but does not reverse existing ones.

## Human gates

The owner decides whether and when to activate the mapping. This proposal
authorizes no production reads, writes, deployment, or plan enforcement.
