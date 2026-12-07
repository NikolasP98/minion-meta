---
id: 2026-12-06-hub-org-gateway-routing
title: Route Hub server calls to the organization's gateway
status: draft
created: 2026-12-06
updated: 2026-12-06
repos: [minion_hub]
tags: [security, logic, test]
---

# Route Hub server calls to the organization's gateway

## As is

Scheduling → Reminders in FACES showed accounts from the system gateway, including
the number ending 663. The owner reported that the FACES gateway instead hosts
the numbers ending 526, 738 and 833. Reminders are off with 526 still selected
and unlinked. The Hub's catalog and reminder egress call the system-only
`gatewayCall`. The existing user-aware wrapper can also fall back to the system
gateway when the organization has no assigned gateway. The catalog currently
treats an account with no `orgIds` as visible to every organization.

## To be

Reminders read and send through the organization's production gateway, including
from a worker with no browser request or user profile. Never use the system
gateway as a fallback and never let the gateway choose a default reminder sender.
Show only positively tagged accounts, and explain that untagged accounts are
hidden without exposing their identities. An unavailable or untagged saved
sender must not be replaced automatically. Keep the current settings and test
list unchanged.

## Delta and acceptance

- Reuse the organization/channel lease for a strict RPC path. Use it for the
  CRM catalog and sends, reminder egress, organization notifications, plugin
  toggles, Group Chat turns, and Notes transcription. Plugin toggles persist to
  the same gateway row they call.
- Require the configured reminder sender to be tagged to the organization, and
  check its eligibility and send on the same gateway target. Record a failed
  delivery with a useful reason if there is no eligible gateway or sender.
  Keep the existing test-recipient gate and inbound ingest routing.
- Verify a no-request send, a missing gateway row, an untagged sender, a
  different organization's account, and the actual Reminders loader. The
  Reminders page must show a tag guidance notice even when some valid accounts
  are present.
- On FACES, the tag for PANIK (738) is a separate owner-approved config change.
  In `channels.accountOrgs.whatsapp`, use the exact `channels.status` account ID
  as the key and the FACES organization UUID in the value array. For an E.164
  account key, retain the leading `+` followed by all 11 digits. If the gateway
  enumerates a digits-only alias for the same account, tag that exact key too.
  Do not create an alias merely because another tag entry uses that form.

## Not covered

- Gateway self-update status, check and run are platform operations.
- OTP send and Telegram claim arm/poll bind profile-wide identities.
- The scheduled finance sync alert has a centrally configured destination.
- Brain-agent config read/patch and agent create/delete address legacy bindings
  that do not record a gateway. Inventory and migrate them before changing targets.
- All-org channel backfill, gateway config reconcile read/patch, and WhatsApp
  registration read/patch are gateway-instance maintenance. Audit their targeting
  separately rather than using an active organization's lease.
- No gateway config changes, reply-policy cutover, reminder enablement, sender
  replacement, or live sends. The owner approved the two Hub fixes. A full spec
  cycle is bypassed for this incident fix, with independent Hub PR review and
  human merge still required.
