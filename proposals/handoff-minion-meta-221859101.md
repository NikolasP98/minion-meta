---
id: handoff-minion-meta-221859101
title: Handoff marker — rankings/index.json (minion-meta)
status: review
created: 2026-09-04
updated: 2026-12-05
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

## Markers (as of 2026-12-05)

- `NikolasP98/minion-meta@dev rankings/index.json:1393` — use getOrgTransactionDb(ctx.db).transaction here (pg-pool.ts requires the RLS client for SET LOCAL)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L1393
- `NikolasP98/minion-meta@dev rankings/index.json:3177` — an unlock deletes the row and leaves no audit trace",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L3177
- `NikolasP98/minion-meta@dev rankings/index.json:3280` — agenda closures (spec 147, sched_closures) are NOT subtracted here",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L3280
- `NikolasP98/minion-meta@dev rankings/index.json:4309` — the ticket (money) and the stock issue are still two",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L4309
- `NikolasP98/minion-meta@dev rankings/index.json:4446` — a reminder row without account_id (legacy rows, or sent on the gateway",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L4446
- `NikolasP98/minion-meta@dev rankings/index.json:5305` — qualify CRM/POS leave-return with an authenticated session",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L5305
- `NikolasP98/minion-meta@dev rankings/index.json:6145` — a realized accrual is counted via (source, source_id, status)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L6145
- `NikolasP98/minion-meta@dev rankings/index.json:6211` — Persist realization admission with the status change",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L6211
- `NikolasP98/minion-meta@dev rankings/index.json:7294` — ties at identical microsecond timestamps could skip a row",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L7294
- `NikolasP98/minion-meta@dev rankings/index.json:7360` — First-document branding needs an SSR compatibility audit",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L7360
- `NikolasP98/minion-meta@dev rankings/index.json:7885` — A profile has one immutable gateway binding; concurrent multi-org",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L7885
- `NikolasP98/minion-meta@dev rankings/index.json:9164` — the F1 mapping cutover writer and its cutover_pending_sources census refusal do",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9164
- `NikolasP98/minion-meta@dev rankings/index.json:9363` — spec 139 §6 - a failed send is never retried",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9363
- `NikolasP98/minion-meta@dev rankings/index.json:9430` — dragging/dropping an event INTO a closure is not warned",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9430
- `NikolasP98/minion-meta@dev rankings/index.json:9462` — Gate constrained capabilities before component mounting, audit token/method authority",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9462
- `NikolasP98/minion-meta@dev rankings/index.json:9494` — cancelling a plan leaves its already-paid instalment lines",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9494
- `NikolasP98/minion-meta@dev rankings/index.json:9560` — spec 139 §6 - sends go through the hub's SYSTEM gateway, not the org's lease",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9560
- `NikolasP98/minion-meta@dev rankings/index.json:9593` — a following cancel is N independent transactions, not one",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9593
- `NikolasP98/minion-meta@dev rankings/index.json:11772` — messages.is_bot is not set reliably on gateway outbound rows",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L11772
- `NikolasP98/minion-meta@dev rankings/index.json:11836` — a swap is recorded in the audit log but this",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L11836
- `NikolasP98/minion-meta@dev rankings/index.json:13341` — Replace this bounded best-effort fan-out with the durable...",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L13341
- `NikolasP98/minion-meta@dev rankings/index.json:13406` — spec 125 admission-snapshot.md also requires the native route/module",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L13406
- `NikolasP98/minion-meta@dev rankings/index.json:13438` — logicalRowPresent ignores plan/grant facets of the client row",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L13438
- `NikolasP98/minion-meta@dev rankings/index.json:13504` — classification/evidence/proposal DTOs (T015-T022) are not defined yet",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L13504
- `NikolasP98/minion-meta@dev rankings/index.json:13536` — spec 134 (appointment statuses) is not built",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L13536
- `NikolasP98/minion-meta@dev rankings/index.json:14097` — drizzle/0008_workshop_thumbnail.sql (ALTER TABLE",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L14097
- `NikolasP98/minion-meta@dev rankings/index.json:15388` — prove the virtual env modules stay empty against the canary",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L15388
- `NikolasP98/minion-meta@dev rankings/index.json:17011` — --apply is intentionally unimplemented. Building it",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L17011
- `NikolasP98/minion-meta@dev rankings/index.json:17242` — per-booking check, not the groupId-merged visit",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L17242
- `NikolasP98/minion-meta@dev rankings/index.json:17274` — provider filter — only 'susii' invoices count; tax-ledger (sunat-sire)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L17274
- `NikolasP98/minion-meta@dev rankings/index.json:17307` — /api/pos/shifts/auto-close ... missing from this list",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L17307
- `NikolasP98/minion-meta@dev rankings/index.json:19166` — these rows, the shift dialog opened from them and the unscheduled sheet have",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L19166
- `NikolasP98/minion-meta@dev rankings/index.json:19400` — Retain tombstones until provider write-quiescence",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L19400
- `NikolasP98/minion-meta@dev rankings/index.json:19464` — an all-or-nothing variant needs setBookingStatus",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L19464
- `NikolasP98/minion-meta@dev rankings/index.json:21370` — proven against the pure isStaleCompleted/isVisitFunded unit",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L21370
- `NikolasP98/minion-meta@dev rankings/index.json:23606` — spec 039 marker in dataset-ctx.ts",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L23606
- `NikolasP98/minion-meta@dev rankings/index.json:23734` — apps that still have a connection are never pruned; add an unused-for-90-days",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L23734
- `NikolasP98/minion-meta@dev rankings/index.json:23766` — the gateway's strict AgentEntrySchema has no per-agent session object",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L23766
- `NikolasP98/minion-meta@dev rankings/index.json:23799` — the confirmed root cause (QA-stack app logs) was' is incomplete in src/routes/api/pos/settings/+server.ts"
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L23799
- `NikolasP98/minion-meta@dev rankings/index.json:23895` — Add an explicitly reviewed indeterminate recovery policy",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L23895
- `NikolasP98/minion-meta@dev rankings/index.json:27589` — qualify historical stock denomination before currency formatting",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L27589
- `NikolasP98/minion-meta@dev rankings/index.json:27621` — dialog names the VISIT's service titles, not every...",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L27621
- `NikolasP98/minion-meta@dev rankings/index.json:27722` — qualify historical stock denomination before currency formatting",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L27722
- `NikolasP98/minion-meta@dev rankings/index.json:28653` — no two-backend native test of poster-vs-void (job-stock fixture has no POS tables)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L28653
- `NikolasP98/minion-meta@dev rankings/index.json:28750` — Client ID Metadata Documents (CIMD) are not supported",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L28750
- `NikolasP98/minion-meta@dev rankings/index.json:31156` — RUC parties created BEFORE 2026-09-17 are unverified",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L31156
- `NikolasP98/minion-meta@dev rankings/index.json:32996` — Chromium only; the configs' Firefox and WebKit projects are not in CI yet",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L32996
- `NikolasP98/minion-meta@dev rankings/index.json:33094` — Chromium only; the workshop config's Firefox and WebKit projects are not in",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L33094
- `NikolasP98/minion-meta@dev rankings/index.json:33126` — qualify provider sign-in and file drops in installed OS webviews",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L33126
- `NikolasP98/minion-meta@dev rankings/index.json:33225` — effectScatter/lines effects need engine-specific reduced-motion",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L33225
- `NikolasP98/minion-meta@dev rankings/index.json:33257` — this file is a partial regression guard, not the migration",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L33257
- `NikolasP98/minion-meta@dev rankings/index.json:33513` — 'Link to…' takes a raw object id, needs a Picker per object",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L33513
- `NikolasP98/minion-meta@dev rankings/index.json:33978` — the plan button is gated on pos:create, but server-side",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L33978
- `NikolasP98/minion-meta@dev rankings/index.json:36213` — ${owner} not implemented in audit.sql.integration.test.ts",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L36213
- `NikolasP98/minion-meta@dev rankings/index.json:36311` — no org business-hours/timezone table exists yet",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L36311
- `NikolasP98/minion-meta@dev rankings/index.json:36604` — assistant opens this party form via ?new=1, but POST",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L36604
- `NikolasP98/minion-meta@dev rankings/index.json:36636` — leave bars + holiday shading come from the loader's current-year",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L36636
- `NikolasP98/minion-meta@dev rankings/index.json:36736` — resourceId is only ever set from the calendar's",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L36736
- `NikolasP98/minion-meta@dev rankings/index.json:39559` — a'",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L39559
- `NikolasP98/minion-meta@dev rankings/index.json:44692` — plain limit, newest-first — no server pagination. Fine at...",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L44692
- `NikolasP98/minion-meta@dev rankings/index.json:44932` — raw fetch + hardcoded EN strings moved verbatim from TeamTab",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L44932
- `NikolasP98/minion-meta@dev rankings/index.json:45100` — duplicates the b.qty <= i.reorder_level predicate",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L45100
- `NikolasP98/minion-meta@dev rankings/index.json:45262` — a \"send me updates\" list (newsletter or WhatsApp broadcast",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L45262
- `NikolasP98/minion-meta@dev rankings/index.json:48416` — raw fetch moved verbatim from TeamTab — migrate to",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L48416
- `NikolasP98/minion-meta@dev rankings/index.json:48785` — 'when attachment_links (spec S1) lands, delete this'",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L48785
