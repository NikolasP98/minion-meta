---
id: 2026-12-01-hub-modern-web-five-spec
title: Five Hub interaction fixes with pre-PR browser proof
stage: dev
status: implementing
verdict: approved
type: fix
pass: 1
created: 2026-12-01
updated: 2026-12-01
repos: [minion_hub, minion-meta]
tags: [ui, test]
proposal: 2026-12-01-hub-modern-web-five
---

# Five Hub interaction fixes

## 0. Product

Owner: "fix all five and validate them before opening a PR. Keep looking for deeper opportunities".
The owner authorizes implementation of these corrections without another demo approval.
See [the feature specification](157-hub-modern-web-five/spec.md),
[plan](157-hub-modern-web-five/plan.md) and [tasks](157-hub-modern-web-five/tasks.md).

## AS-IS, TO-BE and DELTA

The linked specification maps MW-01 through MW-05 to observable failures and acceptance
tests. Source baseline is refreshed Hub origin/master `d1c7b06565433258d06c2819a0af4392b606317e`.
Meta base is origin/dev `a3a9a69e97`. Existing audit evidence is preserved unchanged.

## Out of scope

Merge, deploy, production DB reads/writes, production business mutations, opening the
write-producing workshop, sending assistant messages, and unrelated product changes.

## Verification

Run the combined actual-component browser fixture at baseline and candidate; run Hub
typecheck, full unit suite, build, design/token lint and a11y; retain screenshots,
browser versions, exact git heads and limitations. All five must pass before any PR,
including meta/spec-only PRs. Commit task-owned changes before no-mistakes. The
owner-authorized validation-only/manual publication route and historical pipeline
race are recorded in [tool-limitations.md](157-hub-modern-web-five/tool-limitations.md).
After official custody return, qualify the actual final head and record its receipt
before manual publication. Skipped pipeline CI is not passed CI; real remote
checks/review remain required. No auto-merge. Run the full unit suite before every push.

The [delivery record](157-hub-modern-web-five/delivery.md) links both PRs and the
immutable receipt chain, local qualification, current delivery gates and limits.
