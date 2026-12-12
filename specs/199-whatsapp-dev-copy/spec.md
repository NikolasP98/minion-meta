# Feature specification: Isolated WhatsApp dev copy

**Status**: Draft for the owner-requested implementation PRs. No approval to merge or roll out.
**Created**: 2026-12-09

## User scenarios and testing

### Story 1 — Link a second device without moving production (P1)

An operator selects Dev and adds a WhatsApp account that production already
holds. The gateway authenticates as a registered Dev row and gets an isolated
copy. Production's claim does not move. A second Dev copy is refused. A second
production claimant is refused as before, with the same cross-org alerts.

### Story 2 — Test a message without enabling a second assistant (P1)

The dev copy opens a live transport without registering the ordinary inbound or
egress handlers. The same provider message reaching both devices adds only the
production ledger row and INSERT broadcast. A signed-in operator requests a
test text DM for the copy. Only the bound gateway may consume that request once.
Neither reminders nor the raw operator RPC token can authorize a manual send.

### Story 3 — Stop or remove the copy safely (P1)

Restart keeps the dev-only mode. If authority cannot be verified, the dev copy
does not run the ordinary provider. Removing the copy releases only the dev row.
An informational notice is emitted at most once per number and production holder.

## Requirements

- **FR-001**: Treat the authenticated, current Hub gateway row and its persisted
  channel as authority. Browser selection can request the mode, never prove it.
  Add a capability/version hint so old Gateways cannot treat a dev response as
  regular authorization. Preserve legacy behavior for ordinary claims.
- **FR-002**: Keep production rows and the old global unique index. Store a dev
  copy in a separate, gateway-scoped relation unique by normalized number. Require
  an incumbent production row for new admission. A confirmed copy stays isolated
  if that row disappears. Do not authorize another dev gateway or slot.
- **FR-002a**: A dev copy is admitted, checked and allowed to send only while no gateway of another organisation holds the number's production claim: same organisation only, decided by the owner on 10 Dec 2026 (hub #848).
- **FR-003**: Persist dev-copy intent and a restrictive marker before credential
  promotion. A missing/denied reply cannot promote a candidate to a production
  role. On restart validate the same account/identity through the Hub. Fence
  known dev slots when the marker/claim disagree. Never silently replace a
  marked slot with an ordinary pairing. Release/failure compensation is scoped
  to the candidate. Do not share auth state across gateways.
- **FR-004**: Do not attach ordinary message, history, contacts, presence,
  read-receipt or egress hooks to the copy, including after reconnect. Do not
  advertise it as a reply sender. Do not forward a copy logout as the incumbent's.
  Ingest must drop known dev-copy messages and patches before any tenant writes
  or reminders while acknowledging receipt of dropped outbox items. Always set
  `markOnlineOnConnect: false` for the copy. The provider's one automatic
  `unavailable` per open is allowed. No app-initiated presence or other presence
  is allowed. WhatsApp transport acknowledgements can still occur and are not
  read receipts. Production-device behavior remains unqualified.
- **FR-005**: A manually requested send uses the current Dev lease and the
  authenticated human's gateway access and channel-management capability.
  Scope a short-lived one-time authorization to the dev gateway, slot, recipient
  and text. Reject groups, self sends, altered payloads and replay. Do not
  dispatch a dev send to production or write a Hub ledger row for it.
- **FR-006**: Separate authorization, notification and production mutation. Use
  the existing scoped inbox, informational only, with a stable dedupe per number
  and incumbent. Never include the full number or foreign gateway metadata.
- **FR-007**: Retain current production contract on ordinary Hub outages,
  restarts, and old client calls. Roll the compatible Hub out before exposing the
  new pairing mode. No deployment is authorized by this spec.

## Success criteria

- Concurrent dev claims produce one copy. The production holder row is unchanged.
- A production duplicate of another org is refused and writes exactly one critical
  notice per side. A successful dev admission produces at most one informational
  notice and no critical notice.
- Stub sockets and synthetic ingest show zero dev automation/ledger side effects,
  one production insert/signal, and one explicitly authorized outgoing text.
- Revoked, mismatched, replayed and expired sends never call the provider.
- The PRs build independently, with synthetic tests, no real account, and
  actual PR and branch-full-suite gates reported separately.

## Evidence and deliberate sequencing

See the [claim proposal amendment](../../proposals/2026-12-06-whatsapp-claim-org-rule.md#amendment-on-9-december--one-non-automating-dev-copy)
for the AS-IS and the five owner defaults. The owner requested the proposal
and product drafts without waiting for proposal merge. Human security/data
review and merge remain gated. No full suite is run on this host.
The coordinator authorized the drafts with the unavailable-only exception.
No change to the Baileys dependency is authorized.

## Amendment on 10 December — the "no dev gateway" hint

The owner approved one hint on 10 December 2026: "Yes, add the hint". In
Communications, the dev copies box only appears on the DEV build. If this
browser session picked DEV and the Hub then dropped that pick because the active
organisation has no dev gateway, one caption appears where the box would be:
"Build switched back to PRD: this organisation has no dev gateway. WhatsApp dev
copies appear in an organisation that has one." The pick can be dropped on page
load or when switching organisation. The hint shows only to people who can
manage gateway channels (the same gate as the box) and never together with the
box. Picking a channel, or an organisation with a dev gateway, clears it. It has
no link, no list of organisations and no new API. It is informational only and
changes none of the requirements above.
