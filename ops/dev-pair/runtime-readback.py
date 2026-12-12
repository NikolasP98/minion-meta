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

from fixture_routes import OPERATOR_UNITS, PROTOPI_BROWSER_PORT, backend, command, record, serving_routes
from protopi_engine import live_start, retained_volumes_valid, unit_processes, unit_remaining


def host(bridge, *args):
    return subprocess.check_output(command(bridge, "control", *args), timeout=20, text=True)


def working_bridge(path):
    bridge = path.resolve(strict=True)
    info = bridge.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("expected a private operator bridge")
    return bridge


def live(bridge, operation, slot):
    before = json.loads(host(bridge, "proof", slot))
    routes = serving_routes(bridge, slot)
    endpoint = bridge / "control/hub-identity.sock"
    info = endpoint.lstat()
    if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("expected protected Hub supervisor endpoint")
    with socket.socket(socket.AF_UNIX) as control:
        control.settimeout(25)
        control.connect(str(endpoint))
        control.sendall(operation.encode() + b"\n")
        hub = json.loads(control.makefile("rb").readline(8192))
    if (hub.get("operation") != operation or json.loads(host(bridge, "proof", slot)) != before
            or serving_routes(bridge, slot) != routes):
        raise ValueError("running Hub operation or Gateway process changed during readback")
    return {**hub, "slot": slot, "gateway": before, "routes": routes}


def empty(bridge, operation):
    local = backend(bridge) == "local"
    if local:
        inventory = {"containers": host(bridge, "inventory").splitlines(), "networks": [], "units": [],
                     "processes": [], "sockets": [], "retained_volumes": [], "tcp_listeners": []}
    else:
        inventory = json.loads(host(bridge, "inventory-v2"))
        scope = record(bridge / "route.json")["scope_id"]
        if not re.fullmatch(r"[0-9a-f]{32}", scope) or inventory.pop("scope_id", None) != scope:
            raise ValueError("fixture cleanup belongs to another engine scope")
        expected = {"containers", "networks", "units", "processes", "sockets", "retained_volumes", "tcp_listeners"}
        if set(inventory) != expected or any(not isinstance(v, list) for v in inventory.values()):
            raise ValueError("fixture cleanup returned an incomplete host inventory")
        if not retained_volumes_valid(inventory["retained_volumes"]):
            raise ValueError("fixture cleanup returned unexpected retained volumes")
    endpoints = sorted(path.name for folder in (bridge, bridge / "live", bridge / "control")
                       for path in folder.iterdir() if path.suffix == ".sock")
    ports = (5199, 54421, 18891, 18892) if local else (5199, 54421, 18891, 18892, PROTOPI_BROWSER_PORT)
    for port in ports:
        with socket.socket() as probe:
            probe.settimeout(0.2)
            result = probe.connect_ex(("127.0.0.1", port))
            if result == 0:
                endpoints.append(f"tcp:{port}")
            elif result != errno.ECONNREFUSED:
                raise ValueError(f"fixture TCP {port} absence uncertain ({errno.errorcode.get(result, result)})")
    if local:
        registrations = [record(bridge / "route.json")["relay"]]
    else:
        inventory["units"] += [unit for unit in OPERATOR_UNITS.values() if unit_remaining(unit)]
        inventory["processes"] += [pid for unit in OPERATOR_UNITS.values() for pid in unit_processes(unit)]
        registrations = [record(bridge / "tunnel.json"), record(bridge / "route.json")["relay"]]
    inventory["processes"] += [info["pid"] for info in registrations if info["pid"] is not None
                               and live_start(info["pid"], info["start_ticks"])]
    inventory["sockets"] += endpoints
    return {"operation": operation, "observed_at_ns": time.time_ns(), "scope": "synthetic-loopback",
            "inventory": inventory}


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
