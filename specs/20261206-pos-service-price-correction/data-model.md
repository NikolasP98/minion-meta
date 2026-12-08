# Price review read model

| Fact | Identity and uncertainty rule |
| --- | --- |
| Original and surviving appointment | Stable explicit IDs, org, verified customer/visit, service and start. Same ID in place. Adoption points to an existing eligible replacement and creates nothing. |
| POS reference | One live service line at most, its ticket and currency, identified by ID. Voided, unrelated or competing links never supply a price or authorize adoption. |
| Commercial value | Original agreed amount, target catalog quote, proposed corrected agreement and explicit approval, in minor units. Do not use current catalogue by default for a historical price. An unapproved number is a scenario, not a collectible quote. |
| Payment | Verified allocation to this service, not necessarily the ticket's total paid. Missing or unsettled allocation stays unknown. Remaining = max(corrected value − verified paid, 0). Potential excess = max(verified paid − corrected value, 0). |
| Document | Verified not issued, accepted/issued, pending or failed/unknown. Do not infer status from a blank local field. Store nothing in the preview. |
| Stock | Open reservation, no issue, known active issue (booking or sale), already-correct replacement, counted/cutoff, detached/ambiguous or no recipe. Keep issue IDs distinct from booking IDs. |
| Review | Reasons, capability, lock/window and owning role. Item 78's receipt exists only for successful no-money applies. A future monetary case/receipt would need explicit scope, a versioned preview, stable correction ID and independent recovery references. |

A future correction case distinguishes draft quote, confirmed agreement, pending provider verification, verified payment awaiting reconciliation, and reconciled receipt. Bind both approvals and stock plan to versioned facts, keep original tenders immutable and append a separate reference. Amount, stock and fiscal states change independently and cannot imply each other.

The draft changes no schema. No repricing, refund, credit, stock adjustment or audit write occurs on preview. Do not log customer data from the mock or encode it in route parameters.
