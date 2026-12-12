#!/usr/bin/env python3
"""Admit a previously built Gateway delta into an owned synthetic Protopi pair."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import subprocess
import sys
import tempfile
import time
from uuid import UUID

from fast_artifact import APPROVAL, source_tree, verified_archive
from fast_host import persist
from fixture_routes import remote_callback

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


def verified_image(descriptor):
    image, revision = descriptor["imageId"], descriptor["revision"]
    require(IMAGE.fullmatch(image) and REV.fullmatch(revision)
            and descriptor["platform"] == "linux/arm64", "invalid staged image descriptor")
    require(details(image) == f"{image} linux/arm64 {revision}", "required exact image is missing")
    return image


def cache_image(approved, archive, token):
    image = approved["imageId"]
    digest = approved["compressedSha256"]
    with phase("image-cache-check"):
        names = host(*DOCKER, "image", "ls", "--no-trunc", "--format", "{{.ID}}").splitlines()
        if image in names:
            verified_image(approved)
            return
    remote = f"{ROOT}/delta-{digest}.tar.zst"
    test = host("sh", "-c", 'if [ -f "$1" ]; then sha256sum "$1"; fi', "fixture", remote)
    if test:
        require(test.split()[0] == digest, "cached transfer has the wrong checksum")
    else:
        with phase("transfer"):
            print(f"transfer_bytes={approved['compressedBytes']}", file=sys.stderr)
            host("sh", "-c", RECEIVE_ARCHIVE, "fixture", remote, digest, stdin=archive, timeout=150)
    with phase("image-load"):
        host("env", f"MINION_FIXTURE_TRANSITION={token}", HELPER, "fast-import", digest, timeout=80)
        verified_image(approved)


def start(candidate, image, token):
    slot = candidate["slot"]
    require(slot in ("a", "b") and IMAGE.fullmatch(image), "invalid candidate runtime")
    revision = candidate["builds"]["gateway"]["revision"]
    require(REV.fullmatch(revision), "invalid candidate revision")
    with phase("gateway-start"):
        host("systemd-run", "--user", "--quiet", "--collect", f"--unit=item136-fast-slot-{slot}",
             "--slice=item136protopi.slice", "--property=RuntimeMaxSec=1200s",
             f"--setenv=MINION_FIXTURE_TRANSITION={token}", HELPER, slot, image, revision)
        deadline = time.monotonic() + 32
        while time.monotonic() < deadline:
            try:
                proof = json.loads(host(HELPER, "proof", slot, timeout=6, stderr=subprocess.DEVNULL))
            except subprocess.CalledProcessError:
                time.sleep(.5)
                continue
            require((proof["image_id"], proof["revision"]) == (image, revision),
                    "Gateway readiness came from another artifact")
            result = json.loads(host(HELPER, "fast-ready", slot, proof["container_id"], timeout=10))
            if result == {"status": "starting"}:
                time.sleep(.5)
                continue
            require(result["status"] == "authenticated" and result.get("version")
                    and json.loads(host(HELPER, "proof", slot, timeout=6)) == proof,
                    "Gateway changed during authenticated readiness")
            return proof
        raise ValueError("Gateway did not prove authenticated health before its readiness deadline")


def stop(slot, runtime, token):
    container = runtime["container_id"]
    require(SHA.fullmatch(container), "invalid running container ID")
    host("env", f"MINION_FIXTURE_TRANSITION={token}", HELPER, "stop", slot, container, timeout=70)


def same_launch(actual, expected):
    return all(actual[key] == expected[key] for key in ("gateway", "hub", "data", "schema", "routes"))


def validate_seed(path):
    seed = read(path)
    require(seed["project"] == "minion-hub-item136-s1" and len(seed["fixtures"]) == 2,
            "expected the synthetic two-slot seed receipt")
    require({(item["slot"], item["port"]) for item in seed["fixtures"]} == {("a", 18891), ("b", 18892)},
            "synthetic seed slots differ")
    for field in ("org", "actor", "gateway"):
        require(len({UUID(item[field]) for item in seed["fixtures"]}) == 2, "synthetic seed IDs overlap")


def main(args):
    tools = args.pair_tools.resolve(strict=True)
    require(tools == Path(__file__).resolve().parent, "use the trusted paired instructions beside this CLI")
    state_dir = args.state_dir.resolve(strict=True)

    def pair(*command):
        return json.loads(run(tools / "pair.py", "--state-dir", state_dir, *command))

    def staged(identifier):
        require(SHA.fullmatch(identifier), "invalid staged identity")
        return state_dir / "staged" / identifier / "candidate.json"

    def descriptor(identifier):
        value = staged(identifier).with_name("gateway")
        candidate = read(staged(identifier))
        require(hash_file(value) == candidate["builds"]["gateway"]["sha256"],
                "staged image descriptor changed")
        return read(value)

    def readback(slot, operation):
        return json.loads(run(tools / "runtime-readback.py", args.bridge, operation, slot))

    def probe(candidate, pending, root, expected):
        evidence = root / "observation.json"
        pending_file = root / "pending.json"
        write(pending_file, pending)
        observed = json.loads(run(tools / "observe-fixture.py", pending_file, staged(candidate["id"]),
                                  args.seed, args.bridge, timeout=150))
        require(observed["runtime"]["before"]["gateway"] == expected,
                "Gateway was replaced after readiness")
        if args.expect_version:
            lines = run(tools / "verify-slot.sh", args.bridge, args.seed, candidate["slot"],
                        pending["pending"]["id"], timeout=95).splitlines()
            browser = json.loads(lines[-1])
            require(any(row["method"] == "connect" and row["ok"]
                        and row.get("version") == args.expect_version for row in browser["trace"]),
                    "authenticated Gateway did not report the expected version")
            require(same_launch(readback(candidate["slot"], pending["pending"]["id"]),
                                observed["runtime"]["after"]), "runtime changed during version proof")
            write(args.evidence / "version.json",
                  {"operation": pending["pending"]["id"], "authenticatedVersion": args.expect_version})
        write(evidence, observed)
        write(args.evidence / "observation.json", observed)
        settled = pair("reconcile", "--observation", evidence)
        require(settled["current"] == candidate["id"], "fixture candidate was not admitted")
        return settled

    require(state_dir.stat().st_uid == os.getuid() and not state_dir.stat().st_mode & 0o077,
            "expected a private fixture journal")
    with (state_dir / "fast-deploy.lock").open("a") as mutex, tempfile.TemporaryDirectory(dir=state_dir) as tmp:
        fcntl.flock(mutex.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        root = Path(tmp)
        lease_file = state_dir / "fast-transition.json"
        with phase("worktree-preflight"):
            route = read(args.bridge / "route.json")
            scope = route["scope_id"]
            require(route["backend"] == "protopi" and host(HELPER, "engine-scope") == scope
                    and host(HELPER, "target-peers") == "minion-hub-item136-s1",
                    "this command requires the same owned synthetic Protopi fixture")
            validate_seed(args.seed)
            before = pair("status")
            require(before["generation"] == args.generation and before["current"],
                    "expected a verified incumbent generation")
            current = read(staged(before["current"]))
            current_image = verified_image(descriptor(current["id"]))
            info = state_dir.stat()
            journal = sha256(f"{state_dir}:{info.st_dev}:{info.st_ino}".encode()).hexdigest()
            if args.action == "recover":
                require(lease_file.exists(), "no recoverable private transition")
                lease = read(lease_file)
                require(lease["scope"] == scope and lease["journal"] == journal,
                        "lease is for a different engine or journal")
                receipt_args = scope, journal, lease["nonce"]
                if before["pending"] is None:
                    # A lost acquire or end reply creates no pending runtime
                    # transition. Reconcile the exact recorded client intent.
                    host(HELPER, "fast-lease", "end", *receipt_args)
                    lease_file.unlink()
                    print(json.dumps({"generation": before["generation"], "current": before["current"],
                                      "image": current_image}))
                    return
                host(HELPER, "fast-lease", "assert", *receipt_args)
            else:
                require(before["pending"] is None, "reconcile the existing private transition first")
                if lease_file.exists():
                    lease = read(lease_file)
                    require(lease["scope"] == scope and lease["journal"] == journal,
                            "lease is for a different engine or journal")
                else:
                    lease = {"scope": scope, "journal": journal, "nonce": secrets.token_hex(32)}
                    persist(lease_file, lease)
                receipt_args = scope, journal, lease["nonce"]
                acquired = json.loads(host(HELPER, "fast-lease", "begin", *receipt_args))
                require(acquired == lease, "private engine lease differs from client intent")
        token = lease["nonce"]
        pending = before if args.action == "recover" else None
        try:
            if args.action == "recover":
                other = read(staged(pending["pending"]["to"]))
                operation = pending["pending"]["id"]
                # A still-running candidate can be stopped only after full owned
                # readback identifies it as the alternate from this operation.
                status = json.loads(host(HELPER, "fast-slot-status", other["slot"]))
                if status["container"]:
                    alternate = readback(other["slot"], operation)
                    require(alternate["gateway"]["container_id"] == status["container"]
                            and alternate["gateway"]["image_id"] == verified_image(descriptor(other["id"]))
                            and alternate["data"] == current["data"] and alternate["schema"] == current["schema"],
                            "alternate identity is uncertain, leaving admission pending")
                    stop(other["slot"], alternate["gateway"], token)
                else:
                    require(status["settled"], "alternate launch is still outstanding")
                status = json.loads(host(HELPER, "fast-slot-status", current["slot"]))
                if status["container"]:
                    proof = readback(current["slot"], operation)["gateway"]
                    require(proof["container_id"] == status["container"]
                            and proof["image_id"] == current_image, "running recovery image mismatch")
                else:
                    require(status["settled"], "incumbent launch is still outstanding")
                    proof = start(current, current_image, token)
                result = probe(current, pending, root, proof)
                image = current_image
            else:
                with phase("incumbent-preflight"):
                    last = before["last_observation"]
                    require(last["candidate"] == current["id"], "missing verified incumbent observation")
                    incumbent = readback(current["slot"], journal)
                    require(same_launch(incumbent, last["runtime"]["after"]),
                            "incumbent launch, route or data changed before transition")
                    smoke = run(tools / "verify-slot.sh", args.bridge, args.seed, current["slot"], journal, timeout=95)
                    browser = json.loads(smoke.splitlines()[-1])
                    require(any(row["method"] == "connect" and row["ok"] for row in browser["trace"]),
                            "incumbent authenticated browser connection failed")
                    seed_digest = hash_file(args.seed)
                    other_slot = "b" if current["slot"] == "a" else "a"
                    remote_callback(args.bridge, other_slot)
                    empty = json.loads(host(HELPER, "fast-slot-status", other_slot))
                    require(empty == {"container": None, "settled": True}, "alternate slot is occupied")
                if args.action == "apply":
                    approved = read(APPROVAL)
                    gateway = Path.cwd().resolve()
                    require(source_tree(gateway, approved["baseRevision"], approved["revision"]) ==
                            approved["sourceTree"], "source tree differs from reviewed builder record")
                    hub = current["builds"]["hub"]
                    plan = pair("preflight", "--gateway-worktree", gateway,
                                "--gateway-base", approved["baseRevision"], "--gateway-revision",
                                approved["revision"], "--hub-worktree", args.hub_worktree,
                                "--hub-base", hub["revision"], "--hub-revision", hub["revision"])
                    source = plan["sources"]["gateway"]
                    require((source["integrated"], source["tree"], source["paths"]) ==
                            (approved["revision"], approved["sourceTree"], ["src/version.ts"]),
                            "integrated source differs from the approved version tree")
                    base, = json.loads(host(*DOCKER, "image", "inspect", approved["baseImageId"]))
                    with phase("artifact-validation"):
                        with verified_archive(args.artifact / "candidate.tar.zst", approved, base) as archive:
                            cache_image(approved, archive, token)
                    with phase("stage"):
                        image_id, inputs = root / "gateway", root / "inputs.json"
                        write(image_id, {key: approved[key] for key in ("imageId", "platform", "revision")})
                        write(inputs, {"target": "synthetic", "slot": other_slot,
                                       "data": current["data"], "schema": current["schema"],
                                       "builds": {"hub": hub, "gateway": {"mode": "oci-identity",
                                       "sha256": hash_file(image_id), "revision": approved["revision"]}}})
                        target = pair("stage", "--preflight-id", plan["id"], "--inputs", inputs,
                                      "--gateway-artifact", image_id, "--hub-artifact", args.hub_artifact)
                    begin = ("begin-admit", "--candidate-id", target["id"])
                else:
                    require(before["previous"], "no verified rollback candidate")
                    target = read(staged(before["previous"]))
                    begin = ("begin-rollback",)
                image = verified_image(descriptor(target["id"]))
                require(target["slot"] == other_slot and target["data"] == current["data"]
                        and target["schema"] == current["schema"], "unsafe alternate slot or data")
                require(hash_file(args.seed) == seed_digest
                        and same_launch(readback(current["slot"], journal), incumbent),
                        "incumbent or fixture seed changed before stop")
                remote_callback(args.bridge, other_slot)
                pending = pair(*begin, "--generation", args.generation)
                with phase("slot-stop"):
                    stop(current["slot"], incumbent["gateway"], token)
                proof = start(target, image, token)
                with phase("authenticated-pair"):
                    result = probe(target, pending, root, proof)
            print(json.dumps({"generation": result["generation"], "current": result["current"], "image": image}))
        finally:
            # Read the durable journal even if the reply to begin/reconcile was lost.
            state = pair("status")
            if state["pending"] is None:
                host(HELPER, "fast-lease", "end", *receipt_args)
                lease_file.unlink()
            else:
                print("Private transition is pending. Run recover with the same journal and generation.",
                      file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("apply", "rollback", "recover"))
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
