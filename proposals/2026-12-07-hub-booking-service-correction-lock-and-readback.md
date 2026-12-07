---
id: 2026-12-07-hub-booking-service-correction-lock-and-readback
title: Qualify appointment service correction readback and owner unlock
status: draft
created: 2026-12-07
updated: 2026-12-07
repos: [minion_hub]
tags: [data, ui]
effort: S
source: 149-booking-service-correction
---

# Qualify appointment service correction readback and owner unlock

**AS-IS.** [Spec 149](../specs/149-booking-service-correction/spec.md) and [Hub #828](https://github.com/NikolasP98/minion_hub/pull/828) refuse a locked appointment at the record-lock decision in the correction service. The supported stock-receipt unlock is not an appointment unlock. Database and widget fixtures verify different sides of the operation without proving the connected visit, pending sale and stock readback in a full QA stack.

**TO-BE.** Verify the surviving booking, exact sale link, stock facet and collapsed retired row from a local QA fixture after both correction modes. If Home later approves a booking-specific owner unlock, scope it to one appointment and one transaction. Preserve the closed-period refusal and existing stock receipt rules.

**DELTA.** Add the connected readback and lifecycle on/off cases using synthetic data. For any separately approved unlock, qualify owner, non-owner, wrong-appointment, retry, expiry and locked-month behavior before enabling it. This proposal does not widen item 78 to item 95 money changes or authorize production actions.
