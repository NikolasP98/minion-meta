#!/usr/bin/env python3
"""Pack a private single-layer Gateway artifact for a pinned classic image store."""

import argparse
from hashlib import file_digest, sha256
import io
import json
from pathlib import Path
import re
import tarfile
import tempfile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def regular_member(name, data):
    info = tarfile.TarInfo(name)
    info.mode = 0o644
    info.size = len(data)
    return info


def add_bytes(archive, name, data):
    archive.addfile(regular_member(name, data), io.BytesIO(data))


def build_layer(archive, dist):
    root = tarfile.TarInfo("app/dist")
    root.type = tarfile.DIRTYPE
    root.mode = 0o755
    root.uid = root.gid = 1000
    archive.addfile(root)
    add_bytes(archive, "app/dist/.wh..wh..opq", b"")
    for file in sorted(dist.rglob("*")):
        relative = file.relative_to(dist)
        require(not any(part.startswith(".wh.") for part in relative.parts),
                "Gateway output contains a reserved layer marker")
        require(file.is_file() or file.is_dir(), "Gateway output has unsupported file type")
        require(not file.is_symlink(), "Gateway output has a symlink")
        info = archive.gettarinfo(str(file), arcname=f"app/dist/{relative.as_posix()}")
        info.uid = info.gid = 1000
        info.uname = info.gname = ""
        info.mtime = 0
        if info.isfile():
            with file.open("rb") as stream:
                archive.addfile(info, stream)
        else:
            archive.addfile(info)


def pack(args):
    data = json.loads(args.base_inspect.read_text())
    require(isinstance(data, list) and len(data) == 1, "inspect exactly one base image")
    base = data[0]
    require(base["Id"] == args.base_image and
            (base["Os"], base["Architecture"]) == ("linux", "arm64"),
            "expected the exact Linux ARM64 base image")
    config = dict(base["Config"])
    labels = dict(config["Labels"])
    require(labels["org.opencontainers.image.revision"] == args.base_revision,
            "base image source revision does not match")
    require(args.dist.is_dir() and (args.dist / "entry.js").is_file(), "Gateway dist is incomplete")
    build = json.loads((args.dist / "build-info.json").read_text())
    require(build["commit"] == args.revision, "Gateway output is for another source revision")
    layers = base["RootFS"]["Layers"]
    require(layers and all(re.fullmatch(r"sha256:[0-9a-f]{64}", layer) for layer in layers),
            "base image layer digests are invalid")
    labels["org.opencontainers.image.revision"] = args.revision
    config["Labels"] = labels

    with tempfile.TemporaryFile() as layer:
        with tarfile.open(fileobj=layer, mode="w") as output:
            build_layer(output, args.dist)
        size = layer.tell()
        layer.seek(0)
        digest = file_digest(layer, "sha256").hexdigest()
        platform = {"architecture": "arm64", "os": "linux"}
        image_config = json.dumps({
            **platform, "created": build["builtAt"], "config": config,
            "rootfs": {"type": "layers", "diff_ids": [*layers, f"sha256:{digest}"]},
        }, separators=(",", ":")).encode()
        image = sha256(image_config).hexdigest()
        config_name = f"{image}.json"
        manifest = [{
            "Config": config_name, "RepoTags": [],
            "Layers": [*(f"resident-{item[7:]}.tar" for item in layers), "candidate-layer.tar"],
        }]
        layer.seek(0)
        with args.archive.open("xb") as stream:
            with tarfile.open(fileobj=stream, mode="w") as output:
                add_bytes(output, "manifest.json", json.dumps(manifest).encode())
                add_bytes(output, config_name, image_config)
                entry = tarfile.TarInfo("candidate-layer.tar")
                entry.size = size
                output.addfile(entry, layer)

    with args.archive.open("rb") as stream:
        result = {
            "platform": "linux/arm64", "baseImageId": args.base_image, "baseRevision": args.base_revision,
            "imageId": f"sha256:{image}", "revision": args.revision, "layerSha256": digest,
            "archiveSha256": file_digest(stream, "sha256").hexdigest(), "archiveBytes": args.archive.stat().st_size,
        }
    print(json.dumps(result, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base-inspect", "dist", "archive"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    for name in ("base-image", "base-revision", "revision"):
        parser.add_argument(f"--{name}", required=True)
    args = parser.parse_args()
    for revision in (args.base_revision, args.revision):
        require(re.fullmatch(r"[0-9a-f]{40}", revision), "expected exact Git revisions")
    pack(args)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError) as error:
        raise SystemExit(f"ARM64 artifact refused: {error}") from None
