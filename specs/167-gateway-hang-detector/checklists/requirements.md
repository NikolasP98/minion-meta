# Specification quality checklist

**Created** 2026-12-09 · **Feature** [Detect and replace a frozen gateway](../spec.md)

## Content and scope

- [x] States the problem, the as-is evidence pinned to one gateway commit, requirements, acceptance scenarios, proof, non-goals and assumptions.
- [x] Separates observed behavior (code reads and labelled local experiments) from proposed behavior and from claims not verified.
- [x] Settles each decision the task asked for: detection and one false-positive example, safe replacement (send, turn, WhatsApp credentials), the record, where it runs, proof without a real host and what it does not do.
- [x] Names the file boundary with the crash-recovery slice and makes no edit there.

## Readiness for review

- [x] Requirements are testable. Each scenario maps to SC-1, SC-2 or SC-3 with a pass mark.
- [x] Owner decisions are numbered questions, each with a pick and one reason. No `[NEEDS CLARIFICATION]` marker remains.
- [x] Fixture evidence is described as future tests, not results. The three local experiments are labelled as such, with their limits.
- [ ] Independent design review. Pending; it authorizes no plan, tasks or gateway code.
