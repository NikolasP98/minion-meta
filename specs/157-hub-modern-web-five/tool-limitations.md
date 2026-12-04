# No-mistakes v1.57.0 routing and publication limits

The coordinator authorized an explicit local-review/check fallback for the meta
documentation when the installed gate cannot safely follow the registered `dev`
policy. Hub keeps `master` as its base; its later authorized publication route is
described below. No global upgrade, forge-default change, or main-targeted stage
is authorized.

## Inspection

`go version -m ~/.no-mistakes/bin/no-mistakes` identifies
`github.com/kunchenguid/no-mistakes v1.57.0`. `no-mistakes axi run --help` exposes
`--intent`, `--skip` and `--yes`, with no PR-base or trusted-config-ref override.
The root `.no-mistakes.yaml` already records the trusted-default limitation;
freshly fetched `origin/main` has no such file, while origin/dev carries
`pr.base_branch: dev` and the fleet registry requires `dev`.

Tagged implementation inspected (read only, via GitHub's contents API):

- [manager.go, v1.57.0](https://github.com/kunchenguid/no-mistakes/blob/v1.57.0/internal/daemon/manager.go#L956): startup fetches and reads `repo.DefaultBranch` trusted configuration before executor steps.
- [config.go, v1.57.0](https://github.com/kunchenguid/no-mistakes/blob/v1.57.0/internal/config/config.go#L1988): `EffectiveRepoConfig` treats PR base as trusted control, discarding the pushed branch's override.
- [executor.go, v1.57.0](https://github.com/kunchenguid/no-mistakes/blob/v1.57.0/internal/pipeline/executor.go#L211): `--skip` applies inside the step loop, after startup configuration.
- [review.go, v1.57.0](https://github.com/kunchenguid/no-mistakes/blob/v1.57.0/internal/pipeline/steps/review.go#L46): the review still resolves its comparison through `Run.BaseSHA` / `Repo.DefaultBranch`.
- [axi_drive.go, v1.57.0](https://github.com/kunchenguid/no-mistakes/blob/v1.57.0/internal/cli/axi_drive.go#L292): triggering a run pushes the submitted branch to the local gate, even when later publish steps are skipped.

## Disposition

Skipping `rebase,push,pr,ci` prevents those executor steps but does not prevent the
startup/review from consulting `main`. It therefore does not meet the coordinator's
criterion for a demonstrably safe validation-only meta run under the required `dev`
policy. No such run was started; unavailable/skipped stages are not passed checks.

Use the coordinator-authorized fallback: explicit local Standards and Spec review,
required meta checks, then a normal narrow PR with explicit `--base dev` only after
the final five-fix pre-PR receipt is recorded and acknowledged. Preserve existing
failed/unrelated runs. No run may auto-merge.

## Hub: full-suite boundary and publication suppression

The normal Hub review found the active-call transcript variant of MW-03: its
remounted opening button had no focus-return registration. Commit `28edffcc`
separates the current collapsed opening control from launcher geometry and adds
inert call-state regressions. The test phase passed 87 browser pairs and 61
focused tests; it explicitly left broader validation to its outer executor. That
is not the complete unit suite required before a push on changed code.

The supported attempt to add that missing validation to the completed test step
failed with `respond to test: no step awaiting approval`. The authorized abort
arrived after run `01M8SPT6YBE8BD4BEK64G3TRZ4` completed: it had pushed
`100e55907bedf633c179a7f44251ea3fd678d1d2` at 21:34:23 UTC on 2026-12-01.
Its PR and CI steps were skipped because the daemon's GitHub CLI was
unauthenticated. No Hub PR existed; those skips are not success. Official sync
preserved R5 and its documentation commit, with evidence copied before cleanup.

The trusted Hub `origin/master` has no `.no-mistakes.yaml`. A feature-branch
`commands.test` cannot enforce a command without trusted opt-in
([config.go:2024](https://github.com/kunchenguid/no-mistakes/blob/v1.57.0/internal/config/config.go#L2024)).
The installed CLI has no per-run test-command override. This task does not change
the default branch or global configuration to create one.

The owner therefore authorized a validation-only Hub run with
`--skip=push,pr,ci`, superseding the earlier unskipped-publication requirement.
The CLI passes the selected steps to the manager; the executor marks each
selected step skipped and continues before calling it
([executor.go:211](https://github.com/kunchenguid/no-mistakes/blob/v1.57.0/internal/pipeline/executor.go#L211)).
Terminalization records status and preserves unpublished recovery refs; it does
not replace the skipped publisher
([executor.go:1310](https://github.com/kunchenguid/no-mistakes/blob/v1.57.0/internal/pipeline/executor.go#L1310)).
Intent, rebase, review, test, document and lint still run normally against
`master`. Skipped publishing stages are never counted as passed validation.

Run `01M8SRV315Z81E2VE11HKP7TXE` completed under that rule. Its offered official
recovery returned clean head `59024446691358a8bdc1ded84c7d6282a6963aa9`, including
documentation corrections. The remote remained `100e5590`, with no Hub PR.
The operator froze that actual head and reran every required local gate: all
12 passed, including the complete unit suite and combined 87-case browser proof.
The final-head visual review also passed at 390/1440px. A fresh immutable receipt
must be recorded/reported before the authorized manual push and PR explicitly
against `master`. Real remote CI and review must qualify that PR; skipped pipeline CI
does not qualify it. No further receipt acknowledgement is required under the
owner's updated instruction. Merge, deployment and public visual sharing remain
outside authorization.
