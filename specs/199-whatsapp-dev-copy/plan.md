# Implementation plan

1. Hub: preserve ordinary production SQL. Add a unique dev lane and short-lived
   manual sends, authenticated from the same gateway row. Keep known copies out
   of shared message ingestion and contact/automation discovery.
2. Gateway: read current claim authorization before running the copy. Persist its
   restriction alongside auth before activating it. Only the dev-specific outbound
   entrypoint can send, after consuming the Hub permit. Keep standard send and
   inbound behavior unchanged for ordinary slots.
3. Hub operator UI: use the current Dev selection, existing channel-management
   gates and model. Use semantic design tokens and localized text. Stage old/new
   compatibility with Hub first. The owner's build instruction covers draft code
   and synthetic proof only.
4. Run targeted tests per repo and document outcomes. Run a full dev-gateway CI
   dispatch separately from PR checks and track the Hub full PR checks. Do not
   modify unrelated branches or merge/deploy.
