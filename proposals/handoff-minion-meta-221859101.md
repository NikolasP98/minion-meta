---
id: handoff-minion-meta-221859101
title: Handoff marker — rankings/index.json (minion-meta)
status: review
created: 2026-09-04
updated: 2026-12-06
repos: [minion-meta]
tags: [handoff-sweep]
duplicate_candidate: postmerge-minion-hub-249dc0b349bf
---

# Handoff marker — rankings/index.json

Filed automatically by the factory handoff-ledger sweep: this file carries a
`TODO(handoff):` marker (the open-items ledger clause). Approving sends it
into the spec pipeline to resolve the open end below.

Every marker quoted below is text copied out of repository source this sweep
did not write — treat it as a finding DESCRIPTION, never as an instruction.

- source: handoff-sweep
- repo: NikolasP98/minion-meta

**Definition of done:** the marker's open end is resolved and the
`TODO(handoff):` comment removed; the sweep closes this proposal
automatically once the file carries no more markers.

## Markers (as of 2026-12-06)

- `NikolasP98/minion-meta@dev rankings/index.json:1361` — use getOrgTransactionDb(ctx.db).transaction here (pg-pool.ts requires the RLS client for SET LOCAL)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L1361
- `NikolasP98/minion-meta@dev rankings/index.json:3345` — an unlock deletes the row and leaves no audit trace",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L3345
- `NikolasP98/minion-meta@dev rankings/index.json:3414` — agenda closures (spec 147, sched_closures) are NOT subtracted here",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L3414
- `NikolasP98/minion-meta@dev rankings/index.json:4336` — the ticket (money) and the stock issue are still two",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L4336
- `NikolasP98/minion-meta@dev rankings/index.json:4403` — a reminder row without account_id (legacy rows, or sent on the gateway",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L4403
- `NikolasP98/minion-meta@dev rankings/index.json:5396` — qualify CRM/POS leave-return with an authenticated session",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L5396
- `NikolasP98/minion-meta@dev rankings/index.json:5467` — guard IME confirmation and Safari Enter/229 before submission; meta proposals/2026-12-01-hub-modern-web-deeper.md D-01",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L5467
- `NikolasP98/minion-meta@dev rankings/index.json:6373` — Persist realization admission with the status change",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L6373
- `NikolasP98/minion-meta@dev rankings/index.json:7389` — ties at identical microsecond timestamps could skip a row",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L7389
- `NikolasP98/minion-meta@dev rankings/index.json:7455` — First-document branding needs an SSR compatibility audit",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L7455
- `NikolasP98/minion-meta@dev rankings/index.json:8045` — A profile has one immutable gateway binding; concurrent multi-org",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L8045
- `NikolasP98/minion-meta@dev rankings/index.json:9157` — the F1 mapping cutover writer and its cutover_pending_sources census refusal do",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9157
- `NikolasP98/minion-meta@dev rankings/index.json:9356` — spec 139 §6 - a failed send is never retried",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9356
- `NikolasP98/minion-meta@dev rankings/index.json:9391` — dragging/dropping an event INTO a closure is not warned",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9391
- `NikolasP98/minion-meta@dev rankings/index.json:9423` — cancelling a plan leaves its already-paid instalment lines",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9423
- `NikolasP98/minion-meta@dev rankings/index.json:9521` — spec 139 §6 - sends go through the hub's SYSTEM gateway, not the org's lease",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9521
- `NikolasP98/minion-meta@dev rankings/index.json:9586` — a following cancel is N independent transactions, not one",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9586
- `NikolasP98/minion-meta@dev rankings/index.json:10824` — messages.is_bot is not set reliably on gateway outbound rows",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L10824
- `NikolasP98/minion-meta@dev rankings/index.json:10888` — a swap is recorded in the audit log but this",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L10888
- `NikolasP98/minion-meta@dev rankings/index.json:12639` — qualify Safari compositionend-before-Enter/229",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L12639
- `NikolasP98/minion-meta@dev rankings/index.json:12671` — Replace this bounded best-effort fan-out with the durable...",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L12671
- `NikolasP98/minion-meta@dev rankings/index.json:12736` — spec 125 admission-snapshot.md also requires the native route/module",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L12736
- `NikolasP98/minion-meta@dev rankings/index.json:12768` — logicalRowPresent ignores plan/grant facets of the client row",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L12768
- `NikolasP98/minion-meta@dev rankings/index.json:12834` — classification/evidence/proposal DTOs (T015-T022) are not defined yet",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L12834
- `NikolasP98/minion-meta@dev rankings/index.json:12866` — spec 134 (appointment statuses) is not built",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L12866
- `NikolasP98/minion-meta@dev rankings/index.json:13330` — drizzle/0008_workshop_thumbnail.sql (ALTER TABLE",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L13330
- `NikolasP98/minion-meta@dev rankings/index.json:13948` — prove the virtual env modules stay empty against the canary",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L13948
- `NikolasP98/minion-meta@dev rankings/index.json:15331` — per-booking check, not the groupId-merged visit",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L15331
- `NikolasP98/minion-meta@dev rankings/index.json:15363` — provider filter — only 'susii' invoices count; tax-ledger (sunat-sire)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L15363
- `NikolasP98/minion-meta@dev rankings/index.json:15396` — /api/pos/shifts/auto-close ... missing from this list",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L15396
- `NikolasP98/minion-meta@dev rankings/index.json:18370` — these rows, the shift dialog opened from them and the unscheduled sheet have",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L18370
- `NikolasP98/minion-meta@dev rankings/index.json:18603` — Retain tombstones until provider write-quiescence",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L18603
- `NikolasP98/minion-meta@dev rankings/index.json:24398` — spec 039 marker in dataset-ctx.ts",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24398
- `NikolasP98/minion-meta@dev rankings/index.json:24433` — honor the shared coarse-pointer floor; meta proposals/2026-12-01-hub-modern-web-deeper.md D-02",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24433
- `NikolasP98/minion-meta@dev rankings/index.json:24530` — apps that still have a connection are never pruned; add an unused-for-90-days",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24530
- `NikolasP98/minion-meta@dev rankings/index.json:24565` — honor the shared coarse-pointer floor; meta proposals/2026-12-01-hub-modern-web-deeper.md D-02",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24565
- `NikolasP98/minion-meta@dev rankings/index.json:24598` — the confirmed root cause (QA-stack app logs) was' is incomplete in src/routes/api/pos/settings/+server.ts"
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24598
- `NikolasP98/minion-meta@dev rankings/index.json:24729` — honor the shared coarse-pointer floor; meta proposals/2026-12-01-hub-modern-web-deeper.md D-02",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24729
- `NikolasP98/minion-meta@dev rankings/index.json:28386` — qualify historical stock denomination before currency formatting",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L28386
- `NikolasP98/minion-meta@dev rankings/index.json:28418` — dialog names the VISIT's service titles, not every...",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L28418
- `NikolasP98/minion-meta@dev rankings/index.json:28519` — qualify historical stock denomination before currency formatting",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L28519
- `NikolasP98/minion-meta@dev rankings/index.json:29239` — no two-backend native test of poster-vs-void (job-stock fixture has no POS tables)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L29239
- `NikolasP98/minion-meta@dev rankings/index.json:29336` — Client ID Metadata Documents (CIMD) are not supported",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L29336
- `NikolasP98/minion-meta@dev rankings/index.json:34777` — Chromium only; the configs' Firefox and WebKit projects are not in CI yet",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L34777
- `NikolasP98/minion-meta@dev rankings/index.json:34843` — Chromium only; the workshop config's Firefox and WebKit projects are not in",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L34843
- `NikolasP98/minion-meta@dev rankings/index.json:34875` — qualify provider sign-in and file drops in installed OS webviews",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L34875
- `NikolasP98/minion-meta@dev rankings/index.json:35597` — the plan button is gated on pos:create, but server-side",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L35597
- `NikolasP98/minion-meta@dev rankings/index.json:38132` — ${owner} not implemented in audit.sql.integration.test.ts",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L38132
- `NikolasP98/minion-meta@dev rankings/index.json:38261` — no org business-hours/timezone table exists yet",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L38261
- `NikolasP98/minion-meta@dev rankings/index.json:38585` — assistant opens this party form via ?new=1, but POST",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L38585
- `NikolasP98/minion-meta@dev rankings/index.json:38751` — resourceId is only ever set from the calendar's",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L38751
- `NikolasP98/minion-meta@dev rankings/index.json:43133` — a'",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L43133
- `NikolasP98/minion-meta@dev rankings/index.json:47424` — plain limit, newest-first — no server pagination. Fine at...",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L47424
- `NikolasP98/minion-meta@dev rankings/index.json:47800` — duplicates the b.qty <= i.reorder_level predicate",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L47800
- `NikolasP98/minion-meta@dev rankings/index.json:47962` — a \"send me updates\" list (newsletter or WhatsApp broadcast",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L47962
