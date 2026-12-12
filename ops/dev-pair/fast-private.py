#!/usr/bin/env python3
"""Admit a previously built Gateway delta into an owned synthetic Protopi pair."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import time

HOST = "nikolas@protopi"
ROOT = "/home/nikolas/.local/state/minion-item136-s1-protopi"
HELPER = f"{ROOT}/gateway-fixture.sh"
DOCKER = ("docker", "--host", f"unix://{ROOT}/engine.sock")
SSH_OPTIONS = ("-F", "/dev/null", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes")
IMAGE = re.compile(r"sha256:[a-f0-9]{64}")
SHA = re.compile(r"[a-f0-9]{64}")
REV = re.compile(r"[a-f0-9]{40}")
RECEIVE_ARCHIVE = """
set -eu
umask 077
temporary=$(mktemp "$1.partial.XXXXXX")
trap 'rm -- "$temporary"' EXIT
cat >"$temporary"
actual=$(sha256sum "$temporary")
test "${actual%% *}" = "$2"
ln "$temporary" "$1"
"""


def require(condition, message):
    if not condition:
        raise ValueError(message)


@contextmanager
def phase(name):
    start = time.monotonic_ns()

    def log(**fields):
        print(json.dumps({"phase": name, "utc": datetime.now(timezone.utc).isoformat(), **fields}),
              file=sys.stderr, flush=True)

    log(event="start")
    try:
        yield
    except BaseException:
        log(event="failed", seconds=(time.monotonic_ns() - start) / 1e9)
        raise
    log(event="end", seconds=(time.monotonic_ns() - start) / 1e9)


def run(*args, timeout=180, **kwargs):
    return subprocess.check_output([str(arg) for arg in args], text=True, timeout=timeout, **kwargs).strip()


def host(*args, **kwargs):
    return run("ssh", *SSH_OPTIONS, HOST, shlex.join([str(arg) for arg in args]), **kwargs)


def hash_file(path):
    with path.open("rb") as data:
        return file_digest(data, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text())


def write(path, data):
    path.write_text(json.dumps(data, sort_keys=True) + "\n")


def details(image):
    return host(*DOCKER, "image", "inspect", "-f",
                '{{.Id}} {{.Os}}/{{.Architecture}} {{index .Config.Labels "org.opencontainers.image.revision"}}',
                image)


def artifact(args):
    provenance = read(args.artifact / "provenance.json")
    require(provenance["platform"] == "linux/arm64", "expected a Linux ARM64 artifact")
    for key in ("baseImageId", "imageId"):
        require(IMAGE.fullmatch(provenance[key]), "expected an exact image ID")
    for key in ("baseRevision", "revision"):
        require(REV.fullmatch(provenance[key]), "expected an exact source revision")
    digest, filename = (args.artifact / "candidate.tar.zst.sha256").read_text().split()
    archive = args.artifact / "candidate.tar.zst"
    require(filename == archive.name and SHA.fullmatch(digest) and hash_file(archive) == digest,
            "compressed artifact checksum mismatch")
    return provenance, archive, digest


def cache_image(provenance, archive, digest):
    image = provenance["imageId"]
    expected = f"{image} linux/arm64 {provenance['revision']}"
    with phase("image-cache-check"):
        require(details(provenance["baseImageId"]) ==
                f"{provenance['baseImageId']} linux/arm64 {provenance['baseRevision']}",
                "the exact base is missing from the private engine")
        names = host(*DOCKER, "image", "ls", "--no-trunc", "--format", "{{.ID}}").splitlines()
        if image in names:
            require(details(image) == expected, "resident image identity mismatch")
            print("compile=skipped package=skipped transfer=skipped image_load=skipped", file=sys.stderr)
            return
    remote = f"{ROOT}/delta-{digest}.tar.zst"
    test = host("sh", "-c", 'if [ -f "$1" ]; then sha256sum "$1"; fi', "fixture", remote)
    if test:
        require(test.split()[0] == digest, "cached transfer has the wrong checksum")
    else:
        with phase("transfer"):
            print(f"transfer_bytes={archive.stat().st_size}", file=sys.stderr)
            with archive.open("rb") as stream:
                host("sh", "-c", RECEIVE_ARCHIVE, "fixture", remote, digest,
                     stdin=stream, timeout=150)
            require(host("sha256sum", remote).split()[0] == digest, "incoming transfer checksum mismatch")
    with phase("image-load"):
        host("systemd-run", "--user", "--scope", "--quiet", "--slice=item136protopi.slice",
             "timeout", "60", *DOCKER, "image", "load", "-i", remote, timeout=70)
        require(details(image) == expected, "loaded image identity mismatch")


def start(candidate, image):
    slot = candidate["slot"]
    require(slot in ("a", "b") and IMAGE.fullmatch(image), "invalid candidate runtime")
    revision = candidate["builds"]["gateway"]["revision"]
    require(REV.fullmatch(revision), "invalid candidate revision")
    with phase("gateway-start"):
        host("systemd-run", "--user", "--quiet", "--collect", f"--unit=item136-fast-slot-{slot}",
             "--slice=item136protopi.slice", "--property=RuntimeMaxSec=1200s",
             HELPER, slot, image, revision)
        for _ in range(36):
            try:
                proof = json.loads(host(HELPER, "proof", slot, timeout=6, stderr=subprocess.DEVNULL))
            except subprocess.CalledProcessError:
                time.sleep(.5)
                continue
            require((proof["image_id"], proof["revision"]) == (image, revision),
                    "Gateway readiness came from another artifact")
            return proof
        raise ValueError("Gateway did not expose its own socket in time")


def main(args):
    tools = args.pair_tools.resolve(strict=True)
    state_dir = args.state_dir.resolve(strict=True)

    def pair(*command):
        return json.loads(run(tools / "pair.py", "--state-dir", state_dir, *command))

    def staged(identifier):
        require(SHA.fullmatch(identifier), "invalid staged identity")
        return state_dir / "staged" / identifier / "candidate.json"

    require(state_dir.stat().st_uid == os.getuid() and not state_dir.stat().st_mode & 0o077,
            "expected a private fixture journal")
    with (state_dir / "fast-deploy.lock").open("a") as lease:
        fcntl.flock(lease.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        with phase("worktree-preflight"):
            route = read(args.bridge / "route.json")
            require(route["backend"] == "protopi" and host(HELPER, "engine-scope") == route["scope_id"]
                    and host(HELPER, "target-peers") == "minion-hub-item136-s1",
                    "this command requires the same owned synthetic Protopi fixture")
            before = pair("status")
            require(before["generation"] == args.generation and before["current"] and before["pending"] is None,
                    "expected a verified incumbent generation with no pending operation")
            current = read(staged(before["current"]))
            if args.action == "apply":
                provenance, archive, digest = artifact(args)
                gateway = Path.cwd().resolve()
                require(run("git", "rev-parse", "--show-toplevel") == str(gateway)
                        and run("git", "rev-parse", "HEAD") == provenance["revision"],
                        "run from the artifact's exact Gateway worktree")
                paths = run("git", "diff", "--name-only", provenance["baseRevision"], "HEAD").splitlines()
                require(paths and all(path.startswith("src/") for path in paths),
                        "fast artifact requires a Gateway source-only change")
                hub = current["builds"]["hub"]
                plan = pair("preflight", "--gateway-worktree", gateway, "--gateway-base", provenance["baseRevision"],
                            "--gateway-revision", provenance["revision"], "--hub-worktree", args.hub_worktree,
                            "--hub-base", hub["revision"], "--hub-revision", hub["revision"])
        with tempfile.TemporaryDirectory(dir=state_dir) as temporary:
            root = Path(temporary)
            if args.action == "apply":
                cache_image(provenance, archive, digest)
                with phase("stage"):
                    descriptor, inputs = root / "gateway", root / "inputs.json"
                    write(descriptor, {name: provenance[name] for name in ("imageId", "platform", "revision")})
                    write(inputs, {"target": "synthetic", "slot": "b" if current["slot"] == "a" else "a",
                                   "data": current["data"], "schema": current["schema"],
                                   "builds": {"hub": hub, "gateway": {"mode": "oci-identity",
                                       "sha256": hash_file(descriptor), "revision": provenance["revision"]}}})
                    approved = pair("stage", "--preflight-id", plan["id"], "--inputs", inputs,
                                    "--gateway-artifact", descriptor, "--hub-artifact", args.hub_artifact)
                    pending = pair("begin-admit", "--candidate-id", approved["id"], "--generation", args.generation)
            else:
                with phase("stage-rollback"):
                    require(before["previous"] is not None, "no verified rollback candidate")
                    approved = read(staged(before["previous"]))
                    pending = pair("begin-rollback", "--generation", args.generation)

            pending_file, observation = root / "pending.json", root / "observation.json"
            write(pending_file, pending)
            with phase("slot-stop"):
                host(HELPER, "stop", current["slot"], timeout=70)
            image = read(staged(approved["id"]).with_name("gateway"))["imageId"]
            gateway_ready = start(approved, image)
            with phase("authenticated-pair"):
                observed = json.loads(run(tools / "observe-fixture.py", pending_file, staged(approved["id"]),
                                          args.seed, args.bridge, timeout=150))
                require(observed["runtime"]["before"]["gateway"]["container_id"] == gateway_ready["container_id"],
                        "Gateway was replaced after readiness")
                if args.expect_version:
                    lines = run(tools / "verify-slot.sh", args.bridge, args.seed, approved["slot"],
                                pending["pending"]["id"], timeout=95).splitlines()
                    browser = json.loads(lines[-1])
                    require(any(row["method"] == "connect" and row["ok"] and
                                row.get("version") == args.expect_version for row in browser["trace"]),
                            "authenticated Gateway did not report the expected version")
                    require(json.loads(host(HELPER, "proof", approved["slot"])) == gateway_ready,
                            "Gateway was replaced during version proof")
                    write(args.evidence / "version.json",
                          {"operation": pending["pending"]["id"], "authenticatedVersion": args.expect_version})
                write(observation, observed)
                write(args.evidence / "observation.json", observed)
                result = pair("reconcile", "--observation", observation)
                require(result["current"] == approved["id"], "fixture candidate was not admitted")
            print(json.dumps({"generation": result["generation"], "current": result["current"], "image": image}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("apply", "rollback"))
    for name in ("pair-tools", "state-dir", "bridge", "seed", "evidence"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    for name in ("artifact", "hub-worktree", "hub-artifact"):
        parser.add_argument(f"--{name}", type=Path)
    parser.add_argument("--generation", type=int, required=True)
    parser.add_argument("--expect-version")
    args = parser.parse_args()
    try:
        if args.action == "apply":
            require(args.artifact and args.hub_worktree and args.hub_artifact, "apply requires both source artifacts")
        require(args.evidence.is_dir() and args.evidence.stat().st_uid == os.getuid()
                and not args.evidence.stat().st_mode & 0o077
                and not any(args.evidence.iterdir()), "use an empty private evidence directory")
        with phase(args.action):
            main(args)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        raise SystemExit(f"fast private deploy refused: {error}") from None
