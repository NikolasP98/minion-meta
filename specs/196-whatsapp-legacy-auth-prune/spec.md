---
status: approved
verdict: owner-directed
---
# Remove retired WhatsApp auth files after SQLite proves itself

## AS-IS

Gateway #396 publishes an account-scoped SQLite store, then leaves the copied files in the same account directory (`minion/src/web/sqlite-auth-state.ts:70`). The default legacy path can also hold non-WhatsApp files (`minion/src/channels/whatsapp/accounts.ts:97`). A transient reconnect and an operator stop both close through the auth drain (`minion/src/web/inbound/monitor.ts:920`).

## TO-BE

Remove only the retired account's legacy auth files and their owned backups after a real gateway provider open from SQLite, an explicit stop or shutdown that flushed, a second live connection in a different process, a SQLite integrity check, and verified original identity. Persist evidence per migration and account. File fallback and pending/QR stores cannot qualify. Keep the directory holding active SQLite and unrelated files. Publish a durable do-not-fallback marker before any deletion so an interrupted prune can resume without offering an incomplete file store. Expose completion and log a redacted terminal decision.

## Delta and checks

- Missing each gate, unsuccessful drain, different identity, fallback, and pending/aliased slots cannot remove files.
- On success, only the manifest recorded during the verified migration is removed. Remaining files after interruption are checked before resuming. Once removed, later connections do not repeat cleanup.
- Two separate accounts prove, stop and prune independently. Verify current SQLite writes still work and an explicit export reopens with the file adapter after a prune.

The owner's 9 Dec acceptance criteria approve this scoped amendment to the existing draft #396. Its existing stack and human merge gate remain. This amendment does not touch the retained socket or authorize a central copy of credentials. A separate proposal and a second implementation PR are not needed for this amendment; the verification and manual review stay on #396.
