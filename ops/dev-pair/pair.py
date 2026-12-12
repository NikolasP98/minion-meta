#!/usr/bin/env python3
"""Stage and rehearse a synthetic DEV pair in an operator-owned directory."""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time


ROLES = ("gateway", "hub")
SHA = re.compile(r"[0-9a-f]{40}")
ID = re.compile(r"[0-9a-f]{64}")
CHECKS = {
    "gateway": ["pnpm check", "pnpm test", "pnpm build"],
    "hub": ["bun run check", "bun run test", "bun run build"],
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def stable(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def identity(value):
    return hashlib.sha256(stable(value)).hexdigest()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temporary = Path(temp.name)
        try:
            temp.write(stable(value) + b"\n")
            temp.flush()
            os.fsync(temp.fileno())
            os.replace(temporary, path)
            directory = os.open(path.parent, os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            temporary.unlink(missing_ok=True)


def git(root, *args, check=True):
    env = {
        "PATH": os.environ["PATH"],
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_ALLOW_PROTOCOL": "file",
        "GIT_AUTHOR_NAME": "Minion DEV pair",
        "GIT_AUTHOR_EMAIL": "dev-pair@example.invalid",
        "GIT_COMMITTER_NAME": "Minion DEV pair",
        "GIT_COMMITTER_EMAIL": "dev-pair@example.invalid",
        "GIT_AUTHOR_DATE": "2000-01-01T00:00:00Z",
        "GIT_COMMITTER_DATE": "2000-01-01T00:00:00Z",
    }
    run = subprocess.run(
        ["git", "-C", root, "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false", *args],
        check=False, capture_output=True, text=True, env=env,
    )
    require(not check or run.returncode == 0, run.stderr.strip() or f"git {args[0]} failed")
    return run


def validate_worktree(root, revision):
    require(Path(git(root, "rev-parse", "--show-toplevel").stdout.strip()) == root,
            f"expected a worktree root: {root}")
    require(git(root, "rev-parse", "HEAD").stdout.strip() == revision,
            f"worktree HEAD changed: {root}")
    require(not git(root, "status", "--porcelain=v1", "--untracked-files=all").stdout,
            f"worktree is dirty: {root}")


def integrate(role, root, base, revision, target):
    validate_worktree(root, revision)
    require(git(root, "cat-file", "-t", base).stdout.strip() == "commit", "base must be a commit")
    target.mkdir()
    git(target, "init", "--bare", "-q")
    git(target, "fetch", "--update-shallow", "--no-tags", "--no-write-fetch-head", str(root), base, revision)
    if git(target, "merge-base", "--is-ancestor", base, revision, check=False).returncode == 0:
        integrated = revision
    else:
        merged = git(target, "merge-tree", "--write-tree", base, revision, check=False)
        require(merged.returncode == 0, f"integration conflict or missing common history: {role}")
        tree = merged.stdout.splitlines()[0]
        integrated = git(target, "commit-tree", tree, "-p", base, "-p", revision,
                         "-m", "Integrate synthetic DEV pair input").stdout.strip()
    git(target, "update-ref", "refs/dev-pair/integrated", integrated)
    paths = git(target, "diff", "--name-only", "-z", base, integrated).stdout.rstrip("\0")
    validate_worktree(root, revision)
    return {
        "base": base, "requested": revision, "integrated": integrated,
        "tree": git(target, "rev-parse", f"{integrated}^{{tree}}").stdout.strip(),
        "paths": paths.split("\0") if paths else [],
        "qualification_commands": CHECKS[role],
    }


def guarded_roots(args, directory):
    roots = {}
    for role in ROLES:
        root = getattr(args, f"{role}_worktree").resolve(strict=True)
        require(Path(git(root, "rev-parse", "--show-toplevel").stdout.strip()) == root,
                f"expected a worktree root: {root}")
        git_directories = [
            Path(git(root, "rev-parse", "--path-format=absolute", flag).stdout.strip()).resolve()
            for flag in ("--git-dir", "--git-common-dir")
        ]
        for location in (root, *git_directories):
            require(not directory.is_relative_to(location), "keep state outside worktrees and Git directories")
        roots[role] = str(root)
    return roots


def preflight(args, directory, state, origins):
    require(state["pending"] is None, "reconcile pending fixture operation first")
    plans = directory / "plans"
    plans.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        plan_dir = Path(tmp) / "plan"
        plan_dir.mkdir()
        sources = {}
        for role in ROLES:
            root = Path(origins[role])
            base = getattr(args, f"{role}_base")
            revision = getattr(args, f"{role}_revision")
            require(all(SHA.fullmatch(sha) for sha in (base, revision)), "expect full Git commit IDs")
            sources[role] = integrate(role, root, base, revision, plan_dir / f"{role}.git")
        for role in ROLES:
            validate_worktree(Path(origins[role]), sources[role]["requested"])
        payload = {"target": "synthetic", "sources": sources, "origins": origins,
                   "generation": state["generation"], "incumbent": state["current"]}
        plan = {"id": identity(payload), **payload}
        write(plan_dir / "preflight.json", plan)
        destination = plans / plan["id"]
        if not destination.exists():
            os.rename(plan_dir, destination)
        return plan


def entry(directory, kind, key):
    require(ID.fullmatch(key), f"invalid {kind} ID")
    return directory / kind / key


def state_at(directory):
    path = directory / "state.json"
    return read(path) if path.exists() else {"generation": 0, "current": None, "previous": None, "pending": None}


def check_record(record, key, description):
    require(record.get("id") == key and identity({k: v for k, v in record.items() if k != "id"}) == key,
            f"{description} record digest mismatch")


def stage(args, directory, state):
    require(state["pending"] is None, "reconcile pending fixture operation first")
    plan_dir = entry(directory, "plans", args.preflight_id)
    plan = read(plan_dir / "preflight.json")
    check_record(plan, args.preflight_id, "preflight")
    require((plan["generation"], plan["incumbent"]) == (state["generation"], state["current"]),
            "preflight generation or incumbent changed")
    if state["current"] is not None:
        candidate(directory, state["current"])
    for role in ROLES:
        source = plan["sources"][role]
        root = Path(plan["origins"][role])
        validate_worktree(root, source["requested"])
        require(git(root, "cat-file", "-t", source["base"]).stdout.strip() == "commit",
                "preflight base is unavailable")
        repository = plan_dir / f"{role}.git"
        require(git(repository, "rev-parse", "refs/dev-pair/integrated").stdout.strip() == source["integrated"]
                and git(repository, "rev-parse", f"{source['integrated']}^{{tree}}").stdout.strip() == source["tree"],
                "integrated preflight inputs changed")
    receipt = read(args.inputs)
    require(set(receipt) == {"target", "slot", "builds", "data", "schema"}, "unexpected input record fields")
    require(receipt["target"] == "synthetic", "only synthetic data is admissible")
    require(receipt["slot"] in ("a", "b"), "expected fixture slot a or b")
    require(set(receipt["builds"]) == set(ROLES), "record exactly both build identities")
    data = receipt["data"]
    require(set(data) == {"auth", "sql", "legacy"}, "record Auth, SQL and legacy identities")
    for value in data.values():
        require(isinstance(value, str) and re.fullmatch(r"item136-[a-z0-9-]+", value),
                "data identities must be scoped item136 fixture names")
    schema = receipt["schema"]
    require(set(schema) == {"version", "ledger_sha256"} and re.fullmatch(r"[0-9]{14}", schema["version"])
            and ID.fullmatch(schema["ledger_sha256"]), "record fixture schema version and ledger digest")
    records = directory / "staged"
    records.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        target = Path(tmp) / "stage"
        target.mkdir()
        for role in ROLES:
            artifact = getattr(args, f"{role}_artifact")
            build = receipt["builds"][role]
            require(set(build) == {"revision", "sha256", "mode"}, "unexpected build record fields")
            require(build["revision"] == plan["sources"][role]["integrated"], "artifact revision does not match integrated input")
            require(build["mode"] == {"gateway": "oci-identity", "hub": "node-output"}[role],
                    "fixture requires an OCI identity and a complete Hub runtime archive")
            shutil.copyfile(artifact, target / role)
            require(digest(target / role) == build["sha256"], f"{role} artifact digest mismatch")
        image = read(target / "gateway")
        require(re.fullmatch(r"sha256:[0-9a-f]{64}", image["imageId"])
                and image["platform"] == "linux/arm64"
                and image["revision"] == receipt["builds"]["gateway"]["revision"],
                "OCI descriptor identity mismatch")
        staged = {"preflight": plan["id"], "generation": plan["generation"],
                  "incumbent": plan["incumbent"], "qualification": "unqualified-fixture-input", **receipt}
        result = {"id": identity(staged), **staged}
        write(target / "candidate.json", result)
        destination = records / result["id"]
        if not destination.exists():
            os.rename(target, destination)
        return result


def candidate(directory, key):
    root = entry(directory, "staged", key)
    result = read(root / "candidate.json")
    check_record(result, key, "staged")
    for role in ROLES:
        require(digest(root / role) == result["builds"][role]["sha256"], f"stored {role} artifact digest mismatch")
    return result


def observation_is_current(observation, pending):
    at = observation["observed_at_ns"]
    require(type(at) is int and pending["started_ns"] <= at <= time.time_ns()
            and time.time_ns() - at < 300_000_000_000, "missing, stale or future runtime readback")


def clear_initial(args, path, state):
    pending = state["pending"]
    require(pending is not None and pending["kind"] == "begin-admit"
            and pending["from"] is None and state["current"] is None,
            "only an unsettled first admission can reconcile to empty")
    readback = subprocess.run(
        [sys.executable, "-B", str(Path(__file__).with_name("runtime-readback.py")),
         str(args.bridge), pending["id"], "empty"],
        check=False, capture_output=True, text=True, timeout=25,
    )
    require(readback.returncode == 0, readback.stderr.strip() or "fixture cleanup could not be observed")
    receipt = json.loads(readback.stdout)
    require(set(receipt) == {"operation", "observed_at_ns", "scope", "inventory"}
            and receipt["operation"] == pending["id"] and receipt["scope"] == "synthetic-loopback",
            "cleanup receipt is for another fixture operation")
    observation_is_current(receipt, pending)
    inventory = receipt["inventory"]
    require(set(inventory) == {"containers", "sockets", "processes", "units", "networks", "retained_volumes", "tcp_listeners"}
            and all(inventory[key] == [] for key in set(inventory) - {"retained_volumes"}),
            "fixture cleanup has active or unknown resources")
    state.update(pending=None, last_operation=pending, last_observation=receipt)
    write(path, state)
    return state


def begin(args, path, state):
    require(state["pending"] is None, "reconcile pending fixture operation first")
    require(args.generation == state["generation"], "stale observed generation")
    rollback = args.command == "begin-rollback"
    target = state["previous"] if rollback else args.candidate_id
    require(target is not None and target != state["current"], "no different prior fixture candidate")
    approved = candidate(path.parent, target)
    require(rollback or (approved["generation"], approved["incumbent"]) ==
            (state["generation"], state["current"]), "candidate requires new preflight and staging")
    if state["current"] is not None:
        current = candidate(path.parent, state["current"])
        require(all(approved[key] == current[key] for key in ("data", "schema")),
                "fixture transition requires the same data and schema identities")
        require(approved["slot"] != current["slot"], "stage the other fixture slot before switching")
    operation = {
        "kind": args.command, "generation": state["generation"], "from": state["current"],
        "to": target, "attempt": secrets.token_hex(16), "operator_uid": os.getuid(),
        "started_ns": time.time_ns(),
    }
    state["pending"] = {"id": identity(operation), **operation}
    write(path, state)
    return state


def reconcile(args, path, state):
    pending = state["pending"]
    require(pending is not None, "no pending fixture operation")
    receipt = read(args.observation)
    require(set(receipt) == {"operation", "candidate", "slot", "runtime", "checks", "scope"},
            "unexpected observation fields")
    require(receipt["operation"] == pending["id"], "observation is for another operation")
    require(receipt["scope"] == "synthetic-loopback", "observation has an unexpected scope")
    observed = receipt["candidate"]
    require(observed is not None and observed in (pending["to"], pending["from"]),
            "unrecognized runtime observation; operation remains pending")
    approved = candidate(path.parent, observed)
    require(receipt["slot"] == approved["slot"], "observed fixture slot mismatch")
    bracket = receipt["runtime"]
    require(set(bracket) == {"before", "after", "smoke_started_ns", "smoke_finished_ns"},
            "missing runtime smoke bracket")
    before, runtime = bracket["before"], bracket["after"]
    keys = {"operation", "slot", "observed_at_ns", "gateway", "hub", "data", "schema", "launch_targets", "routes"}
    for observation in (before, runtime):
        require(set(observation) == keys and observation["operation"] == pending["id"]
                and observation["slot"] == approved["slot"], "running identity is for another operation or slot")
        observation_is_current(observation, pending)
    require(before["observed_at_ns"] <= bracket["smoke_started_ns"] <= bracket["smoke_finished_ns"]
            <= runtime["observed_at_ns"], "runtime readback must surround both smoke probes")
    require(all(before[key] == runtime[key] for key in keys - {"observed_at_ns"}),
            "fixture launch or data changed during smoke; operation remains pending")
    gateway_artifact = read(entry(path.parent, "staged", observed) / "gateway")
    gateway = runtime["gateway"]
    hub = runtime["hub"]
    routes = runtime["routes"]
    require(routes["backend"] in ("local", "protopi"), "unknown fixture route backend")
    if routes["backend"] == "local":
        require(type(routes["callback_socket_inode"]) is int and routes["callback_socket_inode"] > 0
                and routes["hub_http"]["pid"] == routes["browser_ws"]["pid"],
                "callback and browser do not share the owned fixture relay")
    else:
        callback = routes.get("remote_callback", {})
        require(set(callback) == {"pid", "inode", "start_ticks"}
                and all(type(callback[key]) is int and callback[key] > 0 for key in ("pid", "inode"))
                and isinstance(callback["start_ticks"], str) and callback["start_ticks"].isdecimal(),
                "remote callback route ownership is not qualified for admission")
        cdp = routes.get("browser_cdp", {})
        require(set(cdp) == {"pid", "inode"} and all(type(value) is int and value > 0 for value in cdp.values()),
                "Protopi browser does not have an owned CDP listener")
    require(
        all(type(routes[key]) is int and routes[key] > 0
            for key in ("hub_supervisor_pid", "hub_socket_inode"))
        and all(type(routes[listener][key]) is int and routes[listener][key] > 0
                for listener in ("hub_http", "browser_ws") for key in ("pid", "inode")),
        "missing owned fixture smoke route",
    )
    require(ID.fullmatch(gateway["container_id"]) and gateway["platform"] == "linux/arm64"
            and gateway["revision"] == approved["builds"]["gateway"]["revision"]
            and gateway["image_id"] == gateway_artifact["imageId"]
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}T[^ ]+Z", gateway["started_at"])
            and type(gateway["restart_count"]) is int and gateway["restart_count"] >= 0
            and type(gateway["socket_inode"]) is int and gateway["socket_inode"] > 0
            and hub["archive_sha256"] == approved["builds"]["hub"]["sha256"]
            and hub["revision"] == approved["builds"]["hub"]["revision"]
            and ID.fullmatch(hub["launch_id"])
            and ID.fullmatch(hub["tree_sha256"]) and type(hub["pid"]) is int and hub["pid"] > 0,
            "observed running artifact identity mismatch")
    require(runtime["data"] == approved["data"] and runtime["schema"] == approved["schema"]
            and runtime["launch_targets"] == {"data": runtime["data"], "schema": runtime["schema"]},
            "observed running data or schema identity mismatch")
    require(receipt["checks"] == {"browser_rpc": True, "callback_allow": True, "callback_deny": True},
            "incomplete fixture observations")
    # TODO(handoff): Replace operator-provided observations with authenticated destination
    # receipts and enforce ingress fences before S3. See Spec 170 contracts/cutover.md.
    if observed == pending["to"]:
        state.update(current=observed, previous=state["current"], generation=state["generation"] + 1)
    state.update(pending=None, last_operation=pending, last_observation=receipt)
    write(path, state)
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", required=True, type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("preflight")
    staged = commands.add_parser("stage")
    staged.add_argument("--preflight-id", required=True)
    staged.add_argument("--inputs", required=True, type=Path)
    for role in ROLES:
        plan.add_argument(f"--{role}-worktree", required=True, type=Path)
        plan.add_argument(f"--{role}-base", required=True)
        plan.add_argument(f"--{role}-revision", required=True)
        staged.add_argument(f"--{role}-artifact", required=True, type=Path)
    admit = commands.add_parser("begin-admit")
    admit.add_argument("--candidate-id", required=True)
    rollback = commands.add_parser("begin-rollback")
    for command in (admit, rollback):
        command.add_argument("--generation", required=True, type=int)
    commands.add_parser("reconcile").add_argument("--observation", required=True, type=Path)
    commands.add_parser("reconcile-empty").add_argument("--bridge", required=True, type=Path)
    commands.add_parser("status")
    args = parser.parse_args()
    directory = args.state_dir.resolve()
    require(sys.version_info >= (3, 11), "Python 3.11 or newer is required")
    origins = guarded_roots(args, directory) if args.command == "preflight" else None
    marker = directory / ".item136-state-v2"
    if args.command != "preflight":
        require(marker.is_file(), "run preflight to initialize this fixture directory")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(directory.stat().st_uid == os.getuid() and not directory.stat().st_mode & 0o077,
            "state directory must be owned by the invoking user and private")
    with (directory / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not marker.exists():
            write(marker, {"scope": "synthetic-loopback"})
        state = state_at(directory)
        if args.command == "preflight":
            result = preflight(args, directory, state, origins)
        elif args.command == "stage":
            result = stage(args, directory, state)
        elif args.command in ("begin-admit", "begin-rollback"):
            result = begin(args, directory / "state.json", state)
        elif args.command == "reconcile":
            result = reconcile(args, directory / "state.json", state)
        elif args.command == "reconcile-empty":
            result = clear_initial(args, directory / "state.json", state)
        else:
            result = state
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, subprocess.SubprocessError) as error:
        print(f"DEV pair refused: {error}", file=sys.stderr)
        sys.exit(1)
