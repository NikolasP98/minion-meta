# API contract deltas: spec 133

Only existing endpoints change. Their gates are unchanged.

## `GET /api/pos/accounts/:clientKey`

The response gains one field; everything else is unchanged.

```jsonc
{
  // …existing fields (balance, grants, plans, …)
  "appointments": [
    { "bookingId": "uuid", "productId": "uuid", "startTime": "2026-11-18T22:15:00.000Z", "status": "completed" }
  ]
}
```

- Items are uncharged appointments (data-model.md), at most 20, closest to now first.
- `[]` when the account has no matching appointments. Contact-only accounts can match party-less appointments.

## `GET /api/pos/tickets/:id`

The original response is unchanged unless the caller adds `?appointments`. That opt-in adds the ticket client's uncharged appointments at the top level, in the same shape as the account route. The schedule step matches by product and offers them only for a pending service line (`kind = 'service'`, no `booking_id`, no `plan_id`) on a non-void ticket.

```jsonc
{
  // …existing ticket and lines
  "appointments": [
    { "bookingId": "uuid", "productId": "uuid", "startTime": "…", "status": "accepted" }
  ]
}
```

## `POST /api/pos/tickets/:id/schedule`

Body gains an optional `bookingId` (uuid). When present, the call links the line to that existing appointment instead of booking one.

- `eventTypeId` and `start` become optional in this mode and are ignored.
- Success: `200 { booking, created: false, linked: true }`. No appointment is created and no reservation is opened.
- The appointment must still match the line's client and service when linked.
- When the line's supplies left at the sale (research R6), the appointment is marked (`metadata.issuedAtSale`) and its open reservation is released. A completed appointment gets `metadata.issuedTwice` only if it has its own submitted stock movement.
- Replaying the same `bookingId` on an already-linked line returns the same body (idempotent).

Refusals (existing `PosError` → `handlePosError` mapping):

| code | HTTP | message (es) |
|---|---|---|
| `booking_not_found` | 404 | La cita ya no existe. Agenda una nueva. |
| `booking_other_client` | 409 | Esta cita es de otro cliente. Elige otra o agenda una nueva. |
| `booking_dead` | 409 | Esta cita está cancelada. Agenda una nueva. |
| `booking_already_charged` | 409 | Esta cita ya se cobró en {ticket}. Ábrela desde la agenda para revisar ese cobro. |
| `line_already_scheduled` | 409 | (existing) |

Without `bookingId`, the endpoint keeps today's behaviour, except one change: when the line's supplies left at the sale, the new appointment is marked and no reservation is opened (research R6).

## `GET /api/stock/accruals?source=booking&sourceId=:id`

The response gains `issuedAtSale`: `{ "humanId": "POS-2026-00161" }` for a live stock mark, or `null`. The completion dialog uses the sale number to show "Los insumos ya salieron con la venta POS-…" instead of the recipe rows.

## Completion (`POST /api/scheduling/bookings/:id/complete`, `POST /api/pos/appointments/:id/complete`, status patch to `completed`, assistant `booking-complete`)

Request unchanged. For a marked appointment, completion issues nothing even when `lines` are sent, releases any open reservation, and the response's `entryId` is `null`.

## `POST /api/pos/tickets` (submit)

Request unchanged. Each line with `bookingId` is now validated under a row lock on the appointment.

- The refusals in the table above apply, except "already charged", which applies to `service` lines only.
- A refused sale writes nothing: no ticket, no payment, no stock.
