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

- `NikolasP98/minion-meta@dev rankings/index.json:1395` — use getOrgTransactionDb(ctx.db).transaction here (pg-pool.ts requires the RLS client for SET LOCAL)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L1395
- `NikolasP98/minion-meta@dev rankings/index.json:3379` — an unlock deletes the row and leaves no audit trace",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L3379
- `NikolasP98/minion-meta@dev rankings/index.json:3448` — agenda closures (spec 147, sched_closures) are NOT subtracted here",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L3448
- `NikolasP98/minion-meta@dev rankings/index.json:4368` — the ticket (money) and the stock issue are still two",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L4368
- `NikolasP98/minion-meta@dev rankings/index.json:4435` — a reminder row without account_id (legacy rows, or sent on the gateway",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L4435
- `NikolasP98/minion-meta@dev rankings/index.json:5503` — qualify CRM/POS leave-return with an authenticated session",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L5503
- `NikolasP98/minion-meta@dev rankings/index.json:7493` — First-document branding needs an SSR compatibility audit",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L7493
- `NikolasP98/minion-meta@dev rankings/index.json:8156` — A profile has one immutable gateway binding; concurrent multi-org",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L8156
- `NikolasP98/minion-meta@dev rankings/index.json:9233` — the F1 mapping cutover writer and its cutover_pending_sources census refusal do",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9233
- `NikolasP98/minion-meta@dev rankings/index.json:9432` — spec 139 §6 - a failed send is never retried",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9432
- `NikolasP98/minion-meta@dev rankings/index.json:9467` — dragging/dropping an event INTO a closure is not warned",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9467
- `NikolasP98/minion-meta@dev rankings/index.json:9499` — cancelling a plan leaves its already-paid instalment lines",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9499
- `NikolasP98/minion-meta@dev rankings/index.json:9597` — spec 139 §6 - sends go through the hub's SYSTEM gateway, not the org's lease",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9597
- `NikolasP98/minion-meta@dev rankings/index.json:9662` — a following cancel is N independent transactions, not one",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9662
- `NikolasP98/minion-meta@dev rankings/index.json:11042` — messages.is_bot is not set reliably on gateway outbound rows",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L11042
- `NikolasP98/minion-meta@dev rankings/index.json:11074` — a swap is recorded in the audit log but this",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L11074
- `NikolasP98/minion-meta@dev rankings/index.json:12822` — Replace this bounded best-effort fan-out with the durable...",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L12822
- `NikolasP98/minion-meta@dev rankings/index.json:12887` — spec 125 admission-snapshot.md also requires the native route/module",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L12887
- `NikolasP98/minion-meta@dev rankings/index.json:12919` — logicalRowPresent ignores plan/grant facets of the client row",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L12919
- `NikolasP98/minion-meta@dev rankings/index.json:12985` — classification/evidence/proposal DTOs (T015-T022) are not defined yet",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L12985
- `NikolasP98/minion-meta@dev rankings/index.json:13017` — spec 134 (appointment statuses) is not built",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L13017
- `NikolasP98/minion-meta@dev rankings/index.json:13551` — drizzle/0008_workshop_thumbnail.sql (ALTER TABLE",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L13551
- `NikolasP98/minion-meta@dev rankings/index.json:14202` — prove the virtual env modules stay empty against the canary",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L14202
- `NikolasP98/minion-meta@dev rankings/index.json:15553` — provider filter — only 'susii' invoices count; tax-ledger (sunat-sire)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L15553
- `NikolasP98/minion-meta@dev rankings/index.json:15586` — /api/pos/shifts/auto-close ... missing from this list",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L15586
- `NikolasP98/minion-meta@dev rankings/index.json:18493` — these rows, the shift dialog opened from them and the unscheduled sheet have",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L18493
- `NikolasP98/minion-meta@dev rankings/index.json:21555` — 'Retain tombstones until provider write-quiescence'",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L21555
- `NikolasP98/minion-meta@dev rankings/index.json:24492` — spec 039 marker in dataset-ctx.ts",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24492
- `NikolasP98/minion-meta@dev rankings/index.json:24589` — apps that still have a connection are never pruned; add an unused-for-90-days",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24589
- `NikolasP98/minion-meta@dev rankings/index.json:24622` — the confirmed root cause (QA-stack app logs) was' is incomplete in src/routes/api/pos/settings/+server.ts"
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24622
- `NikolasP98/minion-meta@dev rankings/index.json:24686` — channel.whatsapp_logged_out (spec Slice 4) is SKIPPED",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24686
- `NikolasP98/minion-meta@dev rankings/index.json:28615` — qualify historical stock denomination before currency formatting",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L28615
- `NikolasP98/minion-meta@dev rankings/index.json:28647` — dialog names the VISIT's service titles, not every...",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L28647
- `NikolasP98/minion-meta@dev rankings/index.json:28748` — qualify historical stock denomination before currency formatting",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L28748
- `NikolasP98/minion-meta@dev rankings/index.json:29600` — no two-backend native test of poster-vs-void (job-stock fixture has no POS tables)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L29600
- `NikolasP98/minion-meta@dev rankings/index.json:29697` — Client ID Metadata Documents (CIMD) are not supported",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L29697
- `NikolasP98/minion-meta@dev rankings/index.json:35141` — Chromium only; the configs' Firefox and WebKit projects are not in CI yet",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L35141
- `NikolasP98/minion-meta@dev rankings/index.json:35207` — Chromium only; the workshop config's Firefox and WebKit projects are not in",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L35207
- `NikolasP98/minion-meta@dev rankings/index.json:35239` — qualify provider sign-in and file drops in installed OS webviews",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L35239
- `NikolasP98/minion-meta@dev rankings/index.json:35929` — the plan button is gated on pos:create, but server-side",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L35929
- `NikolasP98/minion-meta@dev rankings/index.json:38400` — ${owner} not implemented in audit.sql.integration.test.ts",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L38400
- `NikolasP98/minion-meta@dev rankings/index.json:38788` — assistant opens this party form via ?new=1, but POST",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L38788
- `NikolasP98/minion-meta@dev rankings/index.json:38954` — resourceId is only ever set from the calendar's",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L38954
- `NikolasP98/minion-meta@dev rankings/index.json:39189` — ties at identical microsecond timestamps could skip a row'",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L39189
- `NikolasP98/minion-meta@dev rankings/index.json:43532` — a'",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L43532
- `NikolasP98/minion-meta@dev rankings/index.json:48364` — a \"send me updates\" list (newsletter or WhatsApp broadcast",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L48364
- `NikolasP98/minion-meta@dev rankings/index.json:51439` — qualify deliberate mixed mouse/touch to Space",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L51439
