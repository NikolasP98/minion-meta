---
id: 2026-12-02-whatsapp-stop-unrequested-relinks
title: "WhatsApp: stop relinks the user did not ask for"
status: approved
created: 2026-12-02
updated: 2026-12-04
repos: [minion, minion_hub]
tags: [data, logic]
value: 9
effort: M
source: erp-voice-note-2026-12-02
---

# WhatsApp: stop relinks the user did not ask for

## Owner decisions (4 Dec 2026)

- **Go:** "Merge and start slices 1 and 4." S1 ships first, then S4 on top of it. S2, S3
  and S5 wait.
- **Question 1, +51 90…738:** it stays with the **faces** gateway. The default gateway must
  not start it. The claim is set for faces by an operator step before the S1 gateway
  image is deployed, so the result does not depend on which gateway restarts first (see
  S1, "Existing duplicate").
- **Question 3, the S4 alert:** it goes to **both** the hub inbox and a WhatsApp message to
  the owner.
- **Question 2** (a relink that scans a different number) is still open. It belongs to S5.

Owner (voice note, 2 Dec 2026): "I feel like I'm constantly getting disconnected from WhatsApp.
And either I have to reconnect or the reconnection logic is stupid... it should have some kind of
memory to understand the difference between linking a brand new device versus relinking... if you
manually disconnect, then you would be deleting the data. There has to be a way to track that
state."

The client's front desk answers patients on this channel. Every relink the user did not ask for
means the front desk is offline until someone scans a QR code.

Evidence: gateway `origin/DEV` @ `590b65e86f0`, hub `origin/master` @ `a2200c4b4`, read only, plus
one read-only production check (below). Gateway paths are relative to `minion/`, hub paths to
`minion_hub/`. Phone numbers are shortened because this repository is public.

## Problem (AS-IS)

**There is no token to refresh.** A linked WhatsApp device keeps long-lived keys in `creds.json`.
Nothing expires on a timer, so "the heartbeat does not refresh the token" is not the cause.

### What production shows (6–19 Nov 2026)

A read-only check on the server, 2 Dec. Logs were readable only for 6–19 Nov.

- Two gateways run: `minion_gateway-default` and `minion_gateway-faces`. Each mounts only its own
  state volume (`deploy/swarm/stack.yml:41-45,137-141`).
- **+51 90…738 is linked in both gateways**, as two separate devices (`me.id` device `:11` in
  default, `:12` in faces). Each sits in a folder named after the number.
- Every disconnect found was a 401: "session logged out — not auto-restarting; re-link required".
  There were no 440 lines and no reconnect lines.

| Gateway | Number | Logged out (Nov) |
|---|---|---|
| default | +51 90…738 | 6, 10, 13, 16 |
| faces | +51 90…738 | 11, 13, 16 |
| faces | +51 99…833 (Faces Sculptors, per the June gateway spec) | 6, 9, 13, 16 |

- On 13 and 16 Nov, +51 90…738 was logged out in both gateways within about 3 minutes.
- On 6, 13 and 16 Nov, +51 99…833 was logged out in the same minute.

**What this proves and what it does not.**

- The duplicate is proven: one number is linked in two gateway processes, and nothing prevents
  that.
- That the duplicate *causes* the logouts is **not proven**. WhatsApp allows several linked
  devices per number. The two devices have their own keys. I found no code path where one
  gateway's files, keys or account ids touch the other's session.
- The two gateways do share downstream effects. Both mirror the same chats to the hub. If both
  have an agent bound to the number, both may answer the same message; that is not verified.
- +51 99…833 is not duplicated, yet it was logged out four times in 10 days. Three of those times
  fell in the same minute as the other number. One event hitting a whole gateway, or both at once,
  fits the data better than two devices fighting. Candidates, none proven:
  - a restart of both services, which cuts off a credential write (see gap 2 below);
  - an action on the phone itself.

  Slice S4 logs what tells them apart.

### What each disconnect does today

| Close | What the gateway does | Evidence |
|---|---|---|
| 401 "logged out" | Stops. Keeps the credentials on disk. Sets `needsRelink: true`; neither restart loop touches the account again. Only a new QR scan helps. | `src/web/auto-reply/monitor.ts:416`, `src/gateway/server-core/server-channels.ts:364`, `src/gateway/channel-health-monitor.ts:104` |
| 440 "replaced" | Same as any other code below. No special handling. | `src/web/auto-reply/monitor.ts:424-463` |
| Any other code (408, 428, 500, 503, 515, watchdog 499) | Retries with backoff from 2 s to 30 s, 12 attempts, then stops. The health monitor checks every 5 minutes and restarts at most 3 times an hour. | `src/web/reconnect.ts:12-18`, `src/gateway/channel-health-monitor.ts:7-10` |

Each close writes a log line and an agent system event ("WhatsApp gateway disconnected (status
N)", `src/web/auto-reply/monitor.ts:412`). No person is told the cause.

The hub ignores `needsRelink`. After a 401 the credentials stay on disk, so the account still
counts as linked, with a `lastError`, and `deriveChannelDisplayState` shows **Error**
(`src/lib/utils/channel-display-state.ts:42-45`).

### Gaps in the code

1. **Nothing stops one number from being linked twice.** This applies within one gateway and
   across the two. One gateway cannot read the other's volume, so a check at start inside one
   process cannot see the production duplicate.
2. **The credential save can be cut off.** Each `creds.update` is queued, with a `creds.json.bak`
   copy (`src/web/session.ts:43-93,157`). Closing the socket does not wait for the queue
   (`src/web/inbound/monitor.ts:903`), and the process force-exits after 12 s
   (`GATEWAY_PROCESS_SHUTDOWN_TIMEOUT_MS`). Baileys writes the signal-key files directly, with no
   backup copy.
3. **The wrong-number check misses non-phone slots.** The status carries `self`,
   `expectedIdentity` and `identityMismatch` (`extensions/whatsapp/src/channel.ts:454-475`), but no
   code writes `expectedE164`. The expected number therefore comes only from a phone-shaped account
   id (`extensions/whatsapp/src/identity.ts:40-48`). A legacy slot such as `default` is never
   checked, and the check only warns.
4. **No memory of "new device" vs "relink".**
   - "Re-authenticate" in the hub starts pairing on the account. `prepareForRelink` deletes the
     whole credential folder before the QR is shown (`extensions/whatsapp/index.ts:158-169`). If
     nobody scans, the account is left unlinked.
   - After the scan, `rekeyWhatsAppAccountConfig` moves the account's settings to whatever number
     was scanned (`extensions/whatsapp/src/pairing.ts:158-194`). It does not check that the number
     matches the old one, and it does not update `bindings` that name the old account id.
   - Pairing a number that already has an account in the same gateway merges into that account.
     That part already behaves as a relink.
   - "Remove account" in the hub logs out and then deletes the account's config
     (`src/lib/components/channels/ChannelCard.svelte:370-395`). That is the deliberate disconnect
     the owner describes, and it already exists.

Fixed since June, kept as they are: pairing uses its own `pairing-<uuid>` slot and never
overwrites `default` (gateway `a6d2c7dcc04`). The hub shows not-linked instead of Error for an
account with no credentials.

## Fix (TO-BE)

Five slices. Each ships and deploys on its own; S1 needs nothing else. S1 removes the proven
duplicate, but it may not stop the front-desk logouts. S4 is what explains them, so S1 and S4
should ship first.

### S1: one number, one claim, across gateways (hub DB, gateway, hub label)

The hub database holds one **claim** per WhatsApp number: number, gateway (`servers` row),
account id, and claim time. The number is the primary key, so two claims for one number cannot
both succeed. The gateway asks the hub for the claim over the client it already uses to pull
channel config (`hydrateChannels`, `src/gateway/channel-mirror.ts`).

The gateway claims the number at two moments:

- **Pairing, after the scan and before the rekey.** When another account holds the claim, the
  gateway logs the new device out through Baileys, which removes it from the phone's Linked
  devices. It then deletes the temporary slot and fails the pairing with "This number is already
  linked on <gateway> / <account>. Remove it there first."
- **Account start.** When another account holds the claim, the gateway does not start this
  account. It reports `duplicateOf: <gateway>/<account>`, and the hub card shows "Same number as
  <gateway> / <account>, not started". Nothing is deleted.

Two more rules:

- **Release:** "Remove account" releases the claim.
- **Hub unreachable:** the gateway starts the account anyway, logs the failed claim, and retries
  on the next health check. A down hub must not take the front desk offline.

**Existing duplicate.** For the production pair, an operator writes the claim for the faces
gateway before the S1 gateway image is deployed: one `insert` into the claims table, run on the
server, naming the faces gateway row and its account id for +51 90…738. It is not a committed
seed migration, because this repository and the hub repository are public and the full number
would be published. Without that row, the first gateway to restart wins.

### S2: wait for the credential save before closing

Export `flushCreds()` from `src/web/session.ts`; it returns the current `credsSaveQueue`. In the
listener's `close` (`src/web/inbound/monitor.ts:865`), await it before `sock.ws?.close()`, capped
at 2 s, so that a stuck disk cannot eat the 12 s shutdown budget. A timeout is logged, not thrown.
After a clean flush, write the time of the flush next to `creds.json`, for S4.

### S3: every linked slot knows its number

The proposed change 3 ("write `expectedE164` at pairing") adds little on its own. Pairing already
renames the account to the phone number, and a phone-shaped id is already checked. The gap is the
older non-phone slots. S3 therefore does two things:

- It writes `expectedE164` in `rekeyWhatsAppAccountConfig` and in the CLI login
  (`minion channels login`), which does not rename the account.
- It writes it once at start for a linked slot that has none, from the slot's current `me.id`.
  This is trust on first use, so a slot that is already wrong stays wrong until a person relinks
  it.

### S4: every 401 reaches a person, with what explains it

When the socket closes with 401 or 440, raise one alert per account and code, at most one an hour.
Log the same record with these fields:

- account, number and device suffix (`:11`);
- the close payload Baileys passes in `lastDisconnect`, including WhatsApp's stream error, which
  should name the reason (I believe it distinguishes a removed device from a conflict; not
  verified);
- process uptime and image id, which show whether the close followed a restart;
- the S2 flush time from the last shutdown, and whether that flush timed out;
- the other accounts in this gateway that closed with 401 in the same minute.

The hub reads `needsRelink` and shows **Needs relink** instead of Error.

### S5: link state with memory

The gateway keeps one link state per account. The hub shows one label per state:

| State | Meaning | Hub shows | Data kept? |
|---|---|---|---|
| `linked` | Credentials present and connected | Live | Yes |
| `reconnecting` | A temporary close; retrying | Reconnecting (attempt n) | Yes |
| `replaced` | 440: another connection took the session | Another connection is using this number | Yes |
| `needs-relink` | 401: WhatsApp ended the session | Needs relink: scan a QR (cause, time) | Yes, settings and history. The dead credentials stay until the relink starts. |
| `duplicate` | S1: another account holds the claim | Same number as <gateway> / <account>, not started | Yes |
| `relinking` | A QR flow for an existing account | Waiting for scan | Old credentials moved aside, not deleted |
| `new-device` | A QR flow from "Add account" | Waiting for scan | Nothing exists yet |
| `removed` | A deliberate "Remove account" | (gone) | Credentials and config deleted, claim released |

Transitions that change behavior:

- **Relink starts:** `prepareForRelink` moves the credential folder to `<authDir>.prev` instead of
  deleting it.
- **Relink, same number scanned:** keep the account id, settings, bindings and history; delete
  `.prev`.
- **Relink, different number scanned:** leave the old account as it was. Add the new number as a
  new account, through S1's claim and the existing rekey path. The old account's settings are not
  moved without a person confirming it.
- **QR times out:** restore `.prev`, so an abandoned relink costs nothing.
- **Remove account:** unchanged, plus the claim release. This is the only path that deletes data.

### Worked example: the front-desk number drops at 10:00

**Today.**

1. At 10:00 the faces gateway logs out +51 99…833 with a 401. In the same minute it logs out
   +51 90…738, which is also linked in the default gateway.
2. The hub shows a red **Error**. Nobody is told why.
3. A staff member presses Re-authenticate, which deletes the credentials at once. Nobody scans
   before the QR expires, so the account is now unlinked.
4. At 11:30 the owner scans with the phone at hand. It holds a different number, so the front-desk
   settings move to that number.
5. The agent bindings still point at the old id, so the front-desk agent stops answering, and
   nothing says so.

**After.**

- S1 has already kept +51 90…738 to one gateway.
- At 10:00 the owner gets one alert, for example: "front desk +51 99…833: logged out (401) at 10:00, 2 minutes
  after a restart; last shutdown flush timed out; 1 other account logged out in the same minute."
  That record points at the cause.
- The hub card says **Needs relink**.
- Re-authenticate moves the old credentials aside. When nobody scans, they come back.
- Scanning with the front-desk phone keeps every setting and binding.
- Scanning with a different phone adds a new account and leaves the front desk untouched.

## Proof

| Slice | Test |
|---|---|
| S1 | Gateway vitest: two gateway instances, each with its own temporary state folder, share one in-memory claim store. Each holds an account whose `creds.json` has the same number (device `:11` and `:12`). Exactly one socket opens; the other account reports `duplicateOf` and its folder is untouched. Pairing the same number on the second instance calls logout on the new socket, removes the temporary slot and fails with the holder's name. With the claim store unreachable, both start and the failure is logged. Hub test: two concurrent claims for one number, one succeeds. Hub vitest: the card shows the duplicate label. |
| S2 | Gateway vitest: queue a slow `saveCreds`, call `close`, and assert that the write finished before `ws.close` was called. A write that never resolves releases `close` after the 2 s cap and logs the timeout. |
| S3 | Gateway vitest: a `default` slot with linked creds and no `expectedE164` gets it pinned once at start. A later change of `me.id` sets `identityMismatch`. Rekey and CLI login write the number. |
| S4 | Gateway vitest: a 401 close and a 440 close each raise one alert carrying every field above; a second 401 within the hour raises none. Hub vitest: `needsRelink` shows Needs relink, not Error. |
| S5 | Gateway vitest for each transition in the S5 table, using a stubbed login. Same number: settings and bindings kept, `.prev` deleted. Different number: old account unchanged, new account added. Timeout: `.prev` restored byte for byte. Remove: folder and config deleted, claim released. A real QR relink on a test number, on a non-production gateway, before S5 is called ready. |

Every slice runs only the gateway's CI-safe tests (`pnpm vitest run test/ci/`) plus the touched
test files, never the full suite.

## Not covered

- **Production logs after 19 Nov.** They could not be read: `docker service logs` hung. Restart
  and deploy times for 6–16 Nov were not compared with the logouts either.
- **The cause of the same-minute logouts.** Unproven; S4 exists to find it.
- **Baileys signal-key files have no backup copy.** S2 waits only for `creds.json`. Key writes go
  through `makeCacheableSignalKeyStore` and are not queued by us.
- **Pausing auto-reply on a wrong number** (June spec P3,
  `specs/2026-06-04-channel-accounts-no-default-and-self-heal.md` in the gateway repo). S3 widens
  detection only.
- **WhatsApp unlinking a device on its own** after the phone has been offline for a long time. I
  believe this is about 14 days, but I have not confirmed it.
- **Old linked devices left on the phone.** Deleting the credential folder does not tell WhatsApp
  the device is gone, so each relink may leave an old entry under Linked devices. Not verified.
- **The self-healing reconciler** designed in June. It is still not built and is not needed for
  S1 to S5.

## Questions for the owner

1. **+51 90…738 is linked on both gateways today.** Which one keeps it? The other one stops
   when S1 ships.
2. **A relink that scans a different number:** should the hub ask "move this account's settings
   to the new number?", or always keep them on the old account? This proposal assumes it keeps
   them.
3. **The S4 alert:** where should it go? The options are the hub inbox, Telegram, or the WhatsApp
   number of another account.

Answers to 1 and 3 are recorded under "Owner decisions" at the top. Question 2 is open.

## Open items from S1 and S4 (handoff ledger, 4 Dec 2026)

Each item below is also a `TODO(handoff)` or a "Not covered" line in the PR named.

S1 (gateway NikolasP98/minion-ai#386, hub NikolasP98/minion_hub#769):

- **A blocked account stays down.** The account that lost the claim does not start again on its
  own, even after the holder releases the number. Someone has to start it from the hub, reload
  config or restart the gateway. (`TODO(handoff)` in
  `extensions/whatsapp/src/number-claim-gate.ts`.)
- **Cross-org claims.** The first gateway in any org to claim a number holds it, because the
  hub cannot verify a number before pairing. An operator can delete the row. The claim route also
  answers "is this number held somewhere" (yes or no, never by whom across orgs). It is limited to
  30 calls a minute per gateway.
- **The existing duplicate is fixed by an operator step, not a migration.** One `insert` into
  `whatsapp_number_claims` gives the claim on the number ending 738 to `faces` before the S1
  gateway image is deployed. The repositories are public, so the full number is not committed.
- **CLI logout keeps the claim.** A standalone `minion channels logout` runs outside the gateway,
  where the hub client is not set up, so the release fails and the claim stays until an operator
  deletes it (`TODO(handoff)` in `extensions/whatsapp/src/channel.ts`).
- **Refused pairing.** When the claim refuses a fresh pairing, the gateway logs the new device out
  (`unlinkRefusedDevice`). If that fails within 20 s, the phone may keep a ghost "Linked devices"
  entry. The folder is deleted either way.

S4 (gateway NikolasP98/minion-ai#387, hub NikolasP98/minion_hub#772):

- **A number that never paired is not covered.** It never closes with 401 or 440, so it raises no
  alert. This is how appointment reminders failed on 25 Nov (`/api/scheduling/reminders/tick` has
  been paused since then). A separate slice should alert when an account that sends reminders
  has never linked.
- **The WhatsApp leg depends on `update.notify`.** It is sent only when that config lists a
  WhatsApp recipient and another connected account in the same org can send. Whether production
  sets it was not checked. Without it, only the inbox leg is sent.
- **The inbox row is not resolved on relink.** The owner dismisses it.
- **Shutdown-flush diagnostics wait for S2.** S4 as specified above also reports the last
  shutdown-flush time and whether it timed out. Those values come from S2, which was not started.
  Until S2 ships, the alert reports the `creds.json` and `creds.json.bak` modification times in
  their place, and S4's proof covers only the fields it sends.
