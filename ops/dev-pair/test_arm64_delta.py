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

    def test_bounded_reviewed_bytes_and_exact_manifest(self):
        from fast_artifact import verified_archive

        result = self.build(REVISION)
        self.assertEqual(result.returncode, 0, result.stderr)
        approval = json.loads(result.stdout)
        approval["sourceTree"] = "4" * 40
        base, = json.loads(self.base.read_text())
        compressed = self.root / "candidate.tar.zst"

        def compress(data, record):
            compressed.write_bytes(subprocess.check_output(["zstd", "-q", "-c"], input=data))
            return {**record, "compressedBytes": compressed.stat().st_size,
                    "compressedSha256": hashlib.sha256(compressed.read_bytes()).hexdigest()}

        original = self.archive.read_bytes()
        approval = compress(original, approval)
        with verified_archive(compressed, approval, base) as prepared:
            self.assertEqual(prepared.read(), compressed.read_bytes())

        # Updating caller-side checksum achieves no authorization.
        compressed.write_bytes(b"x" * approval["compressedBytes"])
        with self.assertRaisesRegex(ValueError, "compressed archive digest"):
            with verified_archive(compressed, approval, base):
                self.fail("unapproved bytes passed validation")
        approval = compress(original, approval)
        with self.assertRaisesRegex(ValueError, "approved size"):
            with verified_archive(compressed, {**approval, "archiveBytes": 2}, base):
                self.fail("decoded beyond the approved budget")

        with tarfile.open(fileobj=io.BytesIO(original)) as contents:
            corrupted = io.BytesIO()
            with tarfile.open(fileobj=corrupted, mode="w") as writer:
                for member in contents:
                    data = contents.extractfile(member).read()
                    if member.name == "manifest.json":
                        manifest = json.loads(data)
                        manifest[0]["RepoTags"] = ["unapproved:tag"]
                        data = json.dumps(manifest).encode()
                        member.size = len(data)
                    writer.addfile(member, io.BytesIO(data))
        raw = corrupted.getvalue()
        malicious = compress(raw, {**approval, "archiveBytes": len(raw),
                                   "archiveSha256": hashlib.sha256(raw).hexdigest()})
        with self.assertRaisesRegex(ValueError, "unexpected Docker manifest"):
            with verified_archive(compressed, malicious, base):
                self.fail("re-signed archive with extra tags passed independent validation")

    def test_policy_rejects_migration_or_newline_paths(self):
        from fast_artifact import source_tree

        repo = self.root / "git"
        repo.mkdir()

        def commit(*inputs):
            return subprocess.check_output(["git", "-C", str(repo), *inputs], text=True).strip()

        commit("init", "-q")
        commit("config", "user.name", "fixture")
        commit("config", "user.email", "fixture@example.invalid")
        (repo / "src").mkdir()
        version = repo / "src/version.ts"
        version.write_text("const VERSION = 'a';\n")
        commit("add", ".")
        commit("commit", "-qm", "base")
        base = commit("rev-parse", "HEAD")
        version.write_text("const VERSION = 'b';\n")
        commit("add", ".")
        commit("commit", "-qm", "eligible version")
        self.assertEqual(source_tree(repo, base, commit("rev-parse", "HEAD")), commit("rev-parse", "HEAD^{tree}"))
        (repo / "src/db/migrations").mkdir(parents=True)
        (repo / "src/db/migrations/004.sql").write_text("select 1;\n")
        (repo / "src/version.ts\nsuffix").touch()
        commit("add", ".")
        commit("commit", "-qm", "ineligible content")
        with self.assertRaisesRegex(ValueError, "only a version-source change"):
            source_tree(repo, base, commit("rev-parse", "HEAD"))
