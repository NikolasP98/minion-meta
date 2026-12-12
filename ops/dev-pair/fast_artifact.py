"""Verify the one reviewed ARM64 dist artifact before any private engine import."""

import argparse
from contextlib import contextmanager
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tarfile
import tempfile

IMAGE = re.compile(r"sha256:[0-9a-f]{64}")
SHA = re.compile(r"[0-9a-f]{64}")
REV = re.compile(r"[0-9a-f]{40}")
APPROVAL = Path(__file__).with_name("fast-artifact-approval.json")
BUILD_KEYS = ("platform", "baseImageId", "baseRevision", "imageId", "revision",
              "layerSha256", "archiveSha256", "archiveBytes")
COMPRESSED_LIMIT = 32 * 1024 * 1024
ARCHIVE_LIMIT = 96 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], timeout=30)


def source_tree(root, base, revision):
    require(REV.fullmatch(base) and REV.fullmatch(revision), "expected full source revisions")
    require(Path(git(root, "rev-parse", "--show-toplevel").decode().rstrip("\n")) == root,
            "run at the Gateway worktree root")
    require(git(root, "rev-parse", "HEAD").strip() == revision.encode()
            and not git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all"),
            "expected clean exact Gateway worktree")
    require(subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", base, revision],
                           check=False, timeout=30).returncode == 0, "base is not an ancestor")
    require(git(root, "diff", "--name-only", "--no-renames", "-z", base, revision)
            == b"src/version.ts\0", "approved fast lane accepts only a version-source change")
    return git(root, "rev-parse", f"{revision}^{{tree}}").strip().decode()


def bounded_copy(reader, destination, count):
    remaining = count
    while remaining:
        block = reader.read(min(remaining, 1024 * 1024))
        require(block, "artifact is shorter than its approval")
        destination.write(block)
        remaining -= len(block)
    require(not reader.read(1), "artifact exceeds its approved size")
    destination.seek(0)


def digest(stream):
    value = file_digest(stream, "sha256").hexdigest()
    stream.seek(0)
    return value


def dist_layer(layer, approved):
    marker = "app/dist/.wh..wh..opq"
    seen = set()
    with tarfile.open(fileobj=layer, mode="r|") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            require(member.name == path.as_posix() and path.parts[:2] == ("app", "dist")
                    and ".." not in path.parts and member.name not in seen
                    and (member.isfile() or member.isdir()), "unexpected dist layer entry")
            require(not any(part.startswith(".wh.") for part in path.parts) or member.name == marker,
                    "unexpected dist whiteout")
            require(len(seen) < 12000, "dist entry limit exceeded")
            seen.add(member.name)
            if member.name == marker:
                require(member.isfile() and member.size == 0, "invalid opaque dist marker")
            if member.name == "app/dist":
                require(member.isdir(), "dist root must be a directory")
            if member.name == "app/dist/build-info.json":
                require(member.isfile() and member.size <= 16384
                        and json.load(archive.extractfile(member))["commit"] == approved["revision"],
                        "dist build revision mismatch")
    require({marker, "app/dist", "app/dist/build-info.json", "app/dist/entry.js"} <= seen,
            "incomplete replacement dist")


def inspect_archive(raw, approved, base):
    require(base["Id"] == approved["baseImageId"]
            and (base["Os"], base["Architecture"]) == ("linux", "arm64")
            and base["Config"]["Labels"]["org.opencontainers.image.revision"] == approved["baseRevision"],
            "resident ARM64 base identity mismatch")
    layers = base["RootFS"]["Layers"]
    require(layers and all(IMAGE.fullmatch(layer) for layer in layers), "invalid base layer chain")
    name = approved["imageId"].removeprefix("sha256:") + ".json"
    with tarfile.open(fileobj=raw, mode="r:") as outer:
        manifest, config, layer = outer.getmembers()
        require([(m.name, m.isfile()) for m in (manifest, config, layer)]
                == [("manifest.json", True), (name, True), ("candidate-layer.tar", True)]
                and manifest.size <= 16384 and config.size <= 65536, "unexpected Docker archive members")
        parents = [f"resident-{layer[7:]}.tar" for layer in layers]
        require(json.load(outer.extractfile(manifest)) ==
                [{"Config": name, "RepoTags": [], "Layers": [*parents, layer.name]}],
                "unexpected Docker manifest, tags or lineage")
        contents = outer.extractfile(config).read()
        require("sha256:" + sha256(contents).hexdigest() == approved["imageId"],
                "Docker image config digest mismatch")
        result = json.loads(contents)
        expected_config = json.loads(json.dumps(base["Config"]))
        expected_config["Labels"]["org.opencontainers.image.revision"] = approved["revision"]
        defaults = dict.fromkeys(("AttachStderr", "AttachStdin", "AttachStdout",
                                  "OpenStdin", "StdinOnce", "Tty"), False)
        defaults.update(Domainname="", Hostname="", Image="", User="", OnBuild=None, Volumes=None)
        for field, value in defaults.items():
            if field not in expected_config and result["config"].get(field) == value:
                result["config"].pop(field, None)
        require(result == {"architecture": "arm64", "os": "linux", "created": result["created"],
                           "config": expected_config, "rootfs": {"type": "layers",
                           "diff_ids": [*layers, "sha256:" + approved["layerSha256"]]}},
                "unexpected Docker config or parent diff IDs")
        stream = outer.extractfile(layer)
        require(digest(stream) == approved["layerSha256"], "replacement layer digest mismatch")
        dist_layer(stream, approved)


@contextmanager
def verified_archive(source, approved, base):
    require(approved["platform"] == "linux/arm64"
            and all(IMAGE.fullmatch(approved[key]) for key in ("baseImageId", "imageId"))
            and all(REV.fullmatch(approved[key]) for key in ("baseRevision", "revision", "sourceTree"))
            and all(SHA.fullmatch(approved[key]) for key in
                    ("archiveSha256", "layerSha256", "compressedSha256"))
            and 0 < approved["compressedBytes"] <= COMPRESSED_LIMIT
            and 0 < approved["archiveBytes"] <= ARCHIVE_LIMIT, "invalid bounded builder approval")
    with tempfile.TemporaryFile() as compressed, tempfile.TemporaryFile() as raw:
        fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as submitted:
            info = os.fstat(submitted.fileno())
            require(stat.S_ISREG(info.st_mode) and info.st_size == approved["compressedBytes"],
                    "unexpected compressed artifact type or size")
            bounded_copy(submitted, compressed, approved["compressedBytes"])
        require(digest(compressed) == approved["compressedSha256"], "compressed archive digest mismatch")
        with subprocess.Popen(["zstd", "-q", "-dc", "-T1", "--memory=96MB"],
                              stdin=compressed, stdout=subprocess.PIPE) as decoder:
            try:
                bounded_copy(decoder.stdout, raw, approved["archiveBytes"])
            except BaseException:
                decoder.kill()
                raise
            require(decoder.wait(timeout=15) == 0, "artifact decompression failed")
        require(digest(raw) == approved["archiveSha256"], "uncompressed archive digest mismatch")
        inspect_archive(raw, approved, base)
        compressed.seek(0)
        yield compressed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worktree", type=Path, required=True)
    parser.add_argument("--base", required=True)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    print(source_tree(args.worktree.resolve(strict=True), args.base, args.revision))
