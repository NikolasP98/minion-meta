# Plan

1. Read the current SQLite/legacy lifecycle and the sole configured gateway provider caller.
2. Add a per-migration SQLite proof record and a durable non-fallback marker. Bind proof to the original linked identity and canonical slot. Verify and remove only exact owned legacy entries after a later process opens live.
3. Wire explicit stop and Live evidence through the existing monitor and 2-second drain without changing reconnect policy. Surface the completed state.
4. Qualify the lifecycle against real temporary SQLite, synthetic data, interruption, scoped filesystem safety, and export. Update #396 rollback instructions and leave it draft.
