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

## Amendment on 9 December — one non-automating dev copy

The owner wants the local dev gateway to coexist with the production holder as
a separate WhatsApp linked device. Production must retain its current claim,
credentials, routing, and chat history. Examples below use synthetic numbers in
tests. This amendment authorizes no production access, rollout, or relink.

### Source findings (AS-IS)

Gateway `DEV` `54dd2b6cebe89382302d56ceab38603335e18197`, Hub
`master` `53960aa1d8a94baaab60d0d067d892d062089fdc`. Static evidence only.

- **Authority for dev:** Hub persists `gateway.channel` (`dev` or `prd`, default
  `prd`) in `supabase/migrations/20260719210000_gateway_channel_lease.sql:12`.
  Gateway `.github/servers/production.json:46` registers `dev-protopi` on `dev`.
  The registry alone does not authorize a request. A desktop or loopback gateway
  qualifies only if it authenticates as an unambiguous Hub gateway row registered
  as `dev`. The build-channel cookie and caller labels do not prove that.
- **Claims:** the Hub token and optional server hint resolve the gateway, and
  the claim route enforces the row's org
  (`src/server/auth/resolve-identity.ts:114`,
  `src/routes/api/gateway/whatsapp/claim/+server.ts:112`). A foreign-owner
  channel or holder yields a masked refusal and deduped critical notifications
  to both sides. The global primary key permits no second holder
  (`supabase/migrations/20261204120000_whatsapp_number_claims.sql:9`).
  Pairing asks before promoting the candidate and unlinks refused candidate
  credentials, not the incumbent (Gateway `extensions/whatsapp/src/pairing.ts:318`,
  `src/web/number-claim.ts:119`).
- **Inbound duplicates:** each eligible listener can process the same provider
  message. Gateway derives `whatsapp:<accountId>:<providerMessageId>`
  (`src/infra/message-ledger-types.ts:91`). Hub upserts on
  `(org_id, client_id)` (`src/server/services/messages.service.ts:105`), so
  the same key in the same org is one row and one INSERT commit signal, but
  different slot IDs or orgs produce separate rows/signals. A same-org duplicate
  for the same peer normally lands in one grouped thread, not two. Across orgs
  the threads are separate (`messages.service.ts:420`). There is no persisted
  unread cursor in these surfaces. Inserting duplicates can still change counts
  and trigger refreshes.
- **Outbound echoes:** CRM/dock inserts its own outbound row with a synthetic
  client ID and no provider ID (`src/server/services/crm-send.service.ts:27`,
  `:144`). Ordinary live own-device DMs are skipped on the receiving gateway
  (Gateway `src/web/inbound/access-control.ts:159`), but the rule does not cover
  all groups or self chats. History can import an outbound provider-ID row
  alongside a synthetic row (`src/web/inbound/history-messages.ts:40`).
- **Side effects:** independent eligible assistants can both reply. The
  listener can send presence, pairing challenges and read receipts, and fire
  hooks/flows even without a CRM compose call (Gateway
  `src/web/inbound/monitor.ts:110`, `:175`, `:515`, `:530`,
  `src/web/inbound/access-control.ts:199`). Other producers share ordinary
  WhatsApp send adapters, including reminders and notifications. Accepted Hub
  ingest can directly trigger reminders
  (`src/routes/api/messages/ingest/+server.ts:40`). Disabling only replies is
  insufficient.
- **In-flight changes:** [Gateway #394](https://github.com/NikolasP98/minion-ai/pull/394)
  pins the expected phone per slot and reports mismatch, not claim ownership.
  [Gateway #396](https://github.com/NikolasP98/minion-ai/pull/396) moves linked-device
  state to per-slot SQLite and fences the slot writer. It keeps the same
  one-number claim rule. Two devices never share a credential folder or DB.

### Numbered decisions (TO-BE)

1. **One production holder and at most one dev copy.** Keep the production claim
   table and all its owner rules. Grant a separate dev claim only for a trusted
   `dev` row, a capable pairing request, and an incumbent `prd` claim. That is
   the only cross-org exception and never changes the incumbent. A pending dev
   pairing must get an affirmative reply before promoting credentials into the
   copy. A previously admitted copy cannot turn into a normal account after a
   timeout, restart, holder removal, or version mismatch.
2. **Manual text only, explicitly sent from Hub.** A dev copy does not use the
   standard WhatsApp egress listener or inbound runner. No agent replies, hooks,
   flows, reminders, broadcasts, read receipts, typing or available presence, even if
   those settings are enabled. A human with access to the dev gateway can send
   a one-to-one test message using a short-lived, single-use authorization from
   the Hub. No groups, self messages or automated fallback.
3. **No production message duplication.** Do not export any dev-copy messages,
   routing patches, contacts or history to the shared ledger. Hub ingest also
   acknowledges known dev-copy rows without storing them or emitting events.
   Dev manual sends are not Hub ledger writes. A real manual WhatsApp send can
   still appear normally on linked devices through WhatsApp itself.
4. **Inform once, without pressure.** A newly granted copy may create one
   informational, masked notice for the incumbent org. A repeated claim, rename,
   reconnect, copy logout or unlink must not notify production again. Keep
   critical notices for ordinary cross-org refusals unchanged.
5. **Unlink locally.** A copy releases only its own dev claim, keyed by gateway
   and account. No production credentials, claim, channel settings or bindings
   are modified.
6. **Allow one automatic unavailable presence per socket open (coordinator's pick).**
   Keep `markOnlineOnConnect: false`, so Baileys 7.2.0 emits its built-in
   `unavailable` at open, including after QR and on reconnect. Ordinary
   production sockets can already send the same built-in stanza. Do not add any
   other presence call to the copy. The effect on the production device has not
   been qualified. The alternative is a dev-only dependency option to send no
   presence at all. That requires the owner's explicit approval and is not part of
   these drafts. Sources: npm `package/lib/Socket/chats.js:594` and `:1047`,
   `package/lib/Types/Socket.d.ts:135`.
   Ordinary transport acknowledgements, such as `inactive` delivery and linked-device
   echo acknowledgements, still occur inside Baileys. Those are not read
   receipts or app sends (`messages-recv.js:1835`).
   [Exact package](https://registry.npmjs.org/@whiskeysockets/baileys/-/baileys-7.2.0.tgz)

### Delta and proof

The [implementation contract](../specs/199-whatsapp-dev-copy/spec.md) defines
mixed-version handling, claim/release transactions, the signed-in human send
authorization, synthesized inbound/egress checks, and the rollout dependency.
Open draft PRs in Hub and Gateway while this proposal is reviewed. No merge,
deployment, production database access, or live QR is in scope. Validate
claim races and message counts with synthetic PostgreSQL and stub sockets.
