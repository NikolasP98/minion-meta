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


from argparse import Namespace
from contextlib import nullcontext, redirect_stdout
import io
import json
from unittest.mock import patch
from uuid import uuid4

import fast_host


class PrivateApplyTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.current_id, self.next_id = "a" * 64, "b" * 64
        self.base, self.revision, self.tree = "1" * 40, "2" * 40, "3" * 40
        self.image = "sha256:" + "c" * 64
        self.other_image = "sha256:" + "d" * 64
        self.runtime = {"gateway": {"container_id": "e" * 64}, "hub": {},
                        "data": {}, "schema": {}, "routes": {}}
        self.new_runtime = {**self.runtime, "gateway": {"container_id": "f" * 64}}
        self.seed = self.root / "seed.json"
        FAST.write(self.seed, {"project": "minion-hub-item136-s1", "fixtures": [
            {"slot": slot, "port": port, **{key: str(uuid4()) for key in ("org", "actor", "gateway")}}
            for slot, port in (("a", 18891), ("b", 18892))
        ]})
        self.approval = {}
        self.approval.update(baseImageId=self.image, sourceTree=self.tree, revision=self.revision, baseRevision=self.base,
                             platform="linux/arm64", imageId=self.other_image)
        self.approve_path = self.root / "approval.json"
        FAST.write(self.approve_path, self.approval)
        self.args = Namespace(
            action="apply", generation=1, state_dir=self.root, evidence=self.root / "evidence",
            pair_tools=MODULE.parent, bridge=self.root, seed=self.seed, artifact=self.root,
            hub_worktree=self.root, hub_artifact=self.root / "hub.tar", expect_version="expected",
        )
        self.args.evidence.mkdir()
        FAST.write(self.root / "route.json", {"backend": "protopi", "scope_id": "scope"})
        self.state = {"generation": 1, "current": self.current_id, "previous": self.next_id, "pending": None,
                      "last_observation": {"candidate": self.current_id, "runtime": {"after": self.runtime}}}
        self.candidates = {}
        for name, slot, image, rev in ((self.current_id, "a", self.image, self.base),
                                       (self.next_id, "b", self.other_image, self.revision)):
            path = self.root / "staged" / name
            path.mkdir(parents=True)
            FAST.write(path / "gateway", {"imageId": image, "revision": rev, "platform": "linux/arm64"})
            self.candidates[name] = {"id": name, "slot": slot, "data": {}, "schema": {},
                                     "builds": {"gateway": {"sha256": FAST.hash_file(path / "gateway")},
                                                "hub": {"revision": self.base}}}
            FAST.write(path / "candidate.json", self.candidates[name])
        self.ops = []
        self.peer = {"a": self.runtime, "b": None}
        self.fail_image = None
        self.fail_smoke = False
        self.lose_reply = None

    def remote(self, tool, verb, *args, **_kwargs):
        if tool == "docker":
            return "[{}]"
        if tool == "env":
            self.assertEqual(args[:3], (FAST.HELPER, "stop", args[2]))
            slot, identity = args[2:]
            self.assertEqual(self.peer[slot]["gateway"]["container_id"], identity)
            self.peer[slot] = None
            self.ops.append(("stop", slot))
            return ""
        if verb == "fast-slot-status":
            peer = self.peer[args[0]]
            return json.dumps({"container": peer["gateway"]["container_id"] if peer else None,
                               "settled": peer is None})
        if verb == "fast-lease":
            if self.lose_reply == args[0]:
                self.lose_reply = None
                raise subprocess.TimeoutExpired("lease reply", 1)
            if args[0] == "begin":
                return json.dumps({"scope": args[1], "journal": args[2], "nonce": args[3]})
            return ""
        return {"engine-scope": "scope", "target-peers": "minion-hub-item136-s1"}[verb]

    def command(self, binary, *args, **_kwargs):
        name = Path(binary).name
        if name == "runtime-readback.py":
            slot = args[-1]
            return json.dumps(self.peer[slot])
        if name == "verify-slot.sh":
            return '{}\n{"trace":[{"method":"connect","ok":true,"version":"expected"}]}'
        if name == "observe-fixture.py":
            if self.fail_smoke:
                raise subprocess.CalledProcessError(1, "fixture smoke")
            observed = FAST.read(Path(args[1]))
            runtime = self.peer[observed["slot"]]
            return json.dumps({"candidate": observed["id"], "runtime": {"before": runtime, "after": runtime}})
        self.assertEqual(name, "pair.py")
        op = args[2]
        if op == "status":
            return json.dumps(self.state)
        if op == "preflight":
            return json.dumps({"id": "plan", "sources": {"gateway": {
                "integrated": self.revision, "tree": self.tree, "paths": ["src/version.ts"]}}})
        if op == "stage":
            return json.dumps(self.candidates[self.next_id])
        if op in ("begin-admit", "begin-rollback"):
            self.state["pending"] = {"id": "9" * 64, "from": self.current_id, "to": self.next_id}
            self.ops.append(("pending", op))
        if op == "reconcile":
            observed = FAST.read(Path(args[-1]))
            if observed["candidate"] != self.current_id:
                self.state.update(current=observed["candidate"], generation=2)
            self.state["pending"] = None
        return json.dumps(self.state)

    def image_present(self, descriptor):
        if descriptor["imageId"] == self.fail_image:
            raise ValueError("required exact image is missing")
        return descriptor["imageId"]

    def start_slot(self, candidate, image, _token):
        slot = candidate["slot"]
        runtime = self.runtime if slot == "a" else self.new_runtime
        self.peer[slot] = {**runtime, "gateway": {**runtime["gateway"], "image_id": image}}
        self.ops.append(("start", slot))
        return self.peer[slot]["gateway"]

    def invoke(self):
        with patch.object(FAST, "run", side_effect=self.command), patch.object(FAST, "host", side_effect=self.remote), \
             patch.object(FAST, "start", side_effect=self.start_slot), patch.object(FAST, "cache_image"), \
             patch.object(FAST, "source_tree", return_value=self.tree), patch.object(FAST, "remote_callback"), \
             patch.object(FAST, "verified_image", side_effect=self.image_present), \
             patch.object(FAST, "verified_archive", side_effect=lambda *_: nullcontext(None)), \
             patch.object(FAST, "APPROVAL", self.approve_path), redirect_stdout(io.StringIO()):
            FAST.main(self.args)

    def test_apply_reaches_admission_with_correlated_version(self):
        self.invoke()
        self.assertEqual(self.ops, [("pending", "begin-admit"), ("stop", "a"), ("start", "b")])
        self.assertEqual(self.state["current"], self.next_id)
        self.assertFalse((self.root / "fast-transition.json").exists())
        self.assertEqual(FAST.read(self.args.evidence / "version.json")["authenticatedVersion"], "expected")

    def test_missing_rollback_image_leaves_incumbent_running(self):
        self.args.action = "rollback"
        self.fail_image = self.other_image
        with self.assertRaisesRegex(ValueError, "exact image"):
            self.invoke()
        self.assertEqual(self.ops, [])
        self.assertEqual(self.peer["a"], self.runtime)
        self.assertIsNone(self.state["pending"])

    def test_changed_running_identity_blocks_stop(self):
        self.peer["a"] = {**self.runtime, "gateway": {"container_id": "f" * 64}}
        with self.assertRaisesRegex(ValueError, "incumbent launch"):
            self.invoke()
        self.assertEqual(self.ops, [])

    def test_failed_smoke_requires_recovery_of_same_incumbent(self):
        self.fail_smoke = True
        with self.assertRaises(subprocess.CalledProcessError):
            self.invoke()
        self.assertIsNotNone(self.state["pending"])
        self.assertTrue((self.root / "fast-transition.json").exists())
        self.args.action = "recover"
        self.args.expect_version = None
        self.fail_smoke = False
        self.invoke()
        self.assertEqual(self.ops[-2:], [("stop", "b"), ("start", "a")])
        self.assertIsNone(self.state["pending"])
        self.assertEqual((self.state["generation"], self.state["current"]), (1, self.current_id))


    def test_lost_end_reply_after_admission_does_not_restart_either_slot(self):
        self.lose_reply = "end"
        with self.assertRaises(subprocess.TimeoutExpired):
            self.invoke()
        self.assertEqual((self.state["generation"], self.state["current"]), (2, self.next_id))
        prior = list(self.ops)
        self.args.action = "recover"
        self.args.generation = 2
        self.invoke()
        self.assertEqual(self.ops, prior)
        self.assertFalse((self.root / "fast-transition.json").exists())

    def test_lost_acquire_or_end_reply_can_be_reconciled_without_a_slot_effect(self):
        for step in ("begin", "end"):
            with self.subTest(step=step):
                self.lose_reply = step
                self.args.action = "apply"
                self.args.generation = self.state["generation"]
                if step == "end":
                    self.fail_image = self.other_image
                    self.args.action = "rollback"
                with self.assertRaises(subprocess.TimeoutExpired):
                    self.invoke()
                self.assertTrue((self.root / "fast-transition.json").exists())
                self.args.action = "recover"
                self.invoke()
                self.assertFalse((self.root / "fast-transition.json").exists())
                self.assertEqual(self.ops, [])


class HostLeaseTest(unittest.TestCase):
    def test_two_journals_and_lost_acknowledgements(self):
        with tempfile.TemporaryDirectory() as stage, patch.object(fast_host, "private_work"), \
                patch.object(fast_host, "verify"), redirect_stdout(io.StringIO()) as out:
            root = Path(stage)
            scope = "1" * 32
            a, b, nonce, other = "a" * 64, "b" * 64, "c" * 64, "d" * 64
            fast_host.persist(root / "engine-scope.json", {"id": scope})
            fast_host.handle("begin", (scope, a, nonce), root)
            # The first reply was lost. The persisted intent gets the same lease.
            fast_host.handle("begin", (scope, a, nonce), root)
            self.assertEqual(*out.getvalue().splitlines())
            with self.assertRaisesRegex(ValueError, "already has a transition"):
                fast_host.handle("begin", (scope, b, other), root)
            with self.assertRaisesRegex(ValueError, "another transition"):
                fast_host.handle("check", ("",), root)
            fast_host.handle("check", (nonce,), root)
            fast_host.handle("end", (scope, a, nonce), root)
            fast_host.handle("begin", (scope, b, other), root)
            fast_host.handle("end", (scope, a, nonce), root)
            fast_host.handle("check", (other,), root)

    def test_cancel_before_begin_and_replay_across_completed_leases(self):
        with tempfile.TemporaryDirectory() as stage, patch.object(fast_host, "private_work"), \
                patch.object(fast_host, "verify"), redirect_stdout(io.StringIO()):
            root = Path(stage)
            scope, a, b, c, journal = (item * 32 for item in "1abcd")
            journal *= 2
            a, b, c = a * 2, b * 2, c * 2
            fast_host.persist(root / "engine-scope.json", {"id": scope})
            fast_host.handle("end", (scope, journal, a), root)
            for nonce in (b, c):
                fast_host.handle("begin", (scope, journal, nonce), root)
                fast_host.handle("end", (scope, journal, nonce), root)
            for nonce in (a, b, c):
                with self.assertRaisesRegex(ValueError, "already settled"):
                    fast_host.handle("begin", (scope, journal, nonce), root)
                fast_host.handle("end", (scope, journal, nonce), root)
            fast_host.handle("check", ("",), root)

    def test_exact_deadline_fences_slot_independently_of_stranded_lease(self):
        with tempfile.TemporaryDirectory() as stage, patch.object(fast_host, "private_work"), \
                patch.object(fast_host, "verify"), redirect_stdout(io.StringIO()):
            root = Path(stage)
            scope, nonce, container = "1" * 32, "2" * 64, "3" * 64
            fast_host.persist(root / "engine-scope.json", {"id": scope})
            fast_host.handle("begin", (scope, "4" * 64, nonce), root)
            fast_host.handle("arm-expiry", ("b", container, "10"), root, clock=lambda: 0)
            with self.assertRaisesRegex(ValueError, "early"):
                fast_host.handle("expired", ("b", container, "0"), root, clock=lambda: 1)
            with self.assertRaisesRegex(ValueError, "another launch"):
                fast_host.handle("expired", ("b", "5" * 64, "0"), root, clock=lambda: 10**11)
            fast_host.handle("expired", ("b", container, "0"), root, clock=lambda: 10**11)
            fast_host.handle("check", (nonce,), root)


class AuthenticatedReadinessTest(unittest.TestCase):
    def test_relay_readiness_without_gateway_retries_only_recognized_startup(self):
        image = "sha256:" + "d" * 64
        gateway = {"container_id": "a" * 64, "image_id": image, "revision": "2" * 40}
        candidate = {"slot": "b", "builds": {"gateway": {"revision": gateway["revision"]}}}
        calls = []

        def remote(*args, **_kwargs):
            if args[0] == "systemd-run":
                return ""
            if args[1] == "proof":
                return json.dumps(gateway)
            self.assertEqual(args[1:], ("fast-ready", "b", gateway["container_id"]))
            calls.append(args[1])
            if len(calls) == 1:
                return '{"status":"starting"}'
            return '{"status":"authenticated","version":"fixture"}'

        with patch.object(FAST, "host", side_effect=remote), patch.object(FAST.time, "sleep"):
            self.assertEqual(FAST.start(candidate, image, "owned"), gateway)
        self.assertEqual(calls, ["fast-ready", "fast-ready"])

    def test_failed_authentication_does_not_turn_into_a_startup_retry(self):
        image = "sha256:" + "d" * 64
        gateway = {"container_id": "a" * 64, "image_id": image, "revision": "2" * 40}
        candidate = {"slot": "a", "builds": {"gateway": {"revision": gateway["revision"]}}}
        failure = subprocess.CalledProcessError(1, "fast-ready")
        with patch.object(FAST, "host", side_effect=["", json.dumps(gateway), failure]) as remote:
            with self.assertRaises(subprocess.CalledProcessError):
                FAST.start(candidate, image, "owned")
        self.assertEqual(remote.call_count, 3)
