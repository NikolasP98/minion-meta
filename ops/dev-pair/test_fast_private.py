import hashlib
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

MODULE = Path(__file__).with_name("fast-private.py")
SPEC = importlib.util.spec_from_file_location("fast_private", MODULE)
FAST = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FAST)


class TransferTest(unittest.TestCase):
    def test_verified_transfer_is_atomic_and_a_bad_retry_preserves_the_cache(self):
        payload = b"private synthetic OCI layer"
        digest = hashlib.sha256(payload).hexdigest()
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "delta.tar.zst"
            command = ["sh", "-c", FAST.RECEIVE_ARCHIVE, "fixture", str(target), digest]
            failed = subprocess.run(command, input=b"partial", capture_output=True, check=False)
            self.assertNotEqual(failed.returncode, 0)
            self.assertEqual(list(Path(temporary).iterdir()), [])
            subprocess.run(command, input=payload, capture_output=True, check=True)
            retry = subprocess.run(command, input=payload, capture_output=True, check=False)
            self.assertNotEqual(retry.returncode, 0)
            self.assertEqual(list(Path(temporary).iterdir()), [target])
            self.assertEqual(target.read_bytes(), payload)


class PrivateApplyTest(unittest.TestCase):
    def test_apply_reaches_admission_with_correlated_version(self):
        from argparse import Namespace
        import json
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            evidence = root / "evidence"
            evidence.mkdir(mode=0o700)
            bridge = root / "bridge"
            bridge.mkdir(mode=0o700)
            FAST.write(bridge / "route.json", {"backend": "protopi", "scope_id": "scope"})
            current_id, next_id = "a" * 64, "b" * 64
            image = "sha256:" + "c" * 64
            revision = "d" * 40
            base = "e" * 40
            prior = root / "staged" / current_id
            prior.mkdir(parents=True)
            FAST.write(prior / "candidate.json", {
                "slot": "a", "builds": {"hub": {"revision": base}},
                "schema": {}, "data": {},
            })
            new = root / "staged" / next_id
            new.mkdir()
            FAST.write(new / "gateway", {"imageId": image})
            approved = {"id": next_id, "slot": "b"}
            gateway = {"container_id": "verified"}
            seen = []
            args = Namespace(
                action="apply", generation=1, state_dir=root, evidence=evidence, pair_tools=root,
                bridge=bridge, seed=root / "seed.json", artifact=root,
                hub_worktree=root, hub_artifact=root / "hub.bundle", expect_version="fixture-version",
            )

            def run(*args, **_kwargs):
                binary = Path(args[0]).name
                if binary == "git":
                    if args[1] == "diff":
                        return "src/version.ts"
                    return {"--show-toplevel": str(Path.cwd()), "HEAD": revision}[args[-1]]
                if binary == "observe-fixture.py":
                    self.assertTrue(Path(args[1]).exists())
                    return json.dumps({"runtime": {"before": {"gateway": gateway}}})
                if binary == "verify-slot.sh":
                    return '{}\n{"trace":[{"method":"connect","ok":true,"version":"fixture-version"}]}'
                self.assertEqual(binary, "pair.py")
                operation = args[3]
                seen.append(operation)
                result = {
                    "status": {"generation": 1, "current": current_id, "pending": None},
                    "preflight": {"id": "plan"},
                    "stage": approved,
                    "begin-admit": {"pending": {"id": "attempt"}},
                    "reconcile": {"generation": 2, "current": next_id},
                }
                if operation == "stage":
                    self.assertEqual(FAST.read(Path(args[args.index("--gateway-artifact") + 1]))["imageId"], image)
                return json.dumps(result[operation])

            def host(_helper, method, *_args, **_kwargs):
                return {"engine-scope": "scope", "target-peers": "minion-hub-item136-s1",
                        "stop": "", "proof": json.dumps(gateway)}[method]

            with patch.object(FAST, "run", side_effect=run), patch.object(FAST, "host", side_effect=host), \
                    patch.object(FAST, "start", return_value=gateway), patch.object(FAST, "cache_image"), \
                    patch.object(FAST, "artifact", return_value=({
                        "revision": revision, "baseRevision": base, "platform": "linux/arm64", "imageId": image,
                    }, root / "delta.tar.zst", "digest")):
                FAST.main(args)
            self.assertEqual(seen, ["status", "preflight", "stage", "begin-admit", "reconcile"])
            self.assertEqual(FAST.read(evidence / "version.json")["authenticatedVersion"], "fixture-version")
