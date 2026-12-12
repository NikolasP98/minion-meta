---
id: 2026-12-08-google-oauth-denial-tranche
title: Ship identity-only Google sign-in with Workspace paused
stage: spec
status: draft
verdict: pending
pass: 2
created: 2026-12-08
updated: 2026-12-08
repos: [minion-meta, minion_hub, minion_site, minion]
type: fix
tags: [security, data]
---

# Ship identity-only Google sign-in with Workspace paused

## 0. Product

Users keep Minion sign-in and ordinary activity without encountering unverified Google Workspace consent. Existing grants and records remain stored but do not admit managed work.

## AS-IS

Hub login and Google identity link, and Site login and registration, request offline Google Gmail and Calendar consent. GoTrue callbacks may mirror provider refresh credentials. Hub's Gmail channel can start the same OAuth, probe grants, and retrieve Gmail-specific stored results. Gateway's managed tool, credential broker and feed consume existing grants. The separately credentialed Gmail watcher can continue without the Hub broker. Home has two dedicated Google arrays and a separate general observation stream.

The earlier, full Calendar re-enable candidate failed independent review on F1–F8. Its signed heads, bundles and verdict remain frozen. The original denial slice was compared with verified release branch parents and is preserved separately. This revision is built directly on the current policy PR bases (Meta `dev`, Hub `master`, Site `dev`, Gateway `DEV`), not on the earlier Calendar candidate or on the prior frozen denial commits.

## TO-BE

| Boundary | Rule |
| --- | --- |
| Ordinary sign-in, signup, linking | Request only `openid email profile` with no offline, forced consent or incremental Workspace scopes. Keep account links, identity callbacks, password and other providers. Don't mirror provider tokens at GoTrue callbacks. Protect Site's legacy Better Auth Google consent and credential-return paths without changing other providers. |
| Runtime | `GOOGLE_CALENDAR_ENABLED` and `GOOGLE_GMAIL_ENABLED` are independent, strict booleans defaulting to false. Each requires a separately supported, verified implementation. Both runtime entries are unavailable in this build. There is no env-only override, provider proof claim or path to live enablement. |
| Hub UI | Hide Gmail channel listing and both dedicated Home sections when unavailable. Reject Gmail direct entry even from old links. Strip both dedicated arrays from saved and fresh Home data while paused. Preserve unrelated observations and native scheduling. |
| Hub service APIs | Deny the legacy mixed credential broker, Gmail-specific user settings/ledger reads/writes and legacy grant mirroring before work. Baseline retention remains a separate preexisting policy. Generic identity ownership and unrelated provider routes remain unchanged. |
| Gateway | Deny managed Google tools, legacy mixed ADC, Gmail Pub/Sub/watch/setup, known Gmail hook intake and dedicated Google feed including cache. Keep Outlook and Pulse registrations, channel observations and unrelated gateway methods. The generic managed `gws` lane cannot safely separate other operations from mixed grants and remains unavailable. |

## DELTA and verification

Check provider-free authorization URLs and both callback paths, synthetic flag/approval composition, direct route denial before dependencies, stale dedicated feed and mounted UI, real Gateway feed handler plus ordinary observations, managed tools/watcher/setup/ingress, native Calendar scheduling controls, and exact signed scoped heads. Use a side-by-side compatibility matrix. Old Hub/Site instances can still generate consent despite a new Gateway, and old Gateway workers can still use an independent Gmail credential despite a new Hub. Never declare a mixed fleet safe. Suspend or fence old issuers and stop old managed workers before exposing the complete tranche. Roll back only to a qualified denial version or withdraw the affected serving surfaces/workers.

No v4 authority, new grant storage/callback or token-refresh adapter, new observation classification/schema, or RSVP writes ship. Keep the following on the later Calendar-only review: F1 cold-start sender authority, F2 immutable raw ingress binding, F3 coordinated async grant/pending-attempt fences, F4 account ownership class and enabled-route proof, F5 per-constituent batch provenance, F6 forwarded/direct-destination classification, F7 outage versus reconnect, and F8 malformed versus genuinely empty provider data. Require actual client/project/scope/API linkage, separately authorized synthetic proof and privacy substantiation before considering live enablement.


## Independent denial review corrections

| Finding | Change or acceptance boundary |
| --- | --- |
| D1 | Gateway's regular Gmail runner and paginated history share the same pause before credential environment construction or subprocess. The existing parsers, timeout and stale-history classification remain. Confirm both denied and with a synthetic positive/mock collaborator. |
| D2 | Verify current remote PR bases against the canonical registry and pin each direct parent. The boxed TSV is the PR-base comparison. The original release comparison/signed heads remain intact and are not promotion scope. Qualify the exact promotion diff separately. |
| D3 | The bundled skill, prompt template/static prose, tool summaries and runner error guidance must not advise granting scopes or reconnecting to use a paused service. |
| A1 | Test actual Site hooks and factory with locked dependencies, local fixture SQLite and mocked provider edges. Verify default and explicit Better Auth password membership, forced GoTrue-session mode, authenticated linking, new identity without a stored Google grant, retained prior grant, and rejected bundle/scopes before storage/provider work. A Better Auth password session does not become a GoTrue session in forced GoTrue mode, which is a preexisting mode boundary, not added or altered here. |
| A2 | The selected Site `dev` base already validates the GoTrue callback continuation and auth-page operation ownership. Keep the inherited guard, verify it with inert input, and confirm it separately with the release-branch members-token isolation change during promotion. Neither unrelated change belongs in this slice. |
| A3 | Use the actual Hub route collaborators for denial no-call assertions, and capture the authenticated SDK identity-link request in an inert transport fixture. |

The paused mixed `gws` surface includes agent Drive file/shared-drive reads and edits, Docs and Sheets reads/edits, Slides and other Workspace commands routed through the same generic executor and credential. No safe independently approved Workspace credential path was established by this review. Google identity, separate Google Chat and Gemini transports, Outlook, Pulse, native Hub scheduling and general channel observations do not get blocked by this policy. Do not route around the pause with shell, legacy credentials or another handler.

## Out of scope

No production access, live consent or client-policy changes, credential or record deletion, live provider proof, publishing or rollout. Separately reviewed enablement and legacy mixed history classification are not part of this denial release.
