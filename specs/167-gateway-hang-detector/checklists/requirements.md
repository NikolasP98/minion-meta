# Specification quality checklist

**Created** 2026-12-09 · **Revised** 2026-12-10 (review round 1) · **Feature** [Detect and replace a frozen gateway](../spec.md)

## Content and scope

- [x] Separates Part A (runtime health check and stop grace, no gateway code) from Part B (watchdog thread add-on), so the owner's answer needs no rewrite.
- [x] States the prerequisites (delivery leases across containers, legitimate blockers, threshold from existing data) for any automatic kill, with evidence, without designing the crash-recovery slice's fix.
- [x] Every as-is claim is pinned to `minion-ai` `709e0ea84ca1` or labelled as a local experiment or a read-only host read.
- [x] Names the file boundary with the crash-recovery slice: a separate hang journal, no edit to `crash-journal.ts`.

## Readiness for review

- [x] Each requirement has a test in SC-A, SC-B or SC-B2 at fixture scale with a pass mark.
- [x] Owner questions are decisions only; the threshold is a data rule (P3).
- [ ] Independent design review round 2. Pending; it authorizes no plan, tasks or gateway code.
