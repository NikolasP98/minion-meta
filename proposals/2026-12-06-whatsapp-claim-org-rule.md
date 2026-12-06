---
id: 2026-12-06-whatsapp-claim-org-rule
title: "WhatsApp number claims: only the number's own organization can claim it, and a refusal reaches both sides"
status: draft
created: 2026-12-06
updated: 2026-12-06
repos: [minion_hub]
tags: [security, logic]
---

# WhatsApp number claims: the number's own organization only

Amendment to [2026-12-02-whatsapp-stop-unrequested-relinks](2026-12-02-whatsapp-stop-unrequested-relinks.md)
(slice S1, hub route `POST /api/gateway/whatsapp/claim`).

Owner decision (6 Dec 2026, verbatim): "Build the claim fix now (only an org's own paired
numbers can be claimed, plus an alert on a refused claim)? → Yes, build it now".

## Problem (AS-IS)

The claim route gives an unclaimed number to the first gateway that asks. It never checks
that the asking gateway's organization has anything to do with the number. A wrong claim
is a block, not a takeover: the rightful gateway is told "held by another organization"
and does not start the number. Every gateway is the owner's today, so this is a gap, not
an incident.

Anchor: `src/routes/api/gateway/whatsapp/claim/+server.ts` (hub master `cae0dfab`): the
insert runs before any ownership check.

## Where a number's organization is recorded (audit)

- `channels` rows: `type = 'whatsapp'`, `account_id` = the gateway account id (`+digits`
  for a paired account), `tenant_id`, `gateway_id`. Channel-sync writes them from each
  gateway's config through `channels.accountOrgs`. One account can map to several
  organizations, and a gateway can host another organization's account. For example,
  FACES rows for the numbers ending 526 and 833 carry a `netcup-prd` gateway id, while
  both `netcup-prd` gateway rows belong to MINION and PINONITE.
- `whatsapp_number_claims`: the holder gateway's `org_id`.
- Nothing else. An account named by its slot (`default`) has no number in the hub.

The asking gateway is resolved by `legacy_server_id` or `id` together with the token's
organization, never by name. Two gateway rows with the same name are therefore fine. If two
rows share a `legacy_server_id`, the route already answers 401, and that gateway starts
the account anyway (fail open, unchanged).

## Fix (TO-BE)

A claim for a number is **allowed** when any of these holds:

1. no `channels` row has the number (a brand-new number at first pairing);
2. a row with the number has `tenant_id` = the asking gateway's organization;
3. a row with the number has `gateway_id` = the asking gateway (the hub's synced record
   that this gateway's config carries the number for some organization).

Otherwise it is **refused** without touching the claims table. The gateway sees the same
answer as for a held number: `{ claimed: false, holder: { gateway: 'another organization' } }`.

A claim the primary key refuses because another organization's gateway holds the number
is refused as today.

On either cross-organization refusal, the hub writes one inbox alert to each side: the
organization that asked, and the one the number belongs to (the holder's organization,
or else the channel rows' organizations). The alert is critical, goes to the role
`channels:manage`, and links to `/settings?s=comms`. Its dedupe key is fixed per number,
asking gateway and receiving organization, so a gateway retrying every 5 minutes never
adds rows, even after someone resolves the first one. The number is shown masked (`…738`).

Invariants: same-organization behavior is unchanged (holder re-claim, pairing rename,
release, same-gateway other-account refusal). Another organization's gateway and account
names are never disclosed.

Clause 3 is the coordinator's call (6 Dec), not an owner decision; the owner can overturn
it before merge. Without it, a gateway that belongs to one organization but hosts another
organization's account would be refused its own number.

## Delta and proof

Hub tests (PGlite):

- same organization, by `tenant_id`: allowed;
- unknown number: allowed;
- other organization's channel row only, no claim yet: refused, nothing inserted, one
  alert to each organization;
- a repeat refusal leaves the alert count unchanged;
- clause 3: a gateway of organization A whose own synced row puts the number under
  organization B: allowed;
- another organization's gateway already holds the claim: refused, with both alerts.

## Not covered (known limits)

- **A gateway can vouch for itself through clause 3.** Channel-sync trusts the gateway's
  config. `POST /api/internal/channels/backfill`, authorized by the gateway's own token,
  writes `channels` rows for every organization listed in that gateway's
  `channels.accountOrgs`. It never checks that the gateway serves those organizations.
  A gateway can therefore add a number to its own config, have the row written, and then
  claim the number. The sync itself is out of scope for this change.
- **An authenticated gateway can probe and cause alerts.** The answer is the same
  whether another organization has the number in its channels or holds the claim. It
  still differs from "unknown number, claimed", so any gateway token can learn that a
  number belongs to some other organization (rate limit 30/min per gateway). The same
  gateway can create up to 30 alerts a minute in another organization by cycling
  numbers, because the dedupe is per number. Requiring proof of pairing before the check
  would need a gateway change, which is out of scope here.
- The rule is only as fresh as the last channel sync. A number re-homed on the server
  but not yet re-synced follows its old rows; clause 2 covers the observed FACES case
  (738 and 833 live on the faces gateway, with FACES rows).
- A claim one organization already holds wrongly (from before this change) is not moved
  to the rightful organization. The operator deletes the row, as in the S1 rollout.
- Alert text is fixed Spanish, as for the S4 logout alert.
