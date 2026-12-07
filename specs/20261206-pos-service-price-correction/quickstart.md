# Verify the design with synthetic records

1. Open the local item 95 standalone HTML. It must work from disk without Hub, a DB, production, or third-party assets.
2. In **Hoy**, remove the S/ 350 booked cart line. Agenda must still show its original appointment pending. Add the alternate service. The new line has no matching booked service in this fixture. The simulation does not submit a sale.
3. In **Propuesta**, select **Mismo precio**. From **Servicios → … → Corregir servicio…**, pick the correct service and confirm the simulation. Compare the original and surviving appointment, line/payment IDs, stock delta and receipt. Repeat via **Usar una cita existente**, check collapsed retired history, and replay the receipt without a second issue.
4. Choose **+S/ 100** or **−S/ 100**. For each, exercise unpaid, paid S/ 200 and paid in full. The higher case shows S/ 450, S/ 250 and S/ 100 due, respectively. The lower case shows S/ 350 due, S/ 150 due and S/ 100 potential excess. Also exercise S/ 400 on the lower case → S/ 50 potential excess. Items unrelated to the service never enter the estimate.
5. In each unequal-price preview, verify that **Confirmar corrección** is unavailable and POS navigation carries no action. Try issued/unknown document, counted stock, insufficient role, stale review and completed versus uncompleted. Check the named blocker and no synthetic write receipt.
6. At 1280 and 390 px, review the Drawer/Picker/POS contexts, use the keyboard and Escape, and confirm no horizontal spill. This is prototype verification, not Hub integration or approval of T018.

Future integration proof on synthetic fixtures must compare unchanged original monetary/fiscal fields, logical movement counts, one active booking on adoption, immutable historic shift, tenant and actor access, stale/replay/concurrent paths, and failure before versus after external acknowledgement. Do not run historical repair scripts.
