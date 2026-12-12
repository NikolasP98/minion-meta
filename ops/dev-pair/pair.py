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


def preflight(args, directory):
    plans = directory / "plans"
    plans.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        plan_dir = Path(tmp) / "plan"
        plan_dir.mkdir()
        sources = {}
        origins = {}
        for role in ROLES:
            root = getattr(args, f"{role}_worktree").resolve(strict=True)
            base = getattr(args, f"{role}_base")
            revision = getattr(args, f"{role}_revision")
            require(all(SHA.fullmatch(sha) for sha in (base, revision)), "expect full Git commit IDs")
            require(not directory.is_relative_to(root), "keep state outside both worktrees")
            sources[role] = integrate(role, root, base, revision, plan_dir / f"{role}.git")
            origins[role] = str(root)
        for role in ROLES:
            validate_worktree(Path(origins[role]), sources[role]["requested"])
        payload = {"target": "synthetic", "sources": sources}
        plan = {"id": identity(payload), **payload}
        write(plan_dir / "preflight.json", plan)
        destination = plans / plan["id"]
        if destination.exists():
            write(destination / "origins.json", origins)
        else:
            write(plan_dir / "origins.json", origins)
            os.rename(plan_dir, destination)
        return plan


def entry(directory, kind, key):
    require(ID.fullmatch(key), f"invalid {kind} ID")
    return directory / kind / key


def state_at(directory):
    path = directory / "state.json"
    return read(path) if path.exists() else {"generation": 0, "current": None, "previous": None, "pending": None}


def stage(args, directory, state):
    require(state["pending"] is None, "reconcile pending fixture operation first")
    plan_dir = entry(directory, "plans", args.preflight_id)
    plan = read(plan_dir / "preflight.json")
    require(identity({k: v for k, v in plan.items() if k != "id"}) == args.preflight_id,
            "preflight record digest mismatch")
    origins = read(plan_dir / "origins.json")
    for role in ROLES:
        validate_worktree(Path(origins[role]), plan["sources"][role]["requested"])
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
            require(build["mode"] in ("oci-identity", "oci-archive", "node-output", "vite-source"),
                    "unknown fixture artifact format")
            shutil.copyfile(artifact, target / role)
            require(digest(target / role) == build["sha256"], f"{role} artifact digest mismatch")
        staged = {"preflight": plan["id"], "generation": state["generation"], **receipt}
        result = {"id": identity(staged), **staged}
        write(target / "candidate.json", result)
        destination = records / result["id"]
        if not destination.exists():
            os.rename(target, destination)
        return result


def candidate(directory, key):
    root = entry(directory, "staged", key)
    result = read(root / "candidate.json")
    require(identity({k: v for k, v in result.items() if k != "id"}) == key, "staged record digest mismatch")
    for role in ROLES:
        require(digest(root / role) == result["builds"][role]["sha256"], f"stored {role} artifact digest mismatch")
    return result


def begin(args, path, state):
    require(state["pending"] is None, "reconcile pending fixture operation first")
    require(args.generation == state["generation"], "stale observed generation")
    rollback = args.command == "begin-rollback"
    target = state["previous"] if rollback else args.candidate_id
    require(target is not None and target != state["current"], "no different prior fixture candidate")
    approved = candidate(path.parent, target)
    require(rollback or approved["generation"] == state["generation"], "candidate requires new preflight and staging")
    if state["current"] is not None:
        current = candidate(path.parent, state["current"])
        require(all(approved[key] == current[key] for key in ("data", "schema")),
                "fixture transition requires the same data and schema identities")
        require(approved["slot"] != current["slot"], "stage the other fixture slot before switching")
    operation = {
        "kind": args.command, "generation": state["generation"], "from": state["current"],
        "to": target, "attempt": secrets.token_hex(16), "operator_uid": os.getuid(),
    }
    state["pending"] = {"id": identity(operation), **operation}
    write(path, state)
    return state


def reconcile(args, path, state):
    pending = state["pending"]
    require(pending is not None, "no pending fixture operation")
    receipt = read(args.observation)
    require(set(receipt) == {"operation", "candidate", "slot", "artifacts", "checks", "scope"},
            "unexpected observation fields")
    require(receipt["operation"] == pending["id"], "observation is for another operation")
    require(receipt["scope"] == "synthetic-loopback", "observation has an unexpected scope")
    observed = receipt["candidate"]
    require(observed is not None and observed in (pending["to"], pending["from"]),
            "unrecognized runtime observation; operation remains pending")
    approved = candidate(path.parent, observed)
    require(receipt["slot"] == approved["slot"], "observed fixture slot mismatch")
    artifacts = {role: approved["builds"][role]["sha256"] for role in ROLES}
    require(artifacts == receipt["artifacts"], "observed artifact identity mismatch")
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
    commands.add_parser("status")
    args = parser.parse_args()
    directory = args.state_dir.resolve()
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(directory.stat().st_uid == os.getuid() and not directory.stat().st_mode & 0o077,
            "state directory must be owned by the invoking user and private")
    with (directory / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = state_at(directory)
        if args.command == "preflight":
            result = preflight(args, directory)
        elif args.command == "stage":
            result = stage(args, directory, state)
        elif args.command in ("begin-admit", "begin-rollback"):
            result = begin(args, directory / "state.json", state)
        elif args.command == "reconcile":
            result = reconcile(args, directory / "state.json", state)
        else:
            result = state
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError) as error:
        print(f"DEV pair refused: {error}", file=sys.stderr)
        sys.exit(1)
