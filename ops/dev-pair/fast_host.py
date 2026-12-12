"""Own one durable fast transition for the disposable Protopi engine."""

import fcntl
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys

from protopi_engine import WORK, private_work, record, verify
from fast_artifact import APPROVAL, verified_archive


def require(condition, message):
    if not condition:
        raise ValueError(message)


def handle(action, supplied, work=WORK):
    private_work()
    verify()
    scope = record(work / "engine-scope.json")["id"]
    lease = work / "fast-lease.json"
    # Callers of check already hold the mutation mutex. Acquisition shares it
    # with old manual slot tools, so it cannot race an already-started write.
    mutex_path = "fast-mutation.lock" if action == "begin" else "fast-lease.lock"
    with (work / mutex_path).open("a") as mutex:
        fcntl.flock(mutex, fcntl.LOCK_EX)
        active = record(lease) if lease.exists() else None
        if action == "begin":
            expected, journal = supplied
            require(scope == expected and re.fullmatch(r"[0-9a-f]{64}", journal),
                    "transition is for a different engine or journal")
            require(active is None, "private engine already has a transition")
            active = {"scope": scope, "journal": journal, "token": secrets.token_hex(32)}
            descriptor = os.open(lease, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "w") as out:
                json.dump(active, out)
                out.flush()
                os.fsync(out.fileno())
            directory = os.open(work, os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
            print(json.dumps(active))
        elif action == "check":
            (token,) = supplied
            require((active is None and token == "") or
                    (active and active["token"] == token and active["scope"] == scope),
                    "private engine is owned by another transition")
        elif action in ("assert", "end"):
            token, journal = supplied
            require(active == {"scope": scope, "journal": journal, "token": token},
                    "private engine transition identity changed")
            if action == "end":
                lease.unlink()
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
