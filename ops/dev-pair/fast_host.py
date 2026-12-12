"""Own one durable fast transition for the disposable Protopi engine."""

import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from contextlib import ExitStack

from protopi_engine import WORK, private_work, record, verify
from fast_artifact import APPROVAL, verified_archive


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sync_dir(work):
    directory = os.open(work, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def persist(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as out:
        json.dump(value, out, sort_keys=True)
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, path)
    sync_dir(path.parent)


def handle(action, supplied, work=WORK, clock=time.monotonic_ns):
    private_work()
    verify()
    scope = record(work / "engine-scope.json")["id"]
    if action in ("arm-expiry", "expired"):
        slot, container, lifetime = supplied
        require(slot in ("a", "b") and re.fullmatch(r"[0-9a-f]{64}", container),
                "invalid slot expiry identity")
        expiry = work / f"fast-slot-{slot}-expiry.json"
        if action == "arm-expiry":
            require(lifetime.isdecimal() and 1 <= int(lifetime) <= 1200, "invalid slot lifetime")
            persist(expiry, {"scope": scope, "container": container,
                             "deadline_ns": clock() + int(lifetime) * 10**9})
        else:
            receipt = record(expiry)
            require(receipt["scope"] == scope and receipt["container"] == container
                    and clock() >= receipt["deadline_ns"], "slot expiry is early or belongs to another launch")
        return

    lease = work / "fast-lease.json"
    with ExitStack() as held:
        # Acquisition also excludes slot mutations. All lease-state reads
        # and writes use the same second lock, in this order.
        if action == "begin":
            mutation = held.enter_context((work / "fast-mutation.lock").open("a"))
            fcntl.flock(mutation, fcntl.LOCK_EX)
        mutex = held.enter_context((work / "fast-lease.lock").open("a"))
        fcntl.flock(mutex, fcntl.LOCK_EX)
        active = record(lease) if lease.exists() else None
        closed = work / "fast-closed-nonces"
        if not closed.exists():
            closed.mkdir(mode=0o700)
            sync_dir(work)
        if action == "check":
            (token,) = supplied
            require((active is None and token == "") or
                    (active and active["nonce"] == token and active["scope"] == scope
                     and not (closed / active["nonce"]).exists()),
                    "private engine is owned by another transition")
            return
        expected, journal, nonce = supplied
        require(scope == expected and all(re.fullmatch(r"[0-9a-f]{64}", item) for item in (journal, nonce)),
                "transition is for a different engine or journal")
        intent = {"scope": scope, "journal": journal, "nonce": nonce}
        terminal = closed / nonce
        if action == "begin":
            require(not terminal.exists(), "private transition already settled")
            require(active in (None, intent), "private engine already has a transition")
            if active is None:
                persist(lease, intent)
            print(json.dumps(intent))
        elif action == "assert":
            require(active == intent and not terminal.exists(), "private engine transition identity changed")
        elif action == "end":
            prior = record(terminal) if terminal.exists() else None
            require(prior in (None, intent)
                    and (active is None or active["nonce"] != nonce or active == intent),
                    "private engine transition identity changed")
            if prior is None:
                persist(terminal, intent)
            if active == intent:
                lease.unlink()
                sync_dir(work)
        else:
            raise ValueError("unknown private engine transition action")


def load(digest):
    token = os.environ.get("MINION_FIXTURE_TRANSITION", "")
    require(token, "image import requires a private lease")
    handle("check", (token,))
    docker = ("docker", "--host", f"unix://{WORK}/engine.sock", "--config", str(WORK / "docker-config"))
    approved = record(APPROVAL)
    require(digest == approved["compressedSha256"], "import is outside reviewed builder approval")
    base, = json.loads(subprocess.check_output([*docker, "image", "inspect", approved["baseImageId"]],
                                               timeout=15, text=True))
    with verified_archive(WORK / f"delta-{digest}.tar.zst", approved, base) as archive:
        subprocess.run([*docker, "image", "load"], stdin=archive, timeout=55, check=True)


def main():
    try:
        if sys.argv[1] == "load":
            load(sys.argv[2])
        else:
            handle(sys.argv[1], sys.argv[2:])
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as error:
        raise SystemExit(f"private engine transition refused: {error}") from None


if __name__ == "__main__":
    main()
