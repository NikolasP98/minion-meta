# Tasks: Each person's chats are their own

Spec: [spec.md](./spec.md) · Plan: [plan.md](./plan.md) (pass 5). `[OWNER]` marks a human gate.

## Pass 3 draft baseline (historical evidence, not pass-4 completion)

- [x] T101–T104 Hub #678 draft: stored assistant id in the token and named tests. No Hub assignment-update sender was found.
- [x] T201–T204 Hub #679 draft: owner-scoped stored chat routes, existing platform-admin exception, translated `FORBIDDEN` and named tests.
- [x] T301–T305 Gateway #380 draft: session ownership, request gate, list filter and method classification tests.
- [x] T401–T404 Gateway #381 draft: owner-scoped broadcasts, scoped targets and event inventory tests.
- [x] T504 Record deferred behavior and known gaps in the [launch-blocker ledger](../../proposals/2026-11-15-chat-privacy-followups.md).

## Passes 4–5: organization admin reads, including legacy chats

- [x] T601 Record the owner decision dated 2026-12-06. A member sees their own chats. All same-org admins may read the organization’s chats, including old shared-agent chats. Do not implement chat-read logging.
- [ ] T602 Resolve the spec 045 I4 integration and prove the available tenant/ownership mapping, including wrong audience, unscoped agents and explicit assignments. Plan any needed migration/backfill before implementation.
- [ ] T603 Rebase Hub #678 onto `master`; carry trusted org-scoped read authority from canonical membership without granting gateway admin. Test target org, target gateway, downgrade, removal and existing JWT behavior (D7, D9).
- [ ] T604 Rebase Hub #679 on updated #678; apply same-org admin reads across history, list, messages and stored group runs. Test owner, other member, same-org admin, foreign-org admin, mutation denial and no read-audit writes (D8).
- [ ] T605 Rebase Gateway #380 onto `DEV`; validate authority and the audience at connect and refresh. Distinguish read and write gates and filter sessions before reading transcript text. Test mixed preview keys, unknown/cross-org sessions and preserved platform/machine behavior (D1–D3, D5, D6, D9).
- [ ] T606 Rebase Gateway #381 on updated #380. Apply the same read scope to broadcast and targeted chat events. Test missing scope, affected personas and recipient preservation (D4–D6).
- [ ] T607 Re-run scoped gates and capture exact heads and CI for all four drafts. None should be marked ready for merge on pass-3 evidence.

- [ ] T608 Implement and prove a dry-run-first historical attribution import and rollback. Inventory active and archived traces, test old personal/shared, conflicting and mixed cases, and record coverage before calling this complete.

## Close-out

- [ ] T501 [OWNER] Approve the security spec, including the remaining consequences of limiting members to personal assistants and the resolution of any mixed or unattributed legacy records.
- [ ] T502 Run SC-003 and SC-004 on a local/dev user-token gateway, using two organizations and the admin/member matrix. Record results and resolve launch blockers in the ledger.
- [ ] T503 [OWNER] Merge and deploy the slices in dependency order. Only then proceed with spec 045 cutover after its user-token and shared-token checks.

## Pull requests

[Hub #678](https://github.com/NikolasP98/minion_hub/pull/678), [Hub #679](https://github.com/NikolasP98/minion_hub/pull/679), [Gateway #380](https://github.com/NikolasP98/minion-ai/pull/380) and [Gateway #381](https://github.com/NikolasP98/minion-ai/pull/381). All draft.
