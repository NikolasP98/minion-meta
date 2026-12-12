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

    lease, ended = work / "fast-lease.json", work / "fast-lease-ended.json"
    # Manual start/stop and begin serialize through the same mutation mutex.
    mutex_path = "fast-mutation.lock" if action == "begin" else "fast-lease.lock"
    with (work / mutex_path).open("a") as mutex:
        fcntl.flock(mutex, fcntl.LOCK_EX)
        active = record(lease) if lease.exists() else None
        if action == "check":
            (token,) = supplied
            require((active is None and token == "") or
                    (active and active["nonce"] == token and active["scope"] == scope),
                    "private engine is owned by another transition")
            return
        expected, journal, nonce = supplied
        require(scope == expected and all(re.fullmatch(r"[0-9a-f]{64}", item) for item in (journal, nonce)),
                "transition is for a different engine or journal")
        intent = {"scope": scope, "journal": journal, "nonce": nonce}
        finished = record(ended) if ended.exists() else None
        if action == "begin":
            require(finished != intent, "private transition already settled")
            require(active in (None, intent), "private engine already has a transition")
            if active is None:
                persist(lease, intent)
            print(json.dumps(intent))
        elif action == "assert":
            require(active == intent, "private engine transition identity changed")
        elif action == "end":
            if finished == intent:
                return
            require(active in (None, intent), "private engine transition identity changed")
            if active == intent:
                os.replace(lease, ended)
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
