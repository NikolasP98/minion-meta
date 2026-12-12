#!/usr/bin/env python3
"""Read independent runtime identities and scoped cleanup evidence from the operator host."""

import argparse
import errno
import json
import os
from pathlib import Path
import re
import socket
import stat
import subprocess
import time

HOST = "nikolas@protopi"
CONTROL = '~/.local/state/minion-item136-s1/gateway-fixture.sh'


def host(*command):
    return subprocess.check_output(
        ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
         HOST, CONTROL, *command], timeout=20, text=True)


def working_bridge(path):
    bridge = path.resolve(strict=True)
    info = bridge.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("expected a private operator bridge")
    return bridge


def live(bridge, operation, slot):
    before = json.loads(host("proof", slot))
    endpoint = bridge / "control/hub-identity.sock"
    info = endpoint.lstat()
    if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("expected protected Hub supervisor endpoint")
    with socket.socket(socket.AF_UNIX) as control:
        control.settimeout(25)
        control.connect(str(endpoint))
        control.sendall(operation.encode() + b"\n")
        hub = json.loads(control.makefile("rb").readline(8192))
    if hub.get("operation") != operation or json.loads(host("proof", slot)) != before:
        raise ValueError("running Hub operation or Gateway process changed during readback")
    return {**hub, "slot": slot, "gateway": before}


def empty(bridge, operation):
    remote = host("inventory").splitlines()
    endpoints = sorted(path.name for folder in (bridge, bridge / "live", bridge / "control")
                       for path in folder.glob("*.sock"))
    for port in (5199, 54421, 18891, 18892):
        with socket.socket() as probe:
            probe.settimeout(0.2)
            result = probe.connect_ex(("127.0.0.1", port))
            if result == 0:
                endpoints.append(f"tcp:{port}")
            elif result != errno.ECONNREFUSED:
                raise ValueError(f"fixture TCP {port} absence uncertain ({errno.errorcode.get(result, result)})")
    tunnel_file = bridge / "tunnel.json"
    tunnel_stat = tunnel_file.lstat()
    if not stat.S_ISREG(tunnel_stat.st_mode) or tunnel_stat.st_uid != os.getuid() or tunnel_stat.st_mode & 0o077:
        raise ValueError("expected private tunnel registration")
    tunnel = json.loads(tunnel_file.read_text())
    pid = tunnel["pid"]
    if pid is not None:
        if type(pid) is not int or pid <= 1:
            raise ValueError("invalid tunnel PID")
        stat_path = Path(f"/proc/{pid}/stat")
        try:
            current_start = stat_path.read_text().rsplit(")", 1)[1].split()[19]
        except FileNotFoundError:
            pid = None
        else:
            if tunnel["start_ticks"] != current_start:
                pid = None
    return {"operation": operation, "observed_at_ns": time.time_ns(), "scope": "synthetic-loopback",
            "remaining": {"containers": remote, "sockets": endpoints, "tunnel": pid}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bridge", type=Path)
    parser.add_argument("operation")
    parser.add_argument("endpoint", choices=("a", "b", "empty"))
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{64}", args.operation):
        raise ValueError("expected a full fixture operation ID")
    bridge = working_bridge(args.bridge)
    result = (empty(bridge, args.operation) if args.endpoint == "empty"
              else live(bridge, args.operation, args.endpoint))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit(f"fixture readback refused: {error}") from None
