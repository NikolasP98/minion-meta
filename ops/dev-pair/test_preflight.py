import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).with_name("pair.py")


def git(root, *args):
    return subprocess.check_output(
        ["git", "-C", str(root), *args], text=True, stderr=subprocess.DEVNULL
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
            (root / "a.txt").write_text("base\n")
            git(root, "add", ".")
            git(root, "commit", "-qm", "base")
            base = git(root, "rev-parse", "HEAD")
            (root / "a.txt").write_text("candidate\n")
            git(root, "commit", "-qam", "candidate")
            self.repos[role] = (root, base, git(root, "rev-parse", "HEAD"))

    def run_pair(self, *args, ok=True):
        result = subprocess.run(
            [sys.executable, str(CLI), "--state-dir", str(self.state), *args],
            text=True, capture_output=True,
        )
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return json.loads(result.stdout) if ok else result.stderr

    def preflight(self, ok=True):
        flags = []
        for role, (root, base, rev) in self.repos.items():
            flags += [f"--{role}-worktree", str(root), f"--{role}-revision", rev, f"--{role}-base", base]
        return self.run_pair("preflight", *flags, ok=ok)

    def test_exact_commits_and_original_worktrees(self):
        gateway, base, _ = self.repos["gateway"]
        sibling = self.root / "unrelated-worktree"
        git(gateway, "worktree", "add", "--detach", str(sibling), base)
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
        self.assertEqual(git(sibling, "rev-parse", "HEAD"), base)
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
            artifact = self.root / f"{role}-artifact"
            artifact.write_bytes(payload)
            builds[role] = {"revision": source["integrated"],
                            "sha256": hashlib.sha256(payload).hexdigest(), "mode": "node-output"}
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

    def reconcile(self, pending, staged, *, slot=None, ok=True):
        observation = self.root / "observation.json"
        observation.write_text(json.dumps({
            "operation": pending["id"], "candidate": staged["id"],
            "slot": slot or staged["slot"], "scope": "synthetic-loopback",
            "artifacts": {role: build["sha256"] for role, build in staged["builds"].items()},
            "checks": dict.fromkeys(("browser_rpc", "callback_allow", "callback_deny"), True),
        }))
        return self.run_pair("reconcile", "--observation", str(observation), ok=ok)

    def test_pending_stale_receipt_and_rollback(self):
        plan = self.preflight()
        a, stale_b = self.stage(plan, "a"), self.stage(plan, "b")
        first = self.run_pair("begin-admit", "--candidate-id", a["id"], "--generation", "0")
        self.assertIn("slot mismatch", self.reconcile(first["pending"], a, slot="b", ok=False))
        self.assertEqual(self.run_pair("status"), first)
        self.assertEqual(self.reconcile(first["pending"], a)["generation"], 1)
        self.assertIn("requires new", self.run_pair(
            "begin-admit", "--candidate-id", stale_b["id"], "--generation", "1", ok=False))
        different_schema = self.stage(plan, "b", schema_version="20261212130000")
        self.assertIn("same data and schema", self.run_pair(
            "begin-admit", "--candidate-id", different_schema["id"], "--generation", "1", ok=False))
        b = self.stage(plan, "b")
        second = self.run_pair("begin-admit", "--candidate-id", b["id"], "--generation", "1")
        self.assertIn("another operation", self.reconcile(first["pending"], a, ok=False))
        self.assertEqual(self.reconcile(second["pending"], b)["generation"], 2)
        rollback = self.run_pair("begin-rollback", "--generation", "2")
        restored = self.reconcile(rollback["pending"], a)
        self.assertEqual((restored["current"], restored["previous"], restored["generation"]),
                         (a["id"], b["id"], 3))

    def test_artifact_mutation_refused_before_journal_write(self):
        a = self.stage(self.preflight(), "a")
        (self.state / "staged" / a["id"] / "hub").write_bytes(b"changed")
        self.assertIn("stored hub artifact digest mismatch", self.run_pair(
            "begin-admit", "--candidate-id", a["id"], "--generation", "0", ok=False))
        self.assertEqual(self.run_pair("status")["generation"], 0)
        self.assertIsNone(self.run_pair("status")["pending"])


if __name__ == "__main__":
    unittest.main()
