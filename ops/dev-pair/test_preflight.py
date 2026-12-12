import errno
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

CLI = Path(__file__).with_name("pair.py")


def git(root, *args):
    return subprocess.check_output(
        ["git", "-C", str(root), "-c", "core.hooksPath=/dev/null", *args],
        text=True, stderr=subprocess.DEVNULL, env={
            "PATH": os.environ["PATH"], "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
        },
    ).strip()


class WorktreeTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.state = self.root / "private-state"
        self.repos = {}
        for role in ("gateway", "hub"):
            root = self.root / role
            root.mkdir()
            git(root, "init", "-q")
            git(root, "config", "user.email", "fixture@example.invalid")
            git(root, "config", "user.name", "Pair Fixture")
            (root / "a.txt").write_text(f"{role} base\n")
            git(root, "add", ".")
            git(root, "commit", "-qm", "base")
            base = git(root, "rev-parse", "HEAD")
            (root / "a.txt").write_text("candidate\n")
            git(root, "commit", "-qam", "candidate")
            self.repos[role] = (root, base, git(root, "rev-parse", "HEAD"))

    def run_pair(self, *args, ok=True, state=None, env=None):
        result = subprocess.run(
            [sys.executable, str(CLI), "--state-dir", str(state or self.state), *args],
            text=True, capture_output=True, env=env,
        )
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return json.loads(result.stdout) if ok else result.stderr

    def preflight(self, ok=True, state=None):
        flags = []
        for role, (root, base, rev) in self.repos.items():
            flags += [f"--{role}-worktree", str(root), f"--{role}-revision", rev, f"--{role}-base", base]
        return self.run_pair("preflight", *flags, ok=ok, state=state)

    def test_exact_commits_and_original_worktrees(self):
        gateway, gateway_base, _ = self.repos["gateway"]
        sibling = self.root / "unrelated-worktree"
        git(gateway, "worktree", "add", "--detach", str(sibling), gateway_base)
        self.assertEqual(git(sibling, "rev-parse", "HEAD"), gateway_base)
        unrelated = sibling / "unrelated.txt"
        unrelated.write_text("preserve this work\n")
        plan = self.preflight()
        self.assertEqual(plan["target"], "synthetic")
        for role, (root, base, revision) in self.repos.items():
            source = plan["sources"][role]
            self.assertEqual((source["base"], source["requested"], source["integrated"]), (base, revision, revision))
            self.assertEqual(source["paths"], ["a.txt"])
            self.assertEqual(git(root, "rev-parse", "HEAD"), revision)
            self.assertEqual(git(root, "status", "--porcelain"), "")
        self.assertEqual(self.preflight()["id"], plan["id"])
        self.assertEqual(git(sibling, "rev-parse", "HEAD"), gateway_base)
        self.assertEqual(unrelated.read_text(), "preserve this work\n")
        self.assertEqual(git(sibling, "status", "--porcelain"), "?? unrelated.txt")

    def test_dirty_worktree_refused(self):
        (self.repos["hub"][0] / "dirty.txt").write_text("dirty")
        self.assertIn("worktree is dirty", self.preflight(False))
        self.assertEqual(list(self.state.glob("plans/*")), [])

    def test_conflict_does_not_modify_worktrees(self):
        root, base, candidate = self.repos["gateway"]
        git(root, "checkout", "--detach", base)
        (root / "a.txt").write_text("other\n")
        git(root, "commit", "-qam", "different base")
        advanced = git(root, "rev-parse", "HEAD")
        git(root, "checkout", "--detach", candidate)
        self.repos["gateway"] = (root, advanced, candidate)
        self.assertIn("integration conflict", self.preflight(False))
        self.assertEqual(git(root, "rev-parse", "HEAD"), candidate)
        self.assertEqual(git(root, "status", "--porcelain"), "")

    def stage(self, plan, slot, schema_version="20261212120000", ok=True):
        inputs = self.root / "inputs.json"
        builds = {}
        flags = []
        for role, source in plan["sources"].items():
            payload = f"synthetic {role} {slot}".encode()
            if role == "gateway":
                payload = json.dumps({"imageId": "sha256:" + "e" * 64, "platform": "linux/arm64",
                                      "revision": source["integrated"]}).encode()
            artifact = self.root / f"{role}-artifact"
            artifact.write_bytes(payload)
            builds[role] = {"revision": source["integrated"],
                            "sha256": hashlib.sha256(payload).hexdigest(),
                            "mode": "node-output" if role == "hub" else "oci-identity"}
            flags += [f"--{role}-artifact", str(artifact)]
        inputs.write_text(json.dumps({"target": "synthetic", "slot": slot, "builds": builds,
                                      "schema": {"version": schema_version, "ledger_sha256": "a" * 64},
                                      "data": dict.fromkeys(("auth", "sql", "legacy"), "item136-test")}))
        return self.run_pair("stage", "--preflight-id", plan["id"], "--inputs", str(inputs), *flags, ok=ok)

    def test_worktree_movement_after_preflight_refuses_staging(self):
        plan = self.preflight()
        root, base, _ = self.repos["hub"]
        git(root, "checkout", "--detach", base)
        self.assertIn("worktree HEAD changed", self.stage(plan, "a", ok=False))
        self.assertEqual(list(self.state.glob("staged/*")), [])

    def test_state_inside_source_or_git_is_refused_before_writes(self):
        for root, _, _ in self.repos.values():
            for location in (root, root / ".git"):
                state = location / "must-not-exist"
                self.assertIn("keep state outside", self.preflight(False, state))
                self.assertFalse(state.exists())
                self.assertEqual(git(root, "status", "--porcelain"), "")

    def reconcile(self, pending, staged, *, slot=None, ok=True, launch_replacement=None,
                  route_replacement=False, **overrides):
        sampled = time.time_ns()
        runtime = {
            "operation": pending["id"], "slot": staged["slot"], "observed_at_ns": sampled,
            "gateway": {"container_id": "d" * 64, "image_id": "sha256:" + "e" * 64,
                        "platform": "linux/arm64", "revision": staged["builds"]["gateway"]["revision"],
                        "started_at": "2026-12-12T08:20:00Z", "restart_count": 0, "socket_inode": 10},
            "hub": {"archive_sha256": staged["builds"]["hub"]["sha256"], "tree_sha256": "f" * 64,
                    "revision": staged["builds"]["hub"]["revision"], "pid": 42, "launch_id": "8" * 64},
            "data": staged["data"], "schema": staged["schema"],
            "launch_targets": {"data": staged["data"], "schema": staged["schema"]},
            "routes": {"backend": "local", "hub_http": {"pid": 17, "inode": 21},
                       "browser_ws": {"pid": 17, "inode": 25}, "hub_supervisor_pid": 55,
                       "hub_socket_inode": 30, "callback_socket_inode": 33},
        }
        before = {**runtime, **overrides}
        after = {**before, "observed_at_ns": time.time_ns()}
        if route_replacement:
            after["routes"] = {**after["routes"], "hub_http": {"pid": 19, "inode": 91}}
        if launch_replacement:
            previous, current = launch_replacement
            before["hub"] = {**before["hub"], **previous}
            after["hub"] = {**after["hub"], **current}
        observation = self.root / "observation.json"
        observation.write_text(json.dumps({
            "operation": pending["id"], "candidate": staged["id"],
            "slot": slot or staged["slot"], "scope": "synthetic-loopback",
            "runtime": {"before": before, "after": after,
                        "smoke_started_ns": sampled, "smoke_finished_ns": sampled},
            "checks": dict.fromkeys(("browser_rpc", "callback_allow", "callback_deny"), True),
        }))
        return self.run_pair("reconcile", "--observation", str(observation), ok=ok)

    def test_mismatched_route_preserves_pending(self):
        staged = self.stage(self.preflight(), "a")
        pending = self.run_pair("begin-admit", "--candidate-id", staged["id"], "--generation", "0")
        self.assertIn("changed during smoke", self.reconcile(
            pending["pending"], staged, ok=False, route_replacement=True))
        self.assertEqual(self.run_pair("status"), pending)

    def test_observer_refuses_running_mismatched_relay_without_settling(self):
        staged = self.stage(self.preflight(), "a")
        pending = self.run_pair("begin-admit", "--candidate-id", staged["id"], "--generation", "0")
        bridge = self.root / "bridge"
        bridge.mkdir(mode=0o700)
        control = self.root / ".local/state/minion-item136-s1/gateway-fixture.sh"
        control.parent.mkdir(parents=True)
        control.write_text('#!/bin/sh\ntest "$*" = "proof a" && printf "{}\\n"\n')
        control.chmod(0o700)
        files = []
        for name, value in (("pending", pending), ("staged", staged), ("seed", {
                "fixtures": [{"slot": "a", "org": "ae019a8b-52f5-428e-81b5-0b040e4a4320"}]})):
            path = self.root / f"{name}.json"
            path.write_text(json.dumps(value))
            files.append(str(path))
        route = bridge / "route.json"
        route.touch(mode=0o600)
        listener = bridge / "unexpected.sock"
        with subprocess.Popen(["node", str(CLI.with_name("relay.mjs")), f"unix:{listener}",
                               f"unix:{bridge}/wrong.sock"], stdout=subprocess.DEVNULL) as relay:
            try:
                deadline = time.monotonic() + 5
                while not listener.is_socket() and relay.poll() is None and time.monotonic() < deadline:
                    time.sleep(0.05)
                self.assertTrue(listener.is_socket())
                start = Path(f"/proc/{relay.pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
                route.write_text(json.dumps({"backend": "local", "relay": {"pid": relay.pid, "start_ticks": start}}))
                result = subprocess.run([str(CLI.with_name("observe-fixture.py")), *files, str(bridge)],
                                        capture_output=True, text=True, timeout=10,
                                        env={**os.environ, "HOME": str(self.root)})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("relay arguments do not match owned routes", result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertEqual(self.run_pair("status"), pending)
            finally:
                relay.terminate()

    def test_unqualified_protopi_callback_does_not_settle(self):
        staged = self.stage(self.preflight(), "a")
        pending = self.run_pair("begin-admit", "--candidate-id", staged["id"], "--generation", "0")
        self.assertIn("remote callback route ownership", self.reconcile(
            pending["pending"], staged, ok=False, routes={"backend": "protopi"}))
        self.assertEqual(self.run_pair("status"), pending)

    def test_protopi_receipt_needs_the_verified_callback_and_cdp_identities(self):
        staged = self.stage(self.preflight(), "a")
        pending = self.run_pair("begin-admit", "--candidate-id", staged["id"], "--generation", "0")
        routes = {"backend": "protopi", "hub_http": {"pid": 17, "inode": 21},
                  "browser_ws": {"pid": 23, "inode": 25}, "hub_supervisor_pid": 55, "hub_socket_inode": 30,
                  "remote_callback": {"pid": 22, "inode": 33, "start_ticks": "12345"}}
        self.assertIn("owned CDP listener", self.reconcile(pending["pending"], staged, ok=False, routes=routes))
        self.assertEqual(self.run_pair("status"), pending)
        routes["browser_cdp"] = {"pid": 41, "inode": 44}
        self.assertEqual(self.reconcile(pending["pending"], staged, routes=routes)["generation"], 1)

    def test_pending_stale_receipt_and_rollback(self):
        plan = self.preflight()
        a, stale_b = self.stage(plan, "a"), self.stage(plan, "b")
        first = self.run_pair("begin-admit", "--candidate-id", a["id"], "--generation", "0")
        self.assertIn("slot mismatch", self.reconcile(first["pending"], a, slot="b", ok=False))
        self.assertEqual(self.run_pair("status"), first)
        self.assertEqual(self.reconcile(first["pending"], a)["generation"], 1)
        self.assertIn("requires new", self.run_pair(
            "begin-admit", "--candidate-id", stale_b["id"], "--generation", "1", ok=False))
        self.assertIn("preflight generation", self.stage(plan, "b", ok=False))
        plan = self.preflight()
        different_schema = self.stage(plan, "b", schema_version="20261212130000")
        self.assertIn("same data and schema", self.run_pair(
            "begin-admit", "--candidate-id", different_schema["id"], "--generation", "1", ok=False))
        b = self.stage(plan, "b")
        second = self.run_pair("begin-admit", "--candidate-id", b["id"], "--generation", "1")
        self.assertIn("another operation", self.reconcile(first["pending"], a, ok=False))
        self.assertIn("data or schema", self.reconcile(second["pending"], b, ok=False, data={}))
        self.assertIn("stale", self.reconcile(second["pending"], b, ok=False, observed_at_ns=0))
        self.assertIn("running artifact", self.reconcile(second["pending"], b, ok=False, hub={
            "archive_sha256": "0" * 64, "revision": b["builds"]["hub"]["revision"],
            "tree_sha256": "f" * 64, "pid": 42, "launch_id": "8" * 64,
        }))
        self.assertEqual(self.run_pair("status"), second)
        self.assertEqual(self.reconcile(second["pending"], b)["generation"], 2)
        rollback = self.run_pair("begin-rollback", "--generation", "2")
        restored = self.reconcile(rollback["pending"], a)
        self.assertEqual((restored["current"], restored["previous"], restored["generation"]),
                         (a["id"], b["id"], 3))

    def test_first_failure_needs_empty_readback_and_releases_journal(self):
        a = self.stage(self.preflight(), "a")
        initial = self.run_pair("begin-admit", "--candidate-id", a["id"], "--generation", "0")
        bridge = self.root / "bridge"
        bridge.mkdir(mode=0o700)
        (bridge / "live").mkdir()
        (bridge / "control").mkdir()
        tunnel = bridge / "tunnel.json"
        tunnel.touch(mode=0o600)
        tunnel.write_text('{"pid":null}')
        route = bridge / "route.json"
        route.touch(mode=0o600)
        scope = "a" * 32
        route.write_text(json.dumps({"backend": "protopi", "relay": {"pid": None}, "scope_id": scope}))
        ssh = self.root / "ssh"
        ssh.write_text('#!/bin/sh\nprintf "%s" "$FIXTURE_INVENTORY"\n')
        ssh.chmod(0o700)
        systemctl = self.root / "systemctl"
        systemctl.write_text('#!/bin/sh\ncase "$*" in *ActiveState*) printf "%s\\n" "${FIXTURE_UNIT_STATE:-inactive}";; esac\n')
        systemctl.chmod(0o700)
        inventory = dict.fromkeys(("containers", "networks", "units", "processes", "sockets", "retained_volumes",
                                   "tcp_listeners"), [])
        inventory["scope_id"] = scope
        env = {**os.environ, "PATH": f"{self.root}:{os.environ['PATH']}", "FIXTURE_INVENTORY": json.dumps(inventory)}
        for category in ("containers", "networks", "units", "processes", "sockets", "tcp_listeners"):
            self.assertIn("active or unknown", self.run_pair(
                "reconcile-empty", "--bridge", str(bridge), ok=False,
                env={**env, "FIXTURE_INVENTORY": json.dumps({**inventory, category: ["present"]})}))
        self.assertIn("another engine scope", self.run_pair(
            "reconcile-empty", "--bridge", str(bridge), ok=False,
            env={**env, "FIXTURE_INVENTORY": json.dumps({**inventory, "scope_id": "b" * 32})}))
        self.assertIn("systemd state could not be verified", self.run_pair(
            "reconcile-empty", "--bridge", str(bridge), ok=False,
            env={**env, "FIXTURE_UNIT_STATE": "unknown"}))
        self.assertEqual(self.run_pair("status"), initial)
        (self.root / "sitecustomize.py").write_text(
            "import os\nimport socket\n"
            "class UncertainSocket(socket.socket):\n"
            "    def connect_ex(self, address):\n        return int(os.environ['FIXTURE_TCP_RESULT'])\n"
            "socket.socket = UncertainSocket\n"
        )
        for code in (errno.ETIMEDOUT, errno.EAGAIN):
            self.assertIn("absence uncertain", self.run_pair(
                "reconcile-empty", "--bridge", str(bridge), ok=False,
                env={**env, "PYTHONPATH": str(self.root), "FIXTURE_TCP_RESULT": str(code)}))
            self.assertEqual(self.run_pair("status"), initial)
        settled = self.run_pair("reconcile-empty", "--bridge", str(bridge), env=env)
        self.assertEqual((settled["generation"], settled["current"], settled["pending"]), (0, None, None))
        self.assertEqual(self.run_pair("status"), settled)
        self.stage(self.preflight(), "b")

    def test_replacement_between_smoke_and_readback_preserves_pending(self):
        a = self.stage(self.preflight(), "a")
        pending = self.run_pair("begin-admit", "--candidate-id", a["id"], "--generation", "0")
        command = [sys.executable, "-c", "import time; time.sleep(30)"]
        old = subprocess.Popen(command)
        old_proof = {"pid": old.pid, "launch_id": "a" * 64}
        old.terminate()
        old.wait(timeout=5)
        replacement = subprocess.Popen(command)
        try:
            new_proof = {"pid": replacement.pid, "launch_id": "b" * 64}
            self.assertIn("launch or data changed during smoke", self.reconcile(
                pending["pending"], a, ok=False, launch_replacement=(old_proof, new_proof)))
            self.assertEqual(self.run_pair("status"), pending)
        finally:
            replacement.terminate()
            replacement.wait(timeout=5)

    def test_verified_incumbent_can_settle_failed_replacement(self):
        a = self.stage(self.preflight(), "a")
        attempt = self.run_pair("begin-admit", "--candidate-id", a["id"], "--generation", "0")
        self.reconcile(attempt["pending"], a)
        b = self.stage(self.preflight(), "b")
        second = self.run_pair("begin-admit", "--candidate-id", b["id"], "--generation", "1")
        held = self.reconcile(second["pending"], a)
        self.assertEqual((held["generation"], held["current"], held["pending"]), (1, a["id"], None))

    def test_artifact_mutation_refused_before_journal_write(self):
        a = self.stage(self.preflight(), "a")
        (self.state / "staged" / a["id"] / "hub").write_bytes(b"changed")
        self.assertIn("stored hub artifact digest mismatch", self.run_pair(
            "begin-admit", "--candidate-id", a["id"], "--generation", "0", ok=False))
        self.assertEqual(self.run_pair("status")["generation"], 0)
        self.assertIsNone(self.run_pair("status")["pending"])


if __name__ == "__main__":
    unittest.main()
