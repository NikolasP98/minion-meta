# Release continuation — 2026-12-05

Owner directive: "merge both if green and check production. Then start fixing the deeper findings."
Tracking: release item 69, deeper implementation item 70. This authorization supersedes
the original spec's merge/deployment exclusion only for its two existing PRs. The
coordinator performs those merges after fresh evidence; the worker never merges.

## AS-IS

Meta PR 1144 at `9bb14dd4cd623e938056eed8f4527858dc5a366a` has conflicting generated
indexes. Hub PR 765 at `59024446691358a8bdc1ded84c7d6282a6963aa9` predates current
shared UI inputs and Playwright 1.65.0. Their December 1 checks do not establish
combined behavior with those dependencies or production deployment.

## TO-BE

Both existing PRs preserve their changes and review repairs, incorporate current
policy bases, and qualify the five scenarios together with current installed shared
packages. Coordinator merges only after exact-head checks and review. Production
verification records observed behavior separately from deployment provenance.

## DELTA and acceptance

1. Preserve unrelated WIP and immutable audit receipts. Merge current `origin/dev`
   and `origin/master` into the feature branches. Regenerate conflicting meta
   indexes using their generators. Confirm prior heads remain ancestors.
2. Match the Hub archive to current shared sources. Rebuild actual-component fixtures
   and Storybook. Require all 87 unique pairs across Chromium, Firefox and WebKit,
   including pointer/keyboard, native callbacks, active-call focus ownership, nested
   overlays, lock ownership, composition and responsive targets. Missing engines fail.
3. Run required local gates serially and obtain actual final-head remote CI. A local
   typecheck resource failure stays explicit and requires the exact-head full CI
   typecheck. Never weaken assertions, timeouts, skips, baselines or required gates.
4. Review standards and spec independently. Installed no-mistakes remains v1.57.0;
   retain the documented explicit-dev meta fallback and validation-only Hub route
   when using it. Publishing stages skipped by the tool are not passed CI.
5. Send coordinator exact heads/bases, overlap decisions and browser evidence; wait
   for both merge confirmations. Identify the actual production deployment SHA.
6. Use the Orca embedded browser for production, reusing authenticated state if
   available. Record URL, provenance, input, screenshot and outcome for each fix.
   Calendar navigation, palette query/cancel, assistant open/close and safe form
   open/cancel are allowed. No business/settings mutations, messages, calls,
   microphones, workshop opens or production database operations are allowed.
7. Wake the coordinator with the production result matrix. Blocked runtime checks
   remain blocked, never inferred from deployment success. Only after this stage
   is satisfied, branch from post-release master and build D-01, D-02 and D-03 under
   a new narrow spec/proposal. D-04 remains a quiet first/warm profile until a root
   cause warrants a small proposal. New deeper PRs may open after validation;
   their merge is not authorized.

## Review and limits

Standards: existing branches remain isolated, current policy bases apply, generated
indexes use their consumers, and receipts remain additive. Spec: the original five
acceptance contracts remain unchanged; only release scope and subsequent deeper work
are newly authorized. Native OS IME, physical touch, Apple Safari and spoken screen
reader behavior require actual execution before any claim.

Fresh evidence lives under `.local/audits/2026-12-05-modern-web-release/`; historic
December 1 receipts remain unchanged. Readiness and production outcomes will be
recorded here when observed, not predeclared.
