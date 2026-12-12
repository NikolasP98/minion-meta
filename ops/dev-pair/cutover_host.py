"""Protected grant-file and command protocol for the disposable #419 adapter."""

import fcntl
import json
import os
from pathlib import Path
import stat
import tempfile
from contextlib import contextmanager


class HostGrant:
    def __init__(self, root, coordinator, operator, inspect_settlement=None):
        self.root = Path(root).resolve(strict=True)
        stat_info = self.root.stat()
        if stat_info.st_uid != os.getuid() or stat_info.st_mode & 0o077:
            raise ValueError("grant directory must be private to the controller principal")
        self.path = self.root / "paired-grant.json"
        self.coordinator = coordinator
        self.operator = operator
        self.inspect_settlement = inspect_settlement

    @contextmanager
    def locked(self):
        fd = os.open(self.root / "lock", os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w") as lock:
            self.private_regular(lock)
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def authority(self):
        with self.locked():
            generation, fence, *_ = self.authority_snapshot()
            return {"generation": generation, "fence": fence}

    def authority_snapshot(self):
        current = self.grant_readback()
        high_water = self.read("paired-high-water.json") or {"fence": 0}
        revocation = self.read("paired-revoked.json") or {"through_fence": 0}
        shared = self.read("paired-generation.json")
        if not shared or not all(type(shared[key]) is int and shared[key] >= 0 for key in ("generation", "fence")):
            raise ValueError("protected shared generation is unavailable")
        floor = max(shared["fence"], high_water["fence"], revocation["through_fence"],
                    (current or {}).get("fence", 0))
        return shared["generation"], floor, current, high_water, revocation, shared["fence"]

    def grant(self, payload):
        # The #419 controller and installer share this existing lock inode.
        with self.locked():
            generation, floor, previous, high_water, revocation, shared_fence = self.authority_snapshot()
            status = self.read("status.json") or {}
            fence = payload["fence"]
            if (generation != payload["expected_generation"]
                    or fence <= revocation["through_fence"] or fence < max(shared_fence, high_water["fence"])
                    or generation < high_water.get("expected_generation", 0)):
                raise ValueError("grant differs from protected generation or host fence floor")
            if previous == payload:
                if high_water["fence"] == fence and high_water != payload:
                    raise ValueError("host consumed a different equal-fence grant")
                return
            if (fence <= floor or os.path.lexists(self.root / "tentative.json")
                    or status.get("phase") not in (None, "serving", "paused")):
                raise ValueError("old or changed equal-fence grant, or outstanding host attempt")
            if status:
                prior = status.get("grant") or {}
                proof = self.inspect_settlement(status) if self.inspect_settlement else {}
                if (not prior or proof.get("disposition") != status["phase"] or
                        any(proof.get(key) != prior.get(key) for key in ("operation", "next_generation", "fence"))
                        or proof.get("digest") != status.get("digest")
                        or proof.get("revision") != status.get("revision")
                        or proof.get("container_id") != (status.get("candidate") or status.get("stopped_container"))):
                    raise ValueError("existing host runtime has no matching settled disposition")
            with tempfile.NamedTemporaryFile(dir=self.root, mode="w", delete=False) as out:
                json.dump(payload, out, sort_keys=True)
                out.flush()
                os.fsync(out.fileno())
            os.replace(out.name, self.path)
            directory = os.open(self.root, os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)

    @staticmethod
    def private_regular(data):
        info = os.fstat(data.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("grant requires a private protected file")

    def read(self, filename):
        try:
            fd = os.open(self.root / filename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except FileNotFoundError:
            return None
        with os.fdopen(fd, "r") as data:
            self.private_regular(data)
            return json.load(data)

    def grant_readback(self):
        return self.read(self.path.name)

    def verified(self, grant, mode):
        if grant["mode"] != mode or self.grant_readback() != grant:
            raise ValueError("host action is outside the active immutable grant")

    def release(self, grant):
        self.verified(grant, "tentative")
        self.coordinator("release", grant["image"], grant["revision"], grant["operation"])

    def status(self, operation):
        return json.loads(self.coordinator("status", operation))

    def confirm(self, grant, attempt):
        self.verified(grant, "tentative")
        self.coordinator("confirm", grant["image"], grant["revision"], grant["operation"], attempt)

    def restore(self, grant):
        self.verified(grant, "recovery")
        self.operator("restore", grant["image"], grant["revision"], "--operation", grant["operation"])
