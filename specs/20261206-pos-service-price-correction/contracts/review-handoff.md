# Appointment-to-POS review contract

This is a behavior contract, not an API or authorization to implement.

1. The user picks a service or eligible explicit replacement in Agenda. The server-owned item 78 preview checks target, link, agreed price, stock, version, locks and permissions.
2. If effective money is unchanged and the other guards pass, item 78 owns review and apply. A verified link-only correction can be no-money even if catalogue prices differ. If the requested substitution changes the agreed price, leave every record unchanged with `price_change_not_allowed`.
3. Show the known before/after amount, paid-to-date, estimated balance or potential excess, stock state and fiscal state. Mark missing figures as unknown and explain the reviewer. Do not offer **Cobrar**, **Reembolsar**, **Abonar a cuenta**, or **Emitir ahora** as part of this preview.
4. **Revisar en POS** opens `/pos/tickets/[id]` for a verified live ticket if permitted. For verified unpaid with no ticket, open the **Vender** review context at `/pos/sell`; do not preload a changed charge or create a cart mutation on arrival. Otherwise give the role and next action without exposing inaccessible references. The existing route is not proof of an adjustment feature.
5. Accepted/issued or not yet verified CPE and reconciled/closed shifts route to Finance. Counted or ambiguous stock needs stock management. Locked accounting periods stay blocked. No preview can grant a write.

Read-only steps may be repeated safely. An eventual authorized write uses a correction key bound to versioned facts and a normalized payload. Same key and payload return the prior result, reuse with different payload refuses, stale versions recompute, and competing operations get one winner. Payment and fiscal provider requests each have a separate idempotency/reference key, and unknown replies are reconciled before retry. These are future acceptance properties, not runtime claims.
