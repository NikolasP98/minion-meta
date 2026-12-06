---
id: 2026-11-20-hub-reminder-negation-followup-spec
title: Reminder negation follow-up — agent confirms, asks how to proceed, reports to staff
stage: deploy
status: merged
pass: 1
created: 2026-11-20
updated: 2026-12-05
repos: [minion_hub]
verdict: approved
type: feature
tags: [data, ui]
---

# Reminder negation follow-up — agent confirms, asks how to proceed, reports to staff

## 0. Product

When a client answers a reminder with a negation, the appointment moves to Por reconfirmar (spec 134) instead of being cancelled; the agent confirms what it understood, offers another date or not continuing, books a new slot only when the client accepts one, and reports every case to staff. Money and sessions move only by staff action.

The canonical [Spec Kit specification](139-reminder-negation-followup/spec.md) contains AS-IS evidence, TO-BE invariants, DELTA and acceptance scenarios.

## Verification

- Slices 1–4 merged and deployed 2026-11-25 (hub #724, #728, #729, #730). §6 (skip late reminders, failure alert) merged 2026-12-04 in hub #773.
- Not sending yet: the go-live steps are listed at the top of the [Spec Kit specification](139-reminder-negation-followup/spec.md).

## Out of scope

Enabling reminders and reconnecting FACES WhatsApp (owner configuration), automatic cancellations or refunds, reminders for staff.

## Human gates

Tagged `data`: the owner approves this spec before code and merges each PR.
