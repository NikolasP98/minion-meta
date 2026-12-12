import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from cutover_journal import ALIASES, Cutover, GATES, identifier


def pair(character):
    return {"image": "sha256:" + character * 64, "revision": character * 40, "hubRevision": "1" * 40,
            "hubArtifact": character * 64, "data": "2" * 64, "schema": "3" * 64, "effects": "4" * 64,
            "ingress": "5" * 64}


def request(candidate):
    return {"schemaVersion": 1, "channel": "dev", "destination": "dev-protopi",
            "repository": "NikolasP98/minion-ai", "sourceSha": candidate["revision"], "digest": candidate["image"],
            "requestRunId": 123, "requestRunAttempt": 1}


def attest(subject):
    if "purpose" in subject:
        proof = {"subject": identifier(subject), "purpose": subject["purpose"],
                 "target": "synthetic", "role": "operator", "expires_at": 1250}
        if subject["purpose"] == "recovery":
            proof.update({key: subject["retained_pair"][key] for key in ("schema", "data", "effects")})
            proof["rollback_deadline"] = 1290
        return proof
    return {"subject": identifier(subject), "target": "synthetic", "maintenance": True,
            "gates": dict.fromkeys(GATES, True)}


class DisposableAdapters:
    def __init__(self):
        self.effects = []
        self.loss = None
        self.current_grant = None
        self.current_host = {}
        self.active = None
        self.aliases = {}
        self.fence = None
        self.route_mismatch = False
        self.outstanding = False
        self.open_effect = "not-applied"
        self.old_open = None
        self.shared_generation = 0

    def reply(self, name):
        self.effects.append(name)
        if self.loss == name:
            self.loss = None
            raise TimeoutError(f"{name} reply lost")

    def authority(self):
        return {"generation": self.shared_generation, "fence": (self.current_grant or {}).get("fence", 0)}

    def grant(self, grant):
        if self.current_grant:
            assert grant["fence"] > self.current_grant["fence"]
        self.current_grant = grant.copy()
        self.reply("grant")

    def grant_readback(self):
        return self.current_grant

    def status(self, _operation):
        return self.current_host.copy()

    def write_host(self, grant, disposition):
        assert self.current_grant == grant
        self.current_host = {key: grant[key] for key in ("operation", "next_generation", "fence", "revision")}
        self.current_host.update(digest=grant["image"], container_id="6" * 64,
                                 disposition=disposition,
                                 attempt="7" * 32 if disposition == "outstanding" and not self.outstanding else None)

    def release(self, grant):
        self.write_host(grant, "outstanding")
        self.reply("release")

    def confirm(self, grant, attempt):
        assert attempt == self.current_host["attempt"] and self.current_host["disposition"] == "outstanding"
        self.write_host(grant, "serving")
        self.reply("confirm")

    def restore(self, grant):
        assert grant["mode"] == "recovery"
        self.write_host(grant, "serving")
        self.reply("restore")

    def hold(self, operation, fence):
        if self.loss == "hold-before":
            self.reply("hold-before")
        self.active = None
        self.fence = operation, fence
        self.reply("fence")

    def hold_readback(self, operation, fence):
        return {"operation": operation, "fence": fence,
                "effect": "applied" if self.fence == (operation, fence) else "not-applied"}

    def fence_proof(self, operation, fence):
        if (operation, fence) != self.fence or self.active:
            return None
        return {"aliases": dict.fromkeys(ALIASES, "closed"), "old_origins": "denied",
                "gateway": "fenced", "effects": "drained",
                "operation": operation, "fence": fence, "settled": True}

    def assign(self, domain, operation, fence, ingress):
        assert self.fence == (operation, fence) and not self.active
        self.aliases[domain] = {"operation": operation, "fence": fence, "ingress": ingress,
                                "admission": "closed", "settled": True}
        self.reply(domain)

    def alias_readback(self, domain):
        return self.aliases.get(domain)

    def settled(self, operation, fence):
        return self.fence == (operation, fence) and not self.outstanding and self.active is None

    def probe(self, operation, generation, fence, candidate):
        aliases = {domain: candidate["hubArtifact"] for domain in self.aliases}
        if self.route_mismatch:
            aliases[ALIASES[1]] = "wrong"
        return {"operation": operation, "generation": generation, "fence": fence, "pair": identifier(candidate),
                "aliases": aliases, "retired_http": "denied", "retired_token": "denied",
                "retired_ws": "closed", "retired_callback": "denied", "browser_rpc": True, "callback": True}

    def served(self, domain, generation):
        return (domain in self.aliases and self.active is not None and self.active["generation"] == generation
                and self.current_host["next_generation"] == generation)

    def open(self, operation, generation, fence, candidate, deadline):
        if self.loss in ("open-before", "open-ambiguous"):
            self.open_effect = "in-flight" if self.loss == "open-ambiguous" else "not-applied"
            self.old_open = (operation, generation, fence, candidate, deadline)
            self.reply(self.loss)
        assert self.fence == (operation, fence) and not self.active
        self.active = {"operation": operation, "generation": generation, "fence": fence,
                       "pair": identifier(candidate), "aliases": dict.fromkeys(ALIASES, "admitted"), "settled": True}
        self.shared_generation = generation
        self.open_effect = "applied"
        self.reply("open")

    def open_readback(self, _operation):
        return {"effect": self.open_effect, "admission": self.active}

    def admission(self, _operation):
        return self.active


class CutoverTest(unittest.TestCase):
    def fixture(self, root):
        adapters = DisposableAdapters()
        return Cutover(root, adapters, adapters, attest, clock=lambda: 1000), adapters

    def test_lost_reply_after_each_write_resumes_without_repeating_effect(self):
        for step in ("fence", "grant", *ALIASES, "release", "confirm", "open"):
            with self.subTest(step=step), tempfile.TemporaryDirectory() as root:
                cutover, adapters = self.fixture(root)
                candidate = pair("a")
                operation = cutover.start(request(candidate), candidate, 0)
                adapters.loss = step
                with self.assertRaises(TimeoutError):
                    cutover.advance(operation)
                with self.assertRaisesRegex(ValueError, "unresolved operation"):
                    cutover.start(request(candidate), candidate, 0)
                if step != "open":
                    for domain in ALIASES:
                        self.assertFalse(adapters.served(domain, 1))
                resumed = Cutover(root, adapters, adapters, attest, clock=lambda: 1001)
                self.assertEqual(resumed.advance(operation)["generation"], 1)
                self.assertEqual(adapters.effects.count(step), 1)
                for domain in ALIASES:
                    self.assertTrue(adapters.served(domain, 1))
                    self.assertFalse(adapters.served(domain, 0))

    def test_attempt_mismatch_and_alias_disagreement_keep_both_fenced(self):
        with tempfile.TemporaryDirectory() as root:
            cutover, adapters = self.fixture(root)
            candidate = pair("a")
            operation = cutover.start(request(candidate), candidate, 0)
            adapters.outstanding = True
            with self.assertRaisesRegex(ValueError, "acknowledgement unresolved"):
                cutover.advance(operation)
            adapters.outstanding = False
            adapters.current_host["attempt"] = "7" * 32
            adapters.route_mismatch = True
            with self.assertRaisesRegex(ValueError, "fenced routes"):
                cutover.advance(operation)
            self.assertIsNone(adapters.active)
            self.assertNotIn("confirm", adapters.effects)
            adapters.current_host["attempt"] = "8" * 32
            adapters.route_mismatch = False
            with self.assertRaisesRegex(ValueError, "tentative attempt or container changed"):
                cutover.advance(operation)
            self.assertIsNone(adapters.active)

    def test_rollback_to_exact_retained_pair_requires_settlement_and_new_fence(self):
        with tempfile.TemporaryDirectory() as root:
            cutover, adapters = self.fixture(root)
            a, b = pair("a"), pair("b")
            first = cutover.start(request(a), a, 0)
            cutover.advance(first)
            second = cutover.start(request(b), b, 1)
            adapters.route_mismatch = True
            with self.assertRaisesRegex(ValueError, "fenced routes"):
                cutover.advance(second)
            with self.assertRaisesRegex(ValueError, "outstanding"):
                cutover.recover(second, request(a), a)
            with self.assertRaisesRegex(ValueError, "retained verified pair"):
                cutover.recover(second, request(b), b)
            adapters.current_host["disposition"] = "paused"
            adapters.route_mismatch = False
            cutover.recover(second, request(a), a)
            adapters.loss = "restore"
            with self.assertRaises(TimeoutError):
                cutover.advance(second)
            self.assertIsNone(adapters.active)
            state = Cutover(root, adapters, adapters, attest, clock=lambda: 1001).advance(second)
            self.assertEqual(adapters.effects.count("restore"), 1)
            self.assertEqual((state["active"], state["generation"], state["fence"]), (a, 2, 3))
            self.assertEqual(adapters.current_host["operation"], second)
            self.assertEqual(adapters.current_host["digest"], a["image"])

    def test_replaced_host_container_after_confirm_keeps_both_aliases_closed(self):
        with tempfile.TemporaryDirectory() as root:
            cutover, adapters = self.fixture(root)
            candidate = pair("a")
            operation = cutover.start(request(candidate), candidate, 0)
            adapters.loss = "confirm"
            with self.assertRaises(TimeoutError):
                cutover.advance(operation)
            adapters.current_host["container_id"] = "9" * 64
            with self.assertRaisesRegex(ValueError, "confirm acknowledgement unresolved"):
                cutover.advance(operation)
            self.assertIsNone(adapters.active)
            self.assertNotIn("open", adapters.effects)

    def test_expired_open_ack_settles_read_only_and_never_opens_again(self):
        with tempfile.TemporaryDirectory() as root:
            cutover, adapters = self.fixture(root)
            candidate = pair("a")
            operation = cutover.start(request(candidate), candidate, 0)
            adapters.loss = "open"
            with self.assertRaises(TimeoutError):
                cutover.advance(operation)
            effects = list(adapters.effects)
            expired = Cutover(root, adapters, adapters, attest, clock=lambda: 1400)
            self.assertEqual(expired.advance(operation)["active"], candidate)
            self.assertEqual(adapters.effects, effects)

    def test_open_not_applied_and_in_flight_are_distinct_and_require_a_fresh_hold(self):
        for failure, expected in (("open-before", "not-applied"), ("open-ambiguous", "in-flight")):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as root:
                cutover, adapters = self.fixture(root)
                candidate = pair("a")
                operation = cutover.start(request(candidate), candidate, 0)
                adapters.loss = failure
                with self.assertRaises(TimeoutError):
                    cutover.advance(operation)
                with self.assertRaisesRegex(ValueError, expected):
                    cutover.advance(operation)
                self.assertEqual(adapters.effects.count("fence"), 1)
                cutover.fence_uncertain_open(operation)
                self.assertEqual(adapters.effects.count("fence"), 2)
                self.assertIsNone(adapters.active)
                with self.assertRaises(AssertionError):
                    adapters.open(*adapters.old_open)
                with self.assertRaisesRegex(ValueError, "fresh recovery"):
                    cutover.advance(operation)

    def test_fresh_hold_fences_an_advanced_but_ambiguous_ingress(self):
        with tempfile.TemporaryDirectory() as root:
            cutover, adapters = self.fixture(root)
            candidate = pair("a")
            operation = cutover.start(request(candidate), candidate, 0)
            adapters.loss = "open"
            with self.assertRaises(TimeoutError):
                cutover.advance(operation)
            adapters.open_effect = "ambiguous"
            self.assertEqual(adapters.shared_generation, 1)
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                cutover.advance(operation)
            cutover.fence_uncertain_open(operation)
            self.assertIsNone(adapters.active)
            self.assertEqual(adapters.fence, (operation, 2))

    def test_recovery_requires_current_proof_and_pins_restored_container(self):
        with tempfile.TemporaryDirectory() as root:
            cutover, adapters = self.fixture(root)
            a, b = pair("a"), pair("b")
            cutover.advance(cutover.start(request(a), a, 0))
            operation = cutover.start(request(b), b, 1)
            adapters.route_mismatch = True
            with self.assertRaisesRegex(ValueError, "fenced routes"):
                cutover.advance(operation)
            adapters.current_host["disposition"] = "paused"
            stale = Cutover(root, adapters, adapters, attest, clock=lambda: 1260)
            with self.assertRaisesRegex(ValueError, "fresh independently authorized"):
                stale.recover(operation, request(a), a)
            cutover.recover(operation, request(a), a)
            with self.assertRaisesRegex(ValueError, "host and routes"):
                cutover.advance(operation)
            with cutover.lease() as state:
                recovery = state["pending"]["recoveries"][0]
                self.assertEqual(recovery["subject"]["operation"], operation)
                self.assertEqual(recovery["subject"]["request"], request(a))
                self.assertEqual(recovery["subject"]["failed_request"], request(b))
                self.assertEqual(state["pending"]["container"], "6" * 64)
            adapters.route_mismatch = False
            adapters.current_host["container_id"] = "9" * 64
            with self.assertRaisesRegex(ValueError, "restore proof changed"):
                cutover.advance(operation)
            self.assertIsNone(adapters.active)

    def test_acknowledged_uncommitted_open_is_read_only_after_expiry(self):
        for conflict in (False, True):
            with self.subTest(conflict=conflict), tempfile.TemporaryDirectory() as root:
                cutover, adapters = self.fixture(root)
                candidate = pair("a")
                operation = cutover.start(request(candidate), candidate, 0)
                adapters.loss = "open"
                with self.assertRaises(TimeoutError):
                    cutover.advance(operation)
                with cutover.lease() as state:
                    state["pending"]["effect"] = None
                    state["pending"]["done"].append("open")
                    cutover.store(state)
                expired = Cutover(root, adapters, adapters, attest, clock=lambda: 1310)
                if conflict:
                    adapters.route_mismatch = True
                    with self.assertRaisesRegex(ValueError, "fresh safety hold"):
                        expired.advance(operation)
                    clock = 1000
                    Cutover(root, adapters, adapters, attest, clock=lambda: clock).fence_uncertain_open(operation)
                    self.assertIsNone(adapters.active)
                else:
                    effects = list(adapters.effects)
                    self.assertEqual(expired.advance(operation)["active"], candidate)
                    self.assertEqual(adapters.effects, effects)

    def test_deadline_rechecked_at_publication_after_host_confirmation(self):
        with tempfile.TemporaryDirectory() as root:
            cutover, adapters = self.fixture(root)
            now = 1000
            cutover.clock = lambda: now
            confirm = adapters.confirm

            def slow_confirm(*args):
                nonlocal now
                confirm(*args)
                now = 1400

            adapters.confirm = slow_confirm
            candidate = pair("a")
            operation = cutover.start(request(candidate), candidate, 0)
            with self.assertRaisesRegex(ValueError, "expired at publication"):
                cutover.advance(operation)
            self.assertIsNone(adapters.active)
            self.assertNotIn("open", adapters.effects)

    def test_not_applied_safety_hold_replays_exact_fence_with_fresh_authorization(self):
        with tempfile.TemporaryDirectory() as root:
            cutover, adapters = self.fixture(root)
            candidate = pair("a")
            operation = cutover.start(request(candidate), candidate, 0)
            adapters.loss = "open-before"
            with self.assertRaises(TimeoutError):
                cutover.advance(operation)
            adapters.loss = "hold-before"
            with self.assertRaises(TimeoutError):
                cutover.fence_uncertain_open(operation)
            with cutover.lease() as state:
                self.assertEqual(state["pending"]["safety_holds"]["1"]["subject"]["fence"], 2)
            cutover.fence_uncertain_open(operation)
            with cutover.lease() as state:
                record = state["pending"]["safety_holds"]["1"]
                self.assertEqual(len(record["proofs"]), 2)
                self.assertTrue(record["settled"])
            self.assertEqual(adapters.fence, (operation, 2))
            self.assertIsNone(adapters.active)

    def test_normal_open_ack_requires_fresh_container_and_route_settlement(self):
        for fault in ("container", "routes"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as root:
                cutover, adapters = self.fixture(root)
                candidate = pair("a")
                operation = cutover.start(request(candidate), candidate, 0)
                real_open = adapters.open

                def changed_while_opening(*args):
                    real_open(*args)
                    if fault == "container":
                        adapters.current_host["container_id"] = "9" * 64
                    else:
                        adapters.route_mismatch = True

                adapters.open = changed_while_opening
                with self.assertRaisesRegex(ValueError, "fresh safety hold"):
                    cutover.advance(operation)
                with cutover.lease() as state:
                    self.assertEqual(state["generation"], 0)
                    self.assertEqual(state["pending"]["effect"], "open")
                cutover.fence_uncertain_open(operation)
                self.assertIsNone(adapters.active)
                self.assertEqual(adapters.fence, (operation, 2))

    def test_bad_request_or_exact_qualification_cannot_reserve_a_generation(self):
        with tempfile.TemporaryDirectory() as root:
            cutover, adapters = self.fixture(root)
            candidate = pair("a")
            with self.assertRaisesRegex(ValueError, "unexpected DEV"):
                cutover.start({**request(candidate), "channel": "prd"}, candidate, 0)
            with self.assertRaisesRegex(ValueError, "exact publisher"):
                cutover.start(request(pair("b")), candidate, 0)
            self.assertFalse(cutover.state_file.exists())
            self.assertEqual(adapters.effects, [])


def protected(root, name, value):
    path = Path(root) / name
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as data:
        json.dump(value, data)


class ProtectedGrantAdapterTest(unittest.TestCase):
    def test_exact_grant_file_and_separate_operator_restore(self):
        from cutover_host import HostGrant

        with tempfile.TemporaryDirectory() as root:
            calls = []

            def coordinator(*args):
                calls.append(("coordinator", args))
                return '{"disposition":"outstanding"}'

            def operator(*args):
                calls.append(("operator", args))

            host = HostGrant(root, coordinator, operator)
            protected(root, "paired-generation.json", {"generation": 4, "fence": 13})
            a, b = pair("a"), pair("b")
            tentative = {"operation": "f" * 64, "expected_generation": 4, "next_generation": 5,
                         "fence": 14, "image": b["image"], "revision": b["revision"],
                         "expires_at": 1200, "mode": "tentative"}
            host.grant(tentative)
            self.assertEqual(host.path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(host.grant_readback(), tentative)
            self.assertEqual(host.authority(), {"fence": 14, "generation": 4})
            host.release(tentative)
            self.assertEqual(host.status(tentative["operation"])["disposition"], "outstanding")
            host.confirm(tentative, "e" * 32)
            with self.assertRaisesRegex(ValueError, "equal-fence"):
                host.grant({**tentative, "image": a["image"]})
            with self.assertRaisesRegex(ValueError, "outside the active"):
                host.restore(tentative)
            recovery = {**tentative, "mode": "recovery", "image": a["image"], "revision": a["revision"],
                        "fence": 15, "expires_at": 1300}
            host.grant(recovery)
            with self.assertRaisesRegex(ValueError, "outside the active"):
                host.release(tentative)
            host.restore(recovery)
            self.assertEqual(calls, [
                ("coordinator", ("release", b["image"], b["revision"], tentative["operation"])),
                ("coordinator", ("status", tentative["operation"])),
                ("coordinator", ("confirm", b["image"], b["revision"], tentative["operation"], "e" * 32)),
                ("operator", ("restore", a["image"], a["revision"], "--operation", recovery["operation"])),
            ])

    def test_host_lock_serializes_publish_and_authoritative_floors_win(self):
        from cutover_host import HostGrant

        with tempfile.TemporaryDirectory() as root:
            protected(root, "paired-generation.json", {"generation": 2, "fence": 4})
            protected(root, "paired-revoked.json", {"through_fence": 5})
            host = HostGrant(root, lambda *_: None, lambda *_: None)
            payload = {"fence": 6, "expected_generation": 2}
            with os.fdopen(os.open(Path(root) / "lock", os.O_WRONLY | os.O_CREAT, 0o600), "w") as owner:
                fcntl.flock(owner, fcntl.LOCK_EX)
                scope = Path(__file__).resolve().parent
                child = subprocess.Popen([sys.executable, "-B", "-c",
                    "from cutover_host import HostGrant; import json, sys;"
                    "HostGrant(sys.argv[1], None, None).grant(json.loads(sys.argv[2]))",
                    root, json.dumps(payload)], cwd=scope, stderr=subprocess.PIPE, text=True)
                with self.assertRaises(subprocess.TimeoutExpired):
                    child.wait(timeout=.15)
                self.assertIsNone(host.grant_readback())
                protected(root, "paired-high-water.json", {"fence": 7})
            _, diagnostic = child.communicate(timeout=5)
            self.assertNotEqual(child.returncode, 0)
            self.assertIn("host fence floor", diagnostic)
            self.assertEqual(host.authority(), {"fence": 7, "generation": 2})
            host.grant({**payload, "fence": 8})
            with self.assertRaisesRegex(ValueError, "protected generation"):
                host.grant({"expected_generation": 1, "fence": 9})

    def test_serving_journal_with_live_watchdog_blocks_higher_grant(self):
        from cutover_host import HostGrant

        with tempfile.TemporaryDirectory() as root:
            operator = HostGrant(root, lambda *_: None, lambda *_: None)
            protected(root, "paired-generation.json", {"generation": 0, "fence": 0})
            old = {"fence": 1, "expected_generation": 0}
            operator.grant(old)
            protected(root, "status.json", {"phase": "serving", "grant": old})
            protected(root, "tentative.json", {})
            with self.assertRaisesRegex(ValueError, "outstanding host attempt"):
                operator.grant({**old, "fence": 2})
            self.assertEqual(operator.grant_readback(), old)
