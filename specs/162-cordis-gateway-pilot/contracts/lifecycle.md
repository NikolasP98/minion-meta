# Spec 162 contract

- Keep `flows.db.query`, `flows.db.exec` and `flows.file.write` names, parameters, authorization and ordinary reply envelopes. Bad SQL remains successful RPC with the existing `reply` error text. A withdrawn method returns a failed RPC with `UNAVAILABLE` and a redacted reason.
- The qualified change is `plugins.entries.flows.config.fileWriteDir`. A missing explicit root is rejected; the omitted default can be lazily created on first admitted write if its ancestors pass policy. First set/reset use leaf comparison. The five supported relay fields are live only; removing them uses defaults, never an old registration snapshot. Unknown/malformed leaves and `ledgerPath` retain the existing restart/off modes.
- Admin `plugins.config.get` for `flows` reports serving, refused desired versus active, or unavailable, plus affected method names, not sensitive paths in new fields. Read-side loader calls cannot promote on-disk settings.
- A generation swap leaves Hub WS, fake channel sockets, scheduler and relay service lifecycles intact; no new authentication or restart behavior outside pilot qualification.
