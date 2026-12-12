"""Rehearse the Spec 170 paired grant protocol with injected disposable adapters."""

from contextlib import contextmanager
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
import time

ALIASES = ("devhub.minion-ai.org", "minionhub-dev.admin-console.dev")
IMAGE = re.compile(r"sha256:[0-9a-f]{64}")
SHA = re.compile(r"[0-9a-f]{64}")
REV = re.compile(r"[0-9a-f]{40}")
ATTEMPT = re.compile(r"[0-9a-f]{32}")
GATES = {"artifact", "repository", "freshness", "schema", "tenant", "effects", "host_floor", "rollback"}
RECEIPT_FIELDS = {"schemaVersion", "channel", "destination", "repository", "sourceSha", "digest",
                  "requestRunId", "requestRunAttempt"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identifier(record):
    return sha256(json.dumps(record, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


# TODO(handoff): Wire independently reviewed, DEV-only host and ingress adapters.
# The canonical-preflight receipt and item 136 proposal track the provider and runtime gates.
class Cutover:
    """Persist intent before effects. Adapters must prove target state and settlement."""

    def __init__(self, root, host, ingress, attest, clock=time.time):
        self.root = Path(root).resolve(strict=True)
        require(self.root.stat().st_uid == os.getuid() and not self.root.stat().st_mode & 0o077,
                "use a protected disposable controller root")
        self.state_file = self.root / "cutover.json"
        self.host, self.ingress, self.attest, self.clock = host, ingress, attest, clock

    def store(self, state):
        with tempfile.NamedTemporaryFile(dir=self.root, mode="w", delete=False) as out:
            json.dump(state, out, sort_keys=True)
            out.flush()
            os.fsync(out.fileno())
        os.replace(out.name, self.state_file)
        directory = os.open(self.root, os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)

    @contextmanager
    def lease(self):
        with (self.root / "cutover.lock").open("a") as mutex:
            fcntl.flock(mutex, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield json.loads(self.state_file.read_text()) if self.state_file.exists() else {
                "generation": 0, "fence": 0, "active": None, "previous": None, "pending": None,
            }

    def qualify(self, request, pair):
        require(set(request) == RECEIPT_FIELDS and request["schemaVersion"] == 1
                and request["channel"] == "dev" and request["destination"] == "dev-protopi"
                and request["repository"] == "NikolasP98/minion-ai"
                and REV.fullmatch(request["sourceSha"]) and IMAGE.fullmatch(request["digest"])
                and type(request["requestRunId"]) is int and request["requestRunId"] > 0
                and type(request["requestRunAttempt"]) is int and request["requestRunAttempt"] > 0,
                "unexpected DEV Actions request")
        subject = {"request": request, "pair": pair}
        proof = self.attest(subject)
        require(proof["subject"] == identifier(subject) and proof["target"] == "synthetic"
                and set(proof["gates"]) == GATES and all(value is True for value in proof["gates"].values())
                and pair["image"] == request["digest"] and pair["revision"] == request["sourceSha"]
                and REV.fullmatch(pair["hubRevision"]) and SHA.fullmatch(pair["hubArtifact"])
                and SHA.fullmatch(pair["ingress"])
                and all(SHA.fullmatch(pair[key]) for key in ("data", "schema", "effects")),
                "independent exact publisher, pair, rollback and data attestations required")
        return proof

    def start(self, request, pair, expected_generation):
        proof = self.qualify(request, pair)
        with self.lease() as state:
            require(state["pending"] is None and state["generation"] == expected_generation,
                    "an unresolved operation or newer generation owns the destinations")
            require(state["active"] is not None or proof["maintenance"] is True,
                    "generation zero requires qualified incumbent or explicit maintenance")
            operation = identifier({"request": request, "pair": pair, "nonce": secrets.token_hex(16)})
            state["fence"] = self.next_fence(state)
            grant = {"operation": operation, "expected_generation": expected_generation,
                     "next_generation": expected_generation + 1, "fence": state["fence"],
                     "image": pair["image"], "revision": pair["revision"],
                     "expires_at": int(self.clock()) + 300, "mode": "tentative"}
            state["pending"] = {"effect": None, "done": [], "grant": grant, "request": request, "pair": pair,
                                "prior": state["active"], "attempt": None, "container": None}
            self.store(state)
        return operation

    def next_fence(self, state, alternate_generation=None):
        authority = self.host.authority()
        require(authority["generation"] in (state["generation"], alternate_generation),
                "shared generation requires separately verified bootstrap or reconciliation")
        return max(state["fence"], authority["fence"]) + 1

    def authorized(self, subject, purpose, *, deadline):
        proof = self.attest(subject)
        require(proof["subject"] == identifier(subject) and proof["purpose"] == purpose
                and proof["target"] == "synthetic" and proof["role"] == "operator"
                and type(proof["expires_at"]) is int
                and int(self.clock()) < proof["expires_at"] <= deadline,
                "fresh independently authorized operator evidence required")
        return proof

    def fence_uncertain_open(self, operation):
        with self.lease() as state:
            pending = state["pending"]
            require(pending and pending["grant"]["operation"] == operation
                    and (pending["effect"] in ("open", "safety-hold") or "open" in pending["done"]),
                    "no unresolved open for this operation")
            release = pending["grant"]
            old = release["fence"]
            holds = pending.setdefault("safety_holds", {})
            hold = holds.get(str(old))
            if hold is None:
                observed = self.ingress.open_readback(operation)
                require(observed["effect"] in ("not-applied", "in-flight", "ambiguous", "applied"),
                        "ingress returned no authoritative effect classification")
                subject = {"purpose": "safety-hold", "operation": operation, "old_fence": old,
                           "fence": self.next_fence(state, release["next_generation"]), "open_readback": observed}
                proof = self.authorized(subject, "safety-hold", deadline=int(self.clock()) + 300)
                state["fence"] = subject["fence"]
                hold = {"subject": subject, "proofs": [proof]}
                holds[str(old)] = hold
                pending["effect"] = "safety-hold"
                self.store(state)
                self.ingress.hold(operation, subject["fence"])
            else:
                subject = hold["subject"]
                observed = self.ingress.hold_readback(operation, subject["fence"])
                require(observed["operation"] == operation and observed["fence"] == subject["fence"],
                        "safety hold readback is for another attempt")
                if observed["effect"] == "not-applied":
                    replay = {**subject, "hold_readback": observed}
                    proof = self.authorized(replay, "safety-hold", deadline=int(self.clock()) + 300)
                    hold["proofs"].append(proof)
                    self.store(state)
                    self.ingress.hold(operation, subject["fence"])
            fence = subject["fence"]
            require(self.is_fenced(operation, fence) and self.ingress.settled(operation, fence),
                    "safety hold or the prior open is still outstanding")
            pending["effect"] = None
            hold["settled"] = True
            self.store(state)

    def is_fenced(self, operation, fence):
        return self.ingress.fence_proof(operation, fence) == {
            "aliases": dict.fromkeys(ALIASES, "closed"), "old_origins": "denied",
            "gateway": "fenced", "effects": "drained",
            "operation": operation, "fence": fence, "settled": True,
        }

    def recover(self, operation, request, retained_pair):
        self.qualify(request, retained_pair)
        with self.lease() as state:
            pending = state["pending"]
            require(pending and pending["grant"]["operation"] == operation
                    and pending["prior"] == retained_pair,
                    "recovery requires the retained verified pair from this operation")
            old = pending["grant"]
            observed = self.host.status(operation)
            hold = pending.get("safety_holds", {}).get(str(old["fence"]), {})
            ingress_fence = hold["subject"]["fence"] if hold.get("settled") else old["fence"]
            require(observed.get("disposition") in ("paused", "serving")
                    and {"operation": operation, "next_generation": old["next_generation"],
                         "fence": old["fence"], "digest": old["image"],
                         "revision": old["revision"]}.items() <= observed.items()
                    and self.ingress.settled(operation, ingress_fence),
                    "the previous effect is outstanding, keep both destinations closed")
            deadline = int(self.clock()) + 300
            subject = {"purpose": "recovery", "operation": operation, "failed_request": pending["request"],
                       "failed_attempt": pending["attempt"], "previous_grant": old, "fence": self.next_fence(state),
                       "observed_host": observed, "retained_pair": retained_pair, "request": request}
            proof = self.authorized(subject, "recovery", deadline=deadline)
            require(proof["schema"] == retained_pair["schema"] and proof["data"] == retained_pair["data"]
                    and proof["effects"] == retained_pair["effects"]
                    and type(proof["rollback_deadline"]) is int and proof["rollback_deadline"] >= proof["expires_at"],
                    "current data, effects or rollback deadline are unqualified")
            state["fence"] = subject["fence"]
            pending.setdefault("recoveries", []).append({"subject": subject, "proof": proof})
            grant = {**old, "fence": state["fence"], "image": retained_pair["image"],
                     "revision": retained_pair["revision"], "mode": "recovery", "expires_at": proof["expires_at"]}
            pending.update(effect=None, done=[], grant=grant, pair=retained_pair, attempt=None, container=None)
            self.store(state)

    def effect(self, state, name, check, apply):
        pending = state["pending"]
        if name in pending["done"]:
            require(check(), f"{name} proof changed")
            return
        # A lost acknowledgement leaves the intent recorded. Advance only if the
        # adapter can attest settlement and the exact intended outcome.
        require(pending["effect"] in (None, name), "another external write may still land")
        if pending["effect"] == name:
            require(check(), f"{name} acknowledgement unresolved")
        else:
            pending["effect"] = name
            self.store(state)
            apply()
            require(check(), f"{name} acknowledgement unresolved")
        pending["done"].append(name)
        pending["effect"] = None
        self.store(state)

    def advance(self, operation):
        with self.lease() as state:
            pending = state["pending"]
            require(pending and pending["grant"]["operation"] == operation, "operation does not own cutover")
            grant, pair = pending["grant"], pending["pair"]
            gen, fence = grant["next_generation"], grant["fence"]

            def host_proof(disposition):
                proof = self.host.status(operation)
                expected = {"operation": operation, "next_generation": gen, "fence": fence,
                            "digest": grant["image"], "revision": grant["revision"]}
                require(all(proof.get(key) == value for key, value in expected.items())
                        and SHA.fullmatch(proof.get("container_id") or ""), "wrong host operation or runtime")
                return proof if proof["disposition"] == disposition else None

            def prepared_attempt():
                proof = host_proof("outstanding")
                if proof and ATTEMPT.fullmatch(proof.get("attempt") or ""):
                    return proof
                return None

            def same_serving_container():
                proof = host_proof("serving")
                return bool(proof and proof["container_id"] == pending["container"])

            def pin_restored_container():
                proof = host_proof("serving")
                if not proof:
                    return False
                identity = proof["container_id"]
                if pending["container"] is None:
                    pending["container"] = identity
                    self.store(state)
                return pending["container"] == identity

            def routes_ready():
                proof = self.ingress.probe(operation, gen, fence, pair)
                return proof == {"operation": operation, "generation": gen, "fence": fence,
                                 "aliases": dict.fromkeys(ALIASES, pair["hubArtifact"]), "pair": identifier(pair),
                                 "retired_http": "denied", "retired_token": "denied", "retired_ws": "closed",
                                 "retired_callback": "denied", "browser_rpc": True, "callback": True}

            def alias_ready(domain):
                return self.ingress.alias_readback(domain) == {
                    "operation": operation, "fence": fence, "ingress": pair["ingress"],
                    "admission": "closed", "settled": True,
                }

            def admitted():
                return self.ingress.admission(operation) == {
                    "operation": operation, "generation": gen, "fence": fence, "pair": identifier(pair),
                    "aliases": dict.fromkeys(ALIASES, "admitted"), "settled": True,
                }

            hold = pending.get("safety_holds", {}).get(str(fence))
            require(hold is None, "fresh recovery is required after a safety hold")
            if pending["effect"] == "open" or "open" in pending["done"]:
                # Settlement is read-only, including after expiry. Neither an
                # absent write nor an in-flight one permits opening again.
                readback = self.ingress.open_readback(operation)
                pending["open_readback"] = readback
                self.store(state)
                require(readback["effect"] == "applied" and readback["admission"] == self.ingress.admission(operation)
                        and admitted()
                        and same_serving_container() and routes_ready(),
                        f"open effect {readback['effect']} requires exact settlement or a fresh safety hold")
                pending["effect"] = None
                if "open" not in pending["done"]:
                    pending["done"].append("open")
            else:
                require(int(self.clock()) < grant["expires_at"], "grant expired before ingress open")
                self.effect(state, "fence", lambda: self.is_fenced(operation, fence),
                            lambda: self.ingress.hold(operation, fence))
                self.effect(state, "grant", lambda: self.host.grant_readback() == grant,
                            lambda: self.host.grant(grant))
                for domain in ALIASES:
                    self.effect(state, f"alias/{domain}", lambda domain=domain: alias_ready(domain),
                                lambda domain=domain: self.ingress.assign(domain, operation, fence, pair["ingress"]))
                if grant["mode"] == "recovery":
                    self.effect(state, "restore", pin_restored_container, lambda: self.host.restore(grant))
                else:
                    if "confirm" not in pending["done"] and pending["effect"] != "confirm":
                        self.effect(state, "release", lambda: bool(prepared_attempt()),
                                    lambda: self.host.release(grant))
                        prepared = prepared_attempt()
                        require(prepared, "host is outstanding without a prepared attempt")
                        require(pending["attempt"] in (None, prepared["attempt"])
                                and pending["container"] in (None, prepared["container_id"]),
                                "tentative attempt or container changed")
                        pending.update(attempt=prepared["attempt"], container=prepared["container_id"])
                        self.store(state)
                    attempt = pending["attempt"]
                    require(ATTEMPT.fullmatch(attempt or ""), "missing verified host attempt")
                    require(routes_ready(), "the fenced routes did not prove one authenticated pair")
                    self.effect(state, "confirm", same_serving_container,
                                lambda: self.host.confirm(grant, attempt))
            require(same_serving_container() and routes_ready(),
                    "host and routes do not name one verified active pair")
            if "open" not in pending["done"]:
                require(int(self.clock()) < grant["expires_at"], "grant expired at publication")
                pending["effect"] = "open"
                self.store(state)
                require(int(self.clock()) < grant["expires_at"], "grant expired before the open write")
                self.ingress.open(operation, gen, fence, pair, grant["expires_at"])
                require(admitted(), "open acknowledgement unresolved")
                pending["effect"] = None
                pending["done"].append("open")
            state.update(generation=gen, previous=state["active"], active=pair, pending=None, settled=pending)
            self.store(state)
            return state
