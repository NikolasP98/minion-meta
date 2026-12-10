# Tasks: WhatsApp chat as the WhatsApp plugin

**Inputs** [Spec 168](spec.md) · [plan](plan.md). One checkbox is one reviewable commit with its test. Paths are relative to `minion_hub/` unless marked `gw:`. Run focused Vitest only; never the full suite with an app `.env` present.

## S1 · WhatsApp page (FR-01, FR-03, FR-05, FR-06, FR-08, FR-09, FR-13)

- [ ] T001 `src/lib/modules/whatsapp/facts.ts` (prefix `/whatsapp`, toggle `whatsapp`, default off), `availability.ts` entry, and the facts default honoured by `isModuleEnabled`/route guard/`can`. Test: absent row off for `whatsapp`, on for every other module.
- [ ] T002 Account-scoped list and thread reads: add `accountIds` to `listRecentConversations`/`listThreadMessages` and key by account (`messages.service.ts:393-399`). A server helper returns the current channel's gateway WhatsApp accounts (`resolveOrgChannelTarget` + `listChannels`). Test: DEV and PRD each see only their accounts; two accounts with one peer stay separate.
- [ ] T003 `POST /api/whatsapp/send` through one send service with a required account, plus the `/api/whatsapp` RBAC map entry and route contract. Test: 403 for a foreign account, 409 for none or ambiguous, a ledger row with the account.
- [ ] T004 `(app)/whatsapp/+page.svelte`: list pane, `WhatsAppConversation.svelte`, account line, message machine and list machine on `watchMessageChanges`. Nav item, localized text, “no gateway” hint. Mounted test with fake hints, timeouts and scope change.

## S2 · Shared component in CRM and Home (FR-02, FR-04, FR-06)

- [ ] T005 Replace the thread and composer in `ContactChat.svelte` and `OmnichatDock.svelte` with `WhatsAppConversation.svelte`; one send client. The account picker appears for a contact reachable from several accounts. Existing dock and CRM tests stay green.

## S3 · Slots, after #838 (FR-10)

- [ ] T006 Extend `ModuleSlotId`/`ModuleContributionId`, per-slot props, slot `crm.contact.messages` on CRM facts, Home facts with `home.dock.thread`, renderer map entries. Module off keeps the direct mount. Slot-facts and mounted tests with the module on and off.

## S4 · New chat (FR-06, FR-07)

- [ ] T007 New chat on the WhatsApp page: number input with validation and a visible “from” picker. Server accepts only an account of the current gateway. Tests as in the spec.

## S5 · Never `default` (FR-07)

- [ ] T008 `crm-send.service.ts` resolves 0, 1 or 2+ accounts; never omits `accountId`; door follow-up skips with “no account”. Tests on both paths and `doors-followup.service.ts`.

## S6 · Gateway typed send (FR-11)

- [ ] T009 `gw:extensions/whatsapp`: `whatsapp.chat.send` with a schema, `accountOrgs` check, idempotency key and one listener lookup. Hub send service switches to it when the gateway advertises it, and falls back to `channels.send` with a named account. Focused gateway tests plus a Hub contract test.

## S7 · Connections per plan (FR-12)

- [ ] T010 Export `lookupPlan`; count primary claims of the gateway's organisation in the `claim` action; refuse new numbers at the limit with `reason: 'plan_limit'`. Repeat claims, renames and dev copies are exempt. Lookup failure allows. Route tests.
- [ ] T011 Settings → Communications: “N of M used” and **Add account** disabled at the limit, from a read-only endpoint. UI test.
