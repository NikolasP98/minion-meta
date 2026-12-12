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

    def reply(self, name):
        self.effects.append(name)
        if self.loss == name:
            self.loss = None
            raise TimeoutError(f"{name} reply lost")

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
        self.active = None
        self.fence = operation, fence
        self.reply("fence")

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

    def open(self, operation, generation, fence, candidate):
        assert self.fence == (operation, fence) and not self.active
        self.active = {"operation": operation, "generation": generation, "fence": fence,
                       "pair": identifier(candidate), "aliases": dict.fromkeys(ALIASES, "admitted"), "settled": True}
        self.reply("open")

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
            a, b = pair("a"), pair("b")
            tentative = {"operation": "f" * 64, "expected_generation": 4, "next_generation": 5,
                         "fence": 14, "image": b["image"], "revision": b["revision"],
                         "expires_at": 1200, "mode": "tentative"}
            host.grant(tentative)
            self.assertEqual(host.path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(host.grant_readback(), tentative)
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
