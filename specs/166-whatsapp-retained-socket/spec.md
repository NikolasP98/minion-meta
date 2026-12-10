# Slice 0b: Retain a WhatsApp socket per gateway account

Owner acceptance, 9 Dec 2026: “Build it now and let shutdown take up to 35 s when the network is dead”. This changes the earlier 12-second compatibility limit. Implementation remains a draft PR stacked on gateway #396. No deploy, live account, or merge is authorized.

## As-is

The gateway creates a new socket in `src/web/inbound/monitor.ts`; `src/web/auto-reply/monitor.ts` retries and can tear down a quiet connection. `src/gateway/server-core/server-channels.ts` and `src/gateway/channel-health-monitor.ts` can separately restart a provider. `src/web/session.ts` drains the credential writer before a best-effort transport close. `server-owned-resources.ts` permits 3 s for channel producers, and the CLI forces stop at 12 s. The original offline transport probe against Baileys 7.2.0 and its actual `ws` dependency measured 20 ms cooperative disconnect and 30 s silent close, which cannot fit that budget. The SQLite store and its lease already outlive provider operations.

## Desired behavior

- For each configured WhatsApp account retain one socket and ask Baileys to schedule retries on it. One injected per-number policy makes retry decisions. The generic health restart, provider restart and passive watchdog do not rebuild a WhatsApp socket. Other channels keep their existing restart behavior. QR pairing and one-shot login remain separately managed.
- Preserve claim ownership in gateway core. A discovered competing claim fences the next connection, including a pending retry. Preserve terminal codes 401, 403, 411 and 440, `needsRelink` for 401, forced-logout alerts for 401 and 440, manual stop and account isolation. 515 permits one immediate retry per burst; other retryable drops use configured policy.
- Fence new sends and new auth writes synchronously when the account stops. Request disconnect and destroy via public APIs. Then drain the account's admitted writes for up to 2 s and keep the three drain outcomes. Teardown cannot abandon an admitted write. Healthy shutdown remains fast. The 35 s absolute process ceiling is available only for pending retained WhatsApp shutdown. Other resources keep their existing deadlines.
- A later per-number child can run transport decisions and credential writes with injected dependencies. Gateway core retains the claim, organization scope and outbound queue.

## Proof and release conditions

Use the actual npm lifecycle API and an in-memory transport and virtual clock. Record cooperative timing against the pre-change path, dead network close and credential result, and repeated transport attempts on one socket. Test terminal codes, claim refusal, stop/shutdown during reconnect, admission fences, other channel behavior, and current pairing. Update repository deployment grace periods and list off-repository equivalents without server inspection. Verify focused tests and run both remote full-suite shards at the draft PR head. No local full suite.
