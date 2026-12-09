# Implementation plan

1. Isolate retained socket policy and disconnect/destroy sequence under `src/web/`. Wire the account monitor and auth admission fence. Keep policy, auth store and the close observer as instance dependencies.
2. Use provider-owned retries only for WhatsApp. Preserve existing failure state and alerts. Never schedule a second socket while retrying or stopping. Cancel scheduled retries if the core claim becomes definitively held elsewhere.
3. Separate retained WhatsApp account shutdown from the regular resource caps. Arm an absolute 35 s forced-exit ceiling only while retained close work is pending. Update runtime-managed deployment grace settings to at least 40 s, preserving larger values.
4. Re-run the in-memory Baileys and ws probe and cover remaining lifecycle cases with focused fixtures. Open the draft against #396, then dispatch full CI. Keep a human merge gate and no production use.
