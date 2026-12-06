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

- `NikolasP98/minion-meta@dev rankings/index.json:1397` — use getOrgTransactionDb(ctx.db).transaction here (pg-pool.ts requires the RLS client for SET LOCAL)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L1397
- `NikolasP98/minion-meta@dev rankings/index.json:3317` — an unlock deletes the row and leaves no audit trace",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L3317
- `NikolasP98/minion-meta@dev rankings/index.json:3386` — agenda closures (spec 147, sched_closures) are NOT subtracted here",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L3386
- `NikolasP98/minion-meta@dev rankings/index.json:4307` — the ticket (money) and the stock issue are still two",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L4307
- `NikolasP98/minion-meta@dev rankings/index.json:4374` — a reminder row without account_id (legacy rows, or sent on the gateway",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L4374
- `NikolasP98/minion-meta@dev rankings/index.json:5437` — qualify CRM/POS leave-return with an authenticated session",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L5437
- `NikolasP98/minion-meta@dev rankings/index.json:5508` — guard IME confirmation and Safari Enter/229 before submission; meta proposals/2026-12-01-hub-modern-web-deeper.md D-01",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L5508
- `NikolasP98/minion-meta@dev rankings/index.json:6412` — Persist realization admission with the status change",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L6412
- `NikolasP98/minion-meta@dev rankings/index.json:7494` — ties at identical microsecond timestamps could skip a row",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L7494
- `NikolasP98/minion-meta@dev rankings/index.json:7560` — First-document branding needs an SSR compatibility audit",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L7560
- `NikolasP98/minion-meta@dev rankings/index.json:8153` — A profile has one immutable gateway binding; concurrent multi-org",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L8153
- `NikolasP98/minion-meta@dev rankings/index.json:9263` — the F1 mapping cutover writer and its cutover_pending_sources census refusal do",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9263
- `NikolasP98/minion-meta@dev rankings/index.json:9462` — spec 139 §6 - a failed send is never retried",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9462
- `NikolasP98/minion-meta@dev rankings/index.json:9497` — dragging/dropping an event INTO a closure is not warned",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9497
- `NikolasP98/minion-meta@dev rankings/index.json:9529` — cancelling a plan leaves its already-paid instalment lines",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9529
- `NikolasP98/minion-meta@dev rankings/index.json:9627` — spec 139 §6 - sends go through the hub's SYSTEM gateway, not the org's lease",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9627
- `NikolasP98/minion-meta@dev rankings/index.json:9692` — a following cancel is N independent transactions, not one",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9692
- `NikolasP98/minion-meta@dev rankings/index.json:11101` — messages.is_bot is not set reliably on gateway outbound rows",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L11101
- `NikolasP98/minion-meta@dev rankings/index.json:11133` — a swap is recorded in the audit log but this",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L11133
- `NikolasP98/minion-meta@dev rankings/index.json:12883` — qualify Safari compositionend-before-Enter/229",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L12883
- `NikolasP98/minion-meta@dev rankings/index.json:12915` — Replace this bounded best-effort fan-out with the durable...",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L12915
- `NikolasP98/minion-meta@dev rankings/index.json:12980` — spec 125 admission-snapshot.md also requires the native route/module",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L12980
- `NikolasP98/minion-meta@dev rankings/index.json:13012` — logicalRowPresent ignores plan/grant facets of the client row",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L13012
- `NikolasP98/minion-meta@dev rankings/index.json:13078` — classification/evidence/proposal DTOs (T015-T022) are not defined yet",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L13078
- `NikolasP98/minion-meta@dev rankings/index.json:13110` — spec 134 (appointment statuses) is not built",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L13110
- `NikolasP98/minion-meta@dev rankings/index.json:13574` — drizzle/0008_workshop_thumbnail.sql (ALTER TABLE",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L13574
- `NikolasP98/minion-meta@dev rankings/index.json:14225` — prove the virtual env modules stay empty against the canary",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L14225
- `NikolasP98/minion-meta@dev rankings/index.json:15608` — per-booking check, not the groupId-merged visit",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L15608
- `NikolasP98/minion-meta@dev rankings/index.json:15640` — provider filter — only 'susii' invoices count; tax-ledger (sunat-sire)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L15640
- `NikolasP98/minion-meta@dev rankings/index.json:15673` — /api/pos/shifts/auto-close ... missing from this list",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L15673
- `NikolasP98/minion-meta@dev rankings/index.json:18582` — these rows, the shift dialog opened from them and the unscheduled sheet have",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L18582
- `NikolasP98/minion-meta@dev rankings/index.json:21712` — 'Retain tombstones until provider write-quiescence'",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L21712
- `NikolasP98/minion-meta@dev rankings/index.json:24717` — spec 039 marker in dataset-ctx.ts",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24717
- `NikolasP98/minion-meta@dev rankings/index.json:24752` — honor the shared coarse-pointer floor; meta proposals/2026-12-01-hub-modern-web-deeper.md D-02",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24752
- `NikolasP98/minion-meta@dev rankings/index.json:24849` — apps that still have a connection are never pruned; add an unused-for-90-days",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24849
- `NikolasP98/minion-meta@dev rankings/index.json:24884` — honor the shared coarse-pointer floor; meta proposals/2026-12-01-hub-modern-web-deeper.md D-02",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24884
- `NikolasP98/minion-meta@dev rankings/index.json:24917` — the confirmed root cause (QA-stack app logs) was' is incomplete in src/routes/api/pos/settings/+server.ts"
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24917
- `NikolasP98/minion-meta@dev rankings/index.json:25048` — honor the shared coarse-pointer floor; meta proposals/2026-12-01-hub-modern-web-deeper.md D-02",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L25048
- `NikolasP98/minion-meta@dev rankings/index.json:28738` — qualify historical stock denomination before currency formatting",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L28738
- `NikolasP98/minion-meta@dev rankings/index.json:28770` — dialog names the VISIT's service titles, not every...",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L28770
- `NikolasP98/minion-meta@dev rankings/index.json:28871` — qualify historical stock denomination before currency formatting",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L28871
- `NikolasP98/minion-meta@dev rankings/index.json:29623` — no two-backend native test of poster-vs-void (job-stock fixture has no POS tables)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L29623
- `NikolasP98/minion-meta@dev rankings/index.json:29720` — Client ID Metadata Documents (CIMD) are not supported",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L29720
- `NikolasP98/minion-meta@dev rankings/index.json:35227` — Chromium only; the configs' Firefox and WebKit projects are not in CI yet",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L35227
- `NikolasP98/minion-meta@dev rankings/index.json:35293` — Chromium only; the workshop config's Firefox and WebKit projects are not in",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L35293
- `NikolasP98/minion-meta@dev rankings/index.json:35325` — qualify provider sign-in and file drops in installed OS webviews",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L35325
- `NikolasP98/minion-meta@dev rankings/index.json:36047` — the plan button is gated on pos:create, but server-side",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L36047
- `NikolasP98/minion-meta@dev rankings/index.json:38518` — ${owner} not implemented in audit.sql.integration.test.ts",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L38518
- `NikolasP98/minion-meta@dev rankings/index.json:38647` — no org business-hours/timezone table exists yet",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L38647
- `NikolasP98/minion-meta@dev rankings/index.json:38939` — assistant opens this party form via ?new=1, but POST",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L38939
- `NikolasP98/minion-meta@dev rankings/index.json:39105` — resourceId is only ever set from the calendar's",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L39105
- `NikolasP98/minion-meta@dev rankings/index.json:43618` — a'",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L43618
- `NikolasP98/minion-meta@dev rankings/index.json:48253` — duplicates the b.qty <= i.reorder_level predicate",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L48253
- `NikolasP98/minion-meta@dev rankings/index.json:48415` — a \"send me updates\" list (newsletter or WhatsApp broadcast",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L48415
