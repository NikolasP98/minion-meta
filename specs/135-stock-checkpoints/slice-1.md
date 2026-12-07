# Stock checkpoints slice 1 delivery contract

Scope: a data-tagged Hub change. The owner said “Yes, after the lifecycle slice 1” and “yes” on Dec 6. The order in the original plan is superseded for these slices. The qualification base is the merged [Hub #819](https://github.com/NikolasP98/minion_hub/pull/819), `d88372527e3a6a6e84730bfda2f85cfa65c1d847`. It changes the appointment mapping, not when payment or treatment permits completion.

## As-is

Hub master handles completion before stock realization and leaves a retryable stock draft when an issue cannot post. A cancel reverses original ledger rows. There is no immutable physical count to separate pre-count and post-count stock events. The [pre-code audit](slice-1-audit.md) identifies failures that would arise from applying the Nov 20 plan literally.

## To-be

- Ship the additive checkpoint schema and the server-only `HUB_STOCK_CHECKPOINT_135_ORG_IDS` list empty by default. No data migration registers a FACES count. An organization not on the list keeps its current posting and booking behavior.
- Interpret an appointment issue using the linked appointment's `start_time`, not the time it is closed. Resolve it at stock posting under the same organization stock gate, including when staff submit a saved draft from Stock. A checkpoint covers one item and one warehouse, inclusive of its counted time. Do not make changes to appointment status, settlement, finance documents, or fiscal emissions.
- Preserve [Hub #810](https://github.com/NikolasP98/minion_hub/pull/810): if a live sale link says the supplies already left, completion issues nothing and the dialog names the sale. A retained stock draft must not override that decision after the link is established.
- Preserve covered positive consumption in the stock intent but do not let the user edit it. A checkpoint row has no quantity input, gauge or reset control. The completion dialog marks items loaded through accruals or through the booking's defaults. A newer preview must not turn a displayed no-deduction promise into a deduction. On conflict, preserve the retryable stock draft and surface the warning.
- Keep a submitted stock movement even when every line is covered. Write skips instead of ledger rows or bin writes for covered legs. Release the covered reservations and realize only what moved. On retry, reuse the same movement. Show the skips and the count on the movement detail.
- A pre-count issue or receipt cancellation cannot move a covered bin. A covered reversal must not leave a standalone value residual. Accept cancelling an all-covered issue without ledger rows when its saved skip proves why the ledger is empty. A locked count's adopted adjustment cannot be cancelled, including while the flag is off.
- Do not protect only the cancel half of an already-eligible paired correction. Use the original movement's physical time on both halves. For a receipt whose quantity is unchanged in a bin, preserve the existing value-correction path. If a covered bin has changes to both quantity and rate on different lines, ask the operator to split them so costing is not silently absorbed. Record covered quantity changes in correction audit data. Existing history, shortage, role and finance admission rules still apply. The general backdated-posting refusal (FR-006) and wider correction eligibility stay in S3.
- Only an actual owner can register the historic FACES count with the one-off command. Preview runs in a read-only transaction. Apply revalidates under the stock gate, refuses drift, adds one locked count with six lines and adopts STE-2026-00694. It does not post a new adjustment or write stock quantities. The source entry UUID, organization UUID and acting owner profile UUID are explicit inputs. Run the command a second time and require `already_registered`. Do not turn on the flag as part of registration or release.

## Delta and proof

| Before | After | Proof required |
|---|---|---|
| Old booking is issued today | A covered bin at the exact cutoff records a skip. A later or uncovered bin still issues. | Embedded PostgreSQL through booking accruals and the normal stock writer, including retries and the flag-off control. |
| An all-covered payload is indistinguishable from no consumption | It posts an auditable movement with no ledger or bin writes. | Assert stable movement ID and zero ledger quantity effects before and after retry. |
| A failed booking issue can later be posted from Stock | Posting the saved issue resolves the same booking date and settles its reservations. | Simulate shortage, restock fixture, submit the retained draft via the stock service. |
| The appointment is charged by a sale that already wrote stock | The sale remains authoritative even when a count covers an item and a stock draft predated the sale link. | Embedded PostgreSQL exercises normal completion and manual retry. Mounted test proves the dialog prefers the sale explanation. |
| Cancelling an old issue returns all supplies | Only uncovered stock returns; covered reversal and its residual are absorbed. | Execute both ledger paths on embedded PostgreSQL; exercise the existing POS-void and correction callers. |
| Staff edit all completion quantities | Covered items have a localized note instead of quantity controls. | Mounted test with a default-only item, and Storybook with identical viewports and trusted keyboard events. |
| Historical count exists only as an adjustment | Authorized operator adopts it after verifying deltas; repeat does not write. | Synthetic six-item fixture and migration constraint tests. Live reconciliation is an owner release step and is not part of this task. |

## Rollout boundaries

No production database access or changes, no SUNAT, no lifecycle/payment change, no count-entry UI, no count reminders and no new record-lock policy. Registered checkpoints and skipped-stock records are immutable. Do not treat removing the flag as undoing an already absorbed movement. Document the identity of any approved org and verify its historical count and later adjustments before turning it on. The operational rollback of an activated tenant and the remaining correction cases are tracked in [the follow-up proposal](../../proposals/2026-12-06-stock-checkpoint-activation-followups.md).
