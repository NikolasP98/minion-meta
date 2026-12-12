"""Protected grant-file and command protocol for the disposable #419 adapter."""

import json
import os
from pathlib import Path
import stat
import tempfile


class HostGrant:
    def __init__(self, root, coordinator, operator):
        self.root = Path(root).resolve(strict=True)
        stat_info = self.root.stat()
        if stat_info.st_uid != os.getuid() or stat_info.st_mode & 0o077:
            raise ValueError("grant directory must be private to the controller principal")
        self.path = self.root / "paired-grant.json"
        self.coordinator = coordinator
        self.operator = operator

    def grant(self, payload):
        previous = self.grant_readback()
        if previous:
            if previous == payload:
                return
            if payload["fence"] <= previous["fence"]:
                raise ValueError("old or changed equal-fence grant")
        with tempfile.NamedTemporaryFile(dir=self.root, mode="w", delete=False) as out:
            json.dump(payload, out, sort_keys=True)
            out.flush()
            os.fsync(out.fileno())
        os.replace(out.name, self.path)
        fd = os.open(self.root, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def grant_readback(self):
        try:
            fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except FileNotFoundError:
            return None
        with os.fdopen(fd, "r") as data:
            info = os.fstat(data.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise ValueError("grant requires a private protected file")
            return json.load(data)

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
