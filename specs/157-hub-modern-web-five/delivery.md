# Delivery record

The five corrections are implemented and validated. Hub PR 765 has successful
remote checks and a comment-only Copilot review reporting no open issues; required
human approval is still outstanding. The separate deeper investigation is complete
and attached to item 32.

| Deliverable | Review URL | Base | Code/evidence head |
|---|---|---|---|
| Five Hub corrections, item 31 | https://github.com/NikolasP98/minion_hub/pull/765 | `master` | `59024446691358a8bdc1ded84c7d6282a6963aa9` |
| Spec, workflow record and deeper report | https://github.com/NikolasP98/minion-meta/pull/1144 | `dev` | Final documentation head is recorded in the delivery receipt |

## Exact-head local qualification

All 12 Hub local gates passed on `59024446` after official validation-only custody
recovery, before the final push and Hub PR:

- Strict combined fixture: 87/87 across Chromium 149, Firefox 151 and WebKit 26.5;
  no unavailable engines or page errors; seven qualification-policy tests passed.
- Focused regressions: 76 passed. Complete unit suite: 1,218 files / 11,280 tests
  passed. Existing 5 files / 326 tests remained skipped; no added skips, timeouts
  or retries.
- Architecture: 3 passed; type check: zero errors/warnings; production build and
  client-boundary/canary, design/token lint and task-owned formatting passed.
- Accessibility: 202 files / 1,227 measured stories, zero regressions/unmeasured;
  existing ledger debt 629 below ceiling 658. The default backend page sweep was
  skipped; these results do not claim a full page accessibility audit.
- Exact installed Chrome 155 motion race: baseline retained 4/5; fixed released
  5/5 with scroll/focus restored. Ten active-call focus cases plus BODY return,
  legitimate outside focus, native caller redirection and held-pointer drag passed.
- Actual before/after screenshots use Hub styles/tokens. The final report passed
  image decoding, layout and token checks at 390px and 1440px.

Meta documentation receives the complete ten-step local `pnpm run ci` sequence
before every push. Its authorized local two-pass standards/spec review and the
installed gate's base limitation are recorded in
[tool-limitations.md](tool-limitations.md); unavailable/skipped gate stages are
not passed checks. Exact local/remote heads and check results are retained in the
final delivery receipt.

## Preserved receipt chain

Private evidence remains under `.local/audits/2026-12-01-modern-web/`, attached to
item 31 by the coordinator. No public screenshot/report share was created.

| Receipt | SHA256 |
|---|---|
| Original pre-PR receipt | `b151efeef8b701904d396c868d347a02352cd5da050b9fa3d64ffdd065a3fefe` |
| Updated `95f0ac7b` receipt | `f1c7899809bd6371f93748de6469ae92e797f2299c8b905324fe83bb51779596` |
| Final `59024446` pre-PR receipt | `b300933d608f7619f3a25abb1e3ec882e81b212845351764385bb65df368477f` |

The final receipt pins Hub `59024446` and meta `682c1289`; it was reported before
manual Hub publication without another acknowledgement under the updated owner
instruction. Remote PR timestamps independently verify the original receipt
preceded meta PR creation and the final receipt preceded Hub PR creation. The
final receipt's 246 evidence files and the historical receipts' 14/117 files were
independently hash-checked unchanged.

R1–R5 are preserved: strict matrix qualification, focus ownership, native caller
focus redirection, an accessible launcher description, and the active-call
transcript opener's independent focus-return registration. The separately approved
static RBAC test import preserves all mocks, assertions, timeouts and production
files. Harness/input failures and corrected proof remain visible in the receipts.

The historical `100e5590` branch-push race and the subsequent supported
`--skip=push,pr,ci` route are disclosed in the tool-limitations record. The latter
run published nothing; complete checks were rerun on its returned actual head.
Skipped pipeline CI is not real remote CI. No approval, auto-merge, merge or
manual deployment is part of this delivery.

## Research outcome and limits

Item 32's [deeper report](../../audits/2026-12-01-hub-modern-web-deeper/report.md)
and [proposal](../../proposals/2026-12-01-hub-modern-web-deeper.md) contain three
fresh defect families and one measured performance candidate, with source/caller
maps, exact scenarios, lifetime boundaries, compatibility tradeoffs and proposed
scope. Broader fixes remain recommendations with exact-site TODO/proposal tracking;
the table trace is diagnostic, not INP or a measured optimization benefit.

Composition proof is synthetic; no native OS IME, Apple Safari hardware, physical
touch or screen-reader speech proof is claimed. Call state is inert synthetic
state; no microphone, real call or production record was exercised. Existing
ResizeObserver notifications also occur in pinned baseline calendar stories;
that comparison clears attribution to this correction, not all observer callers.


## PR readiness and owner gate

Hub PR 765 targets `master` at the unchanged validated head and has successful
unit, build, accessibility, disposable PostgreSQL, QA-stack, dependency-browser
and full critical-journey checks. Copilot's review at `59024446` recommends
approval and reports no open issues, but its submitted state is `COMMENTED`.
That is not required human approval. The independent no-mistakes review and
R1–R5 corrections are preserved in the receipt chain.

Meta PR 1144 targets `dev`. This delivery update changes links/checklists and
records proof, with no product behavior change. Complete meta local CI runs on
its committed head before push, followed by real remote verification and review;
the final delivery receipt pins that exact head and results. Human review/approval,
merge and any release remain outside worker authority.
