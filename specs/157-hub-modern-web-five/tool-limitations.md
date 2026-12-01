# Meta no-mistakes v1.57.0 routing limit

The coordinator authorized an explicit local-review/check fallback for the meta
documentation when the installed gate cannot safely follow the registered `dev`
policy. Hub still uses the normal no-mistakes path against `master`. No global
upgrade, forge-default change, or main-targeted stage is authorized.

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
failed/unrelated runs. The Hub pipeline remains mandatory and must never auto-merge.
