"""Exercise the same fixture CLI an agent can run from a worktree."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).with_name("pair.py")


def digest(char):
    return "sha256:" + char * 64


def fixture(char):
    return {
        "channel": "dev",
        "hub": {
            "commit": char * 40,
            "build": digest(char),
            "gateway_protocols": [3],
            "required_methods": ["health"],
            "callback_protocol": 1,
        },
        "gateway": {
            "commit": char * 40,
            "build": digest(char),
            "protocol": 3,
            "methods": ["health", "status"],
            "hub_callback_protocols": [1],
        },
        "database": {"target": "local", "instance": "qa-fixture", "schema": digest("c")},
    }


def receipt(pair, generation):
    encoded = json.dumps(
        {"pair": pair, "prior_generation": generation}, sort_keys=True, separators=(",", ":")
    ).encode()
    return {
        "mode": "synthetic",
        "candidate": "sha256:" + hashlib.sha256(encoded).hexdigest(),
        "prior_generation": generation,
        "checks": ["schema", "ws_rpc", "hub_callback", "browser"],
    }


class PairTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def args(self, *args):
        return [sys.executable, str(CLI), "--state-dir", str(self.root), *args]

    def invoke(self, *args, success=True):
        result = subprocess.run(self.args(*args), capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return json.loads(result.stdout) if success else result.stderr

    def stage(self, pair, generation=0, proof=None):
        candidate = self.root / f"pair-{pair['hub']['commit']}.json"
        evidence = candidate.with_suffix(".proof.json")
        candidate.write_text(json.dumps(pair))
        evidence.write_text(json.dumps(receipt(pair, generation) if proof is None else proof))
        return ["promote-fixture", str(candidate), str(evidence), "--owner", "test"]

    def promote(self, pair, generation, *, success=True, proof=None):
        return self.invoke(
            *self.stage(pair, generation, proof), "--generation", str(generation), success=success
        )

    def test_switch_and_rollback_increment_generation(self):
        self.assertEqual(self.invoke("status")["generation"], 0)
        self.promote(fixture("a"), 0)
        second = self.promote(fixture("b"), 1)
        self.assertEqual(second["current"]["hub"]["commit"], "b" * 40)
        self.assertEqual(second["current"]["gateway"]["commit"], "b" * 40)
        rolled = self.invoke("rollback-fixture", "--generation", "2", "--owner", "test")
        self.assertEqual(rolled["generation"], 3)
        self.assertEqual(rolled["current"], fixture("a"))

    def test_exact_noop_does_not_increment_generation(self):
        self.promote(fixture("a"), 0)
        self.assertEqual(self.promote(fixture("a"), 1)["generation"], 1)

    def test_concurrent_candidates_cannot_both_win(self):
        first = self.stage(fixture("a"))
        second = self.stage(fixture("b"))
        children = [
            subprocess.Popen(
                self.args(*candidate, "--generation", "0"),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            for candidate in (first, second)
        ]
        results = [child.communicate() for child in children]
        self.assertEqual(sorted(child.returncode for child in children), [0, 1])
        self.assertIn("stale generation", "".join(err for _, err in results))
        self.assertEqual(self.invoke("status")["generation"], 1)

    def test_each_compatibility_direction_and_method_is_required(self):
        for component, field, value in (
            ("hub", "gateway_protocols", [4]),
            ("gateway", "hub_callback_protocols", [2]),
            ("gateway", "methods", ["status"]),
        ):
            with self.subTest(field=field):
                pair = fixture("a")
                pair[component][field] = value
                self.assertIn("incompatible", self.promote(pair, 0, success=False))
        self.assertEqual(self.invoke("status")["generation"], 0)

    def test_retry_cannot_refresh_an_existing_candidate_receipt(self):
        staged = self.stage(fixture("b"))
        promoted = self.promote(fixture("a"), 0)
        before = (self.root / "fixture-state.json").read_bytes()
        self.assertIn(
            "stale candidate receipt",
            self.invoke(*staged, "--generation", "1", success=False),
        )
        self.assertEqual((self.root / "fixture-state.json").read_bytes(), before)
        self.assertEqual(self.invoke("status"), promoted)
        old_proof = receipt(fixture("b"), 0)
        old_proof["prior_generation"] = 1
        self.assertIn("receipt", self.promote(fixture("b"), 1, success=False, proof=old_proof))
        self.assertEqual((self.root / "fixture-state.json").read_bytes(), before)
        self.assertEqual(self.promote(fixture("b"), 1)["generation"], 2)

    def test_proof_is_bound_to_both_revisions(self):
        pair = fixture("a")
        proof = receipt(pair, 0)
        pair["gateway"]["commit"] = "b" * 40
        self.assertIn("receipt", self.promote(pair, 0, success=False, proof=proof))

    def test_prd_and_in_place_schema_changes_are_rejected(self):
        self.promote(fixture("a"), 0)
        pair = fixture("b")
        pair["database"]["target"] = "prd"
        self.assertIn("local", self.promote(pair, 1, success=False))
        pair["database"] = {"target": "local", "instance": "qa-fixture", "schema": digest("d")}
        self.assertIn("schema", self.promote(pair, 1, success=False))
        self.assertEqual(self.invoke("status")["current"], fixture("a"))

    def test_unknown_manifest_fields_are_rejected_before_storage(self):
        pair = fixture("a")
        pair["hub"]["unrecognized"] = "fixture-only"
        self.assertIn("unexpected fields", self.promote(pair, 0, success=False))
        self.assertEqual(self.invoke("status")["generation"], 0)

    def test_rollback_rejects_retired_database_without_mutating_current(self):
        self.promote(fixture("a"), 0)
        pair = fixture("b")
        pair["database"]["instance"] = "qa-next"
        self.promote(pair, 1)
        error = self.invoke("rollback-fixture", "--generation", "2", "--owner", "test", success=False)
        self.assertIn("database instance", error)
        self.assertEqual(self.invoke("status")["current"], pair)


if __name__ == "__main__":
    unittest.main()
