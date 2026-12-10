# Spec 167 P2: synchronous child-process calls in the gateway

This is the committed P2 list the spec asks for. The gateway pull request ships the same
text at `deploy/swarm/hang-fixture/P2-sync-child-process-calls.md`. Paths below are in
`minion-ai`.

A synchronous child-process call (`execSync`, `execFileSync`, `spawnSync`) blocks the
gateway's main loop until the child exits. If one of these calls can block longer than the
health check's detection time (3 missed probes, about 32 s), Swarm replaces a gateway
that was only waiting on its own child. Spec 167 closes P2 when every reachable call is
bounded **below 20 s**, or is moved off the loop in its own gateway pull request.

Read at `origin/DEV` `1e0420dddc6` with:

```sh
grep -rnE "\b(execSync|execFileSync|spawnSync)\(" src extensions --include=*.ts | grep -vE "\.test\.ts|/test/"
grep -rnE "execFileSync|spawnSync|execSync" src --include=*.ts   # injected defaults
```

"Reachable" means the gateway can run the call on Linux inside the production container
(`deploy/swarm/stack.yml`), while it serves traffic.

## Result

With default settings, every reachable call is bounded below 20 s; the longest is 15 s.
Two calls have no fixed bound. Both run the login-shell environment read in
`src/infra/shell-env.ts`: the config fallback and the agent `exec` tool's `PATH` lookup.
Their default limit is 15 s, but the environment (and, for the fallback, the config) can set any value, and `0`
removes the timeout. The repository does not show whether production turns this read
on (see "Open" below). **P2 is therefore open on one production setting, not on code.**

## Calls

| File:line | Call | Limit | Reachable on Linux in the container? |
|---|---|---|---|
| `src/infra/shell-env.ts:29` (via `config/io.ts` `loadConfig`) | `execFileSync($SHELL -l -c 'env -0')` | 15 s default; `MINION_SHELL_ENV_TIMEOUT_MS` or `env.shellEnv.timeoutMs` sets any value, `0` = no limit | **Yes**, when `MINION_LOAD_SHELL_ENV` or `env.shellEnv.enabled` is set and an expected key is missing. Runs on config load and reload. |
| `src/infra/shell-env.ts:139` `getShellPathFromLoginShell` (via `src/agents/bash/bash-tools.exec.ts:428`) | `execFileSync($SHELL -l -c 'env -0')` | 15 s default; `MINION_SHELL_ENV_TIMEOUT_MS` sets any value, `0` = no limit | **Yes, by default**: the first agent `exec` tool call that runs on the gateway host without a sandbox and without its own `PATH`. Once per process; the result is cached. |
| `extensions/agent-switcher/index.ts:24`, `:38` | `execSync(<script>)` | 5 s | **Yes**, only when the agent-switcher plugin is enabled. |
| `src/infra/restart.ts:256`, `:265` | `spawnSync("systemctl", …)` | 2 s each | Reached through the `/restart` command. The container has no systemd, so the call fails at once. |
| `src/infra/restart.ts:291` | `spawnSync("launchctl", …)` | 2 s | No: macOS only. |
| `src/browser/chrome.executables.ts:104` | `execFileSync(xdg-settings / xdg-mime)` | 1.2 s | Yes, when browser control looks for a browser. Bounded well below 32 s. |
| `src/agents/runtime-utils/date-time.ts:99`, `:116` | `execSync(defaults / powershell)` | 0.5 s / 1 s | No: macOS and Windows only. |
| `src/agents/cli-runner/cli-credentials.ts:173`, `:269` | keychain reads | 5 s | No: macOS keychain only. |
| `src/infra/os-summary.ts:16`, `src/infra/system-presence.ts:58`, `:67` | `sw_vers`, `sysctl` | none | No: macOS only. |
| `src/media/voice-transcription.ts:180` | `spawnSync(<whisper>)` | 120 s | No: nothing imports this module at this revision. |
| `src/platform/daemon/program-args.ts:156` | `spawnSync("which", …)` | none | No: daemon-install CLI only. |
| `src/cli/ports.ts:36` | `execFileSync("lsof", …)` | none | No: only `gateway run --force`, before the port listens; the Swarm entrypoint does not pass `--force`. |
| `src/cli/dns-cli.ts:16`, `:44` | `spawnSync(…)` | none | No: CLI only. |
| `src/cli/update-cli/shared.ts:265`, `src/cli/commands/doctor/doctor-completion.ts:31` | `spawnSync(node completion)` | none | No: CLI only. |

## Open

- **Production shell-env setting.** P2 closes when someone confirms, values only, that
  production does not set `MINION_SHELL_ENV_TIMEOUT_MS` (or sets it below 20 s and not 0),
  and that `env.shellEnv.timeoutMs` is unset or below 20 s and not 0. The `exec` tool's
  `PATH` lookup runs by default, so its limit matters even with the fallback off.
- **agent-switcher builds a shell string** from `peerId` and `targetAgent`
  (`extensions/agent-switcher/index.ts:38`). That is a possible command injection. It is
  outside spec 167; it is recorded here so that it is not lost.

## Not a child process, but blocks the loop after listen

At `b350cec39a3d` (production on 6 Dec) and still at `1e0420dddc6`, the event store's retention cleanup runs
synchronously after the port listens (`src/events/emitter.ts` `runCleanup()`, started from
`server.impl.ts` once admission is open). The spec 167 plan tracks it as the boot-window
finding. It is not part of this list.
