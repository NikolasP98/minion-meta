# Specification quality checklist

**Created** 2026-12-09 · **Revised** 2026-12-10 (review rounds 1–3) · **Feature** [Detect and replace a frozen gateway](../spec.md)

## Content and scope

- [x] Separates Part A (runtime health check and stop grace, no gateway code) from Part B (watchdog thread add-on), so the owner's answer needs no rewrite.
- [x] States the prerequisites (delivery leases across containers, legitimate blockers, threshold from existing data) for any automatic kill, with evidence, without designing the crash-recovery slice's fix.
- [x] Every as-is claim is pinned to `minion-ai` `709e0ea84ca1` or labelled as a local experiment or a read-only host read.
- [x] Names the file boundary with the crash-recovery slice: a separate hang journal, no edit to `crash-journal.ts`.

## Readiness for review

- [x] Each requirement has a test in SC-A, SC-B or SC-B2 at fixture scale with a pass mark.
- [x] Owner questions are decisions only; the threshold is a data rule (P3).
- [x] Independent design review round 2 answered: one ship rule with no waiver (P1, P2, P3 boot-window read), P2 closed in code by a separate Whisper pull request, FR-A3 as an owner-approved runbook.
- [x] Owner questions cut to three; the production read and the crash behaviour are not questions.
- [x] Independent review round 3 answered: P2 is the child-process list alone (the Whisper module is unreachable), P1 has an exit test and references, the runbook has a lock, a failure branch and an upstream undo, SC-A pins the restart policy and a 40 s lower bound.
