---
id: handoff-minion-meta-221859101
title: Handoff marker — rankings/index.json (minion-meta)
status: review
created: 2026-09-04
updated: 2026-12-07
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

## Markers (as of 2026-12-07)

- `NikolasP98/minion-meta@dev rankings/index.json:1473` — use getOrgTransactionDb(ctx.db).transaction here (pg-pool.ts requires the RLS client for SET LOCAL)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L1473
- `NikolasP98/minion-meta@dev rankings/index.json:3393` — an unlock deletes the row and leaves no audit trace",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L3393
- `NikolasP98/minion-meta@dev rankings/index.json:3462` — agenda closures (spec 147, sched_closures) are NOT subtracted here",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L3462
- `NikolasP98/minion-meta@dev rankings/index.json:4313` — the ticket (money) and the stock issue are still two",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L4313
- `NikolasP98/minion-meta@dev rankings/index.json:4415` — a reminder row without account_id (legacy rows, or sent on the gateway",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L4415
- `NikolasP98/minion-meta@dev rankings/index.json:5480` — qualify CRM/POS leave-return with an authenticated session",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L5480
- `NikolasP98/minion-meta@dev rankings/index.json:7396` — First-document branding needs an SSR compatibility audit",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L7396
- `NikolasP98/minion-meta@dev rankings/index.json:8024` — A profile has one immutable gateway binding; concurrent multi-org",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L8024
- `NikolasP98/minion-meta@dev rankings/index.json:9135` — the F1 mapping cutover writer and its cutover_pending_sources census refusal do",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9135
- `NikolasP98/minion-meta@dev rankings/index.json:9369` — spec 139 §6 - a failed send is never retried",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9369
- `NikolasP98/minion-meta@dev rankings/index.json:9404` — dragging/dropping an event INTO a closure is not warned",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9404
- `NikolasP98/minion-meta@dev rankings/index.json:9436` — cancelling a plan leaves its already-paid instalment lines",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9436
- `NikolasP98/minion-meta@dev rankings/index.json:9534` — spec 139 §6 - sends go through the hub's SYSTEM gateway, not the org's lease",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9534
- `NikolasP98/minion-meta@dev rankings/index.json:9599` — a following cancel is N independent transactions, not one",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L9599
- `NikolasP98/minion-meta@dev rankings/index.json:10905` — messages.is_bot is not set reliably on gateway outbound rows",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L10905
- `NikolasP98/minion-meta@dev rankings/index.json:10937` — a swap is recorded in the audit log but this",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L10937
- `NikolasP98/minion-meta@dev rankings/index.json:12750` — Replace this bounded best-effort fan-out with the durable...",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L12750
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
- `NikolasP98/minion-meta@dev rankings/index.json:14234` — prove the virtual env modules stay empty against the canary",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L14234
- `NikolasP98/minion-meta@dev rankings/index.json:15618` — provider filter — only 'susii' invoices count; tax-ledger (sunat-sire)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L15618
- `NikolasP98/minion-meta@dev rankings/index.json:15651` — /api/pos/shifts/auto-close ... missing from this list",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L15651
- `NikolasP98/minion-meta@dev rankings/index.json:18591` — these rows, the shift dialog opened from them and the unscheduled sheet have",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L18591
- `NikolasP98/minion-meta@dev rankings/index.json:21584` — 'Retain tombstones until provider write-quiescence'",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L21584
- `NikolasP98/minion-meta@dev rankings/index.json:24519` — spec 039 marker in dataset-ctx.ts",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24519
- `NikolasP98/minion-meta@dev rankings/index.json:24616` — apps that still have a connection are never pruned; add an unused-for-90-days",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24616
- `NikolasP98/minion-meta@dev rankings/index.json:24685` — the confirmed root cause (QA-stack app logs) was' is incomplete in src/routes/api/pos/settings/+server.ts"
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24685
- `NikolasP98/minion-meta@dev rankings/index.json:24749` — channel.whatsapp_logged_out (spec Slice 4) is SKIPPED",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L24749
- `NikolasP98/minion-meta@dev rankings/index.json:28577` — qualify historical stock denomination before currency formatting",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L28577
- `NikolasP98/minion-meta@dev rankings/index.json:28609` — dialog names the VISIT's service titles, not every...",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L28609
- `NikolasP98/minion-meta@dev rankings/index.json:28710` — qualify historical stock denomination before currency formatting",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L28710
- `NikolasP98/minion-meta@dev rankings/index.json:29597` — no two-backend native test of poster-vs-void (job-stock fixture has no POS tables)",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L29597
- `NikolasP98/minion-meta@dev rankings/index.json:29694` — Client ID Metadata Documents (CIMD) are not supported",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L29694
- `NikolasP98/minion-meta@dev rankings/index.json:35235` — Chromium only; the configs' Firefox and WebKit projects are not in CI yet",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L35235
- `NikolasP98/minion-meta@dev rankings/index.json:35301` — Chromium only; the workshop config's Firefox and WebKit projects are not in",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L35301
- `NikolasP98/minion-meta@dev rankings/index.json:35333` — qualify provider sign-in and file drops in installed OS webviews",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L35333
- `NikolasP98/minion-meta@dev rankings/index.json:35992` — the plan button is gated on pos:create, but server-side",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L35992
- `NikolasP98/minion-meta@dev rankings/index.json:38496` — ${owner} not implemented in audit.sql.integration.test.ts",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L38496
- `NikolasP98/minion-meta@dev rankings/index.json:38884` — assistant opens this party form via ?new=1, but POST",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L38884
- `NikolasP98/minion-meta@dev rankings/index.json:39050` — resourceId is only ever set from the calendar's",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L39050
- `NikolasP98/minion-meta@dev rankings/index.json:39285` — ties at identical microsecond timestamps could skip a row'",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L39285
- `NikolasP98/minion-meta@dev rankings/index.json:43629` — a'",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L43629
- `NikolasP98/minion-meta@dev rankings/index.json:48561` — a \"send me updates\" list (newsletter or WhatsApp broadcast",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L48561
- `NikolasP98/minion-meta@dev rankings/index.json:51610` — qualify deliberate mixed mouse/touch to Space",
  https://github.com/NikolasP98/minion-meta/blob/dev/rankings/index.json#L51610
