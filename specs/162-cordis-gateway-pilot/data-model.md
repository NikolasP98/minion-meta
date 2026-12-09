# Spec 162 runtime state

| Entity | Owner and invariant |
| --- | --- |
| Pilot flag | Startup bool `MINION_FLOWS_LIFECYCLE_PILOT`, defaults off. Off leaves current registration and reload behavior. |
| Generation | Process-owned immutable settings with resolved file root, three method targets and an owned-handle collection plus provenance receipts. Cache/module copies do not own it. |
| Owned DB handle | A non-ledger `DatabaseSync` plus the proof of the canonical file it was opened for. Close before publishing a replacement. The core message ledger is borrowed, not in this collection. |
| Desired and active | Config stores desired values on disk as today. Active generation stays in memory. Accepted changes replace it; rejected changes retain it. Do not persist a second authority. |
| Unavailable | Refused root on boot disables only `flows.file.write`; a corrected apply restores it. Uncertain owned-handle cleanup disables all three until a valid restart. Expose affected methods and redacted reason to the existing admin config read. |
| Boot ledger hooks | Core-owned closures kept once across rebuilding the global hook runner. Do not re-run ledger start/stop at rebuild. |
