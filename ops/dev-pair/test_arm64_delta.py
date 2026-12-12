import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parent
BASE_IMAGE = "sha256:" + "a" * 64
BASE_REV = "b" * 40
REVISION = "c" * 40
DIFF = "sha256:" + "d" * 64


class Arm64DeltaTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.dist = self.root / "dist"
        self.dist.mkdir()
        (self.dist / "entry.js").write_text("export const version = 'fixture-only';\n")
        (self.dist / "build-info.json").write_text(json.dumps({
            "commit": REVISION, "builtAt": "2026-12-12T00:00:00Z",
        }))
        self.base = self.root / "base.json"
        self.base.write_text(json.dumps([{
            "Id": BASE_IMAGE, "Os": "linux", "Architecture": "arm64",
            "Config": {"Labels": {"org.opencontainers.image.revision": BASE_REV}, "Entrypoint": ["node"]},
            "RootFS": {"Layers": [DIFF]},
        }]))
        self.archive = self.root / "image.tar"

    def build(self, revision):
        return subprocess.run([
            sys.executable, "-B", str(TOOLS / "arm64-delta.py"), "--base-inspect", str(self.base),
            "--base-image", BASE_IMAGE, "--base-revision", BASE_REV, "--revision", revision,
            "--dist", str(self.dist), "--archive", str(self.archive),
        ], check=False, capture_output=True, text=True)

    def test_output_replaces_dist_and_uses_existing_base_layer(self):
        outcome = self.build(REVISION)
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        receipt = json.loads(outcome.stdout)
        with tarfile.open(self.archive) as outer:
            manifest, = json.load(outer.extractfile("manifest.json"))
            self.assertEqual(len(outer.getnames()), 3)
            self.assertTrue(manifest["Layers"][0].startswith("resident-"))
            config = outer.extractfile(manifest["Config"]).read()
            self.assertEqual(receipt["imageId"], f"sha256:{hashlib.sha256(config).hexdigest()}")
            layer = outer.extractfile(manifest["Layers"][1]).read()
            self.assertEqual(receipt["layerSha256"], hashlib.sha256(layer).hexdigest())
            self.assertEqual(json.loads(config)["rootfs"]["diff_ids"], [DIFF, "sha256:" + receipt["layerSha256"]])
            with tarfile.open(fileobj=io.BytesIO(layer)) as contents:
                self.assertIn("app/dist/.wh..wh..opq", contents.getnames())
                self.assertIn("app/dist/entry.js", contents.getnames())

    def test_other_revision_is_refused_before_writing_an_archive(self):
        result = self.build("1" * 40)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("another source revision", result.stderr)
        self.assertFalse(self.archive.exists())
