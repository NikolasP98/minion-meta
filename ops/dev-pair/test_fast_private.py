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
