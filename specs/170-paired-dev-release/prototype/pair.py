#!/usr/bin/env python3
"""Exercise DEV pair transitions against disposable local fixture state."""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile


CHECKS = {"schema", "ws_rpc", "hub_callback", "browser"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def is_digest(value):
    return re.fullmatch(r"sha256:[a-f0-9]{64}", value) is not None


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require_fields(value, names):
    require(isinstance(value, dict) and value.keys() == names, "missing or unexpected fields")


def validate_pair(pair, receipt, generation):
    require_fields(pair, {"channel", "hub", "gateway", "database"})
    require_fields(receipt, {"mode", "candidate", "prior_generation", "checks"})
    require(
        type(receipt["prior_generation"]) is int and receipt["prior_generation"] == generation,
        "stale candidate receipt",
    )
    require(pair["channel"] == "dev", "fixture channel must be DEV")
    hub, gateway, database = pair["hub"], pair["gateway"], pair["database"]
    require_fields(
        hub, {"commit", "build", "gateway_protocols", "required_methods", "callback_protocol"}
    )
    require_fields(gateway, {"commit", "build", "protocol", "methods", "hub_callback_protocols"})
    require_fields(database, {"target", "instance", "schema"})
    require(database["target"] == "local", "fixture database target must be local")
    require(is_digest(database["schema"]), "schema must have an exact fingerprint")
    require(
        re.fullmatch(r"qa-[a-z0-9-]+", database["instance"]),
        "fixture database instance must use a QA identity",
    )
    for component in (hub, gateway):
        require(re.fullmatch(r"[a-f0-9]{40}", component["commit"]), "invalid Git object ID")
        require(is_digest(component["build"]), "invalid build fingerprint")

    require(gateway["protocol"] in hub["gateway_protocols"], "gateway protocol incompatible")
    require(hub["callback_protocol"] in gateway["hub_callback_protocols"], "callback incompatible")
    require(set(hub["required_methods"]) <= set(gateway["methods"]), "gateway methods incompatible")

    envelope = {"pair": pair, "prior_generation": generation}
    encoded = json.dumps(envelope, sort_keys=True, separators=(",", ":")).encode()
    digest = "sha256:" + hashlib.sha256(encoded).hexdigest()
    # TODO(handoff): Use runtime adapters and authenticated evidence before any live promotion.
    # This fixture receipt binds test inputs only. See proposals/2026-12-12-paired-dev-release.md.
    require(
        receipt["mode"] == "synthetic"
        and receipt["candidate"] == digest
        and set(receipt["checks"]) == CHECKS,
        "synthetic receipt does not cover the exact pair, generation and required checks",
    )


def load_state(path):
    try:
        return read_json(path)
    except FileNotFoundError:
        return {"generation": 0, "current": None, "previous": None, "owner": None}


def save_state(path, state):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as out:
        temporary = Path(out.name)
        try:
            json.dump(state, out, sort_keys=True)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
            os.replace(temporary, path)
            directory_fd = os.open(path.parent, os.O_DIRECTORY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        finally:
            temporary.unlink(missing_ok=True)


def transition(args, state_file):
    args.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock_file = state_file.with_suffix(".lock")
    with lock_file.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = load_state(state_file)
        require(state["generation"] == args.generation, "stale generation")
        current = state["current"]
        if args.command == "rollback-fixture":
            pair = state["previous"]
            require(pair is not None, "no previous verified fixture pair")
            require(
                pair["database"]["instance"] == current["database"]["instance"],
                "previous database instance needs external retention proof",
            )
        else:
            pair = read_json(args.pair)
            validate_pair(pair, read_json(args.receipt), state["generation"])

        if pair == current:
            return state

        if current and pair["database"]["instance"] == current["database"]["instance"]:
            require(
                pair["database"]["schema"] == current["database"]["schema"],
                "in-place schema change would strand rollback",
            )

        updated = {
            "generation": state["generation"] + 1,
            "owner": args.owner,
            "transition": args.command,
            "current": pair,
            "previous": current,
        }
        save_state(state_file, updated)
        return updated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status")
    promote = commands.add_parser("promote-fixture")
    promote.add_argument("pair", type=Path)
    promote.add_argument("receipt", type=Path)
    rollback = commands.add_parser("rollback-fixture")
    for command in (promote, rollback):
        command.add_argument("--generation", type=int, required=True)
        command.add_argument("--owner", required=True)
    args = parser.parse_args()

    state_file = args.state_dir / "fixture-state.json"
    try:
        state = (
            load_state(state_file)
            if args.command == "status"
            else transition(args, state_file)
        )
    except (KeyError, TypeError, ValueError, OSError) as error:
        print(f"Fixture transition refused: {error}", file=sys.stderr)
        return 1
    print(json.dumps(state, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
