# EGM round 2 — spec 158

Reviewers ran with fresh context (no access to this session), read-only.

| Gate | Text reviewed | Result |
|---|---|---|
| Comprehension (naive reader) | r2 (`bc326d65`) | **NOT PASSED** — 6 Majors, 0 Blockers |
| Implementation readiness | final (`315d870f`) | **PASSED** — 0 Blockers, 0 Majors, 6 Minors |
| Fresh read of the final text (comprehension) | final (`315d870f`) | **PASSED** — 0 Blockers, 0 Majors, 9 Minors |

## Comprehension on r2: the six Majors and their fixes (`315d870f`)

1. Proposal said 13 sites, spec 12 → proposal says 12 and points to the spec's list.
2. Proposal promised "Esta cita ya no existe" for 404 → removed; 404 reads the generic sentence, as in the spec.
3. Proposal test list (403/404/409) differed from SC-002 → proposal lists 403, 409 `referenced`/`last_service`, 500 and a network failure.
4. Proposal hid two downgrades → its Not covered names the module-off 403 and the overlap dialog losing the appointment name.
5. Click-through claimed to cover sites 10 and 11, gave no expected results, and did not say whether a drag is refused → SC-005 has a four-row table with expected text; the central write gate maps `PATCH /api/pos/appointments/[id]`, `POST …/group` and `POST /api/pos/tickets/[id]/schedule` to `pos:edit` (`rbac.service.ts:1080-1095`), so a `pos:create`-only role is refused on all four.
6. Drawer load non-404 failures had no clear owner → recorded as an open end with no owner (Slice A covers only the 404).

## Minors from the final-text reviews, applied without a further review round

- Real English strings given for the drawer test (it does not mock messages); mover mock returns `'<key>'`.
- `throws` and `writeReply` apply to non-GET requests only; "Remove" queries scoped.
- Site 4's dead `j` read is deleted.
- Line numbers move after the Slice A rebase; quoted code identifies each site.
- Site 12's property-branch `HTTP <n>` fallback accepted as unreachable (FR-001).
- Central write gate row covers `/api/pos` and runs first; site 11's AS-IS text explains why it shows `HTTP 403`.
- `conflict` text given; site 9's 409 text change stated.
- "#701" and "Request failed" removed; charge pre-read scope corrected.
- Proposal: rule 7 defined; site 9 and sites 10–11 test gaps, `BookingsView` and server 400 text listed.

Not applied: undefined-term nits ("FigCraft", "Slice B", "debt counter") — they are house vocabulary for this repo's readers.

Per the task's two-round limit there is no round 3.
