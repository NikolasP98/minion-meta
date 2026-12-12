"""Owned route readback for the private S1 fixture on Linux."""

import json
import os
from pathlib import Path
import socket
import stat
import struct
import subprocess

HERE = Path(__file__).resolve().parent
REMOTE_WORK = Path("/home/nikolas/.local/state/minion-item136-s1")
WORK = Path(".local/state/minion-item136-s1")


def checked(condition, detail):
    if not condition:
        raise ValueError(f"fixture route {detail}")


def record(path):
    info = path.lstat()
    checked(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077,
            "requires a private operator record")
    return json.loads(path.read_text())


def backend(bridge):
    route = bridge / "route.json"
    if not route.exists():
        return "protopi"
    name = record(route)["backend"]
    checked(name in ("protopi", "local"), "uses an unsupported backend")
    return name


def command(bridge, program, *args):
    if backend(bridge) == "local":
        if program == "docker":
            return ["docker", *args]
        return [str(Path.home() / WORK / "gateway-fixture.sh"), *args]
    executable = "docker" if program == "docker" else str(REMOTE_WORK / "gateway-fixture.sh")
    return ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
            "nikolas@protopi", executable, *args]


def process(registration):
    pid = registration["pid"]
    checked(type(pid) is int and pid > 1, "process PID is invalid")
    proc = Path(f"/proc/{pid}")
    start = (proc / "stat").read_text().rsplit(")", 1)[1].split()[19]
    checked(start == registration["start_ticks"] and proc.stat().st_uid == os.getuid(),
            "owner or process start changed")
    args = (proc / "cmdline").read_bytes().rstrip(b"\x00").decode().split("\x00")
    return pid, args


def relay_args(bridge, work, local):
    pairs = [("tcp:5199", f"unix:{bridge}/live/hub.sock")]
    if local:
        pairs += [("tcp:54421", "tcp:55421"), (f"unix:{bridge}/api.sock", "tcp:55421"),
                  (f"unix:{bridge}/sql.sock", "tcp:55422")]
        for slot, port in (("a", 18891), ("b", 18892)):
            pairs += [(f"tcp:{port}", f"unix:{work}/{slot}/gateway.sock"),
                      (f"unix:{bridge}/gateway-{slot}.sock", f"unix:{work}/{slot}/gateway.sock"),
                      (f"unix:{work}/{slot}/callback.sock", "tcp:5199")]
    return [endpoint for pair in pairs for endpoint in pair]


def unix_peer(path):
    info = path.lstat()
    checked(stat.S_ISSOCK(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077,
            "Unix endpoint is not an owned private socket")
    with socket.socket(socket.AF_UNIX) as transport:
        transport.settimeout(2)
        transport.connect(str(path))
        pid, uid, _ = struct.unpack("3i", transport.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    checked(pid > 1 and uid == os.getuid(), "Unix socket has an unexpected peer")
    return pid, info.st_ino


def tcp_owner(port, pid):
    rows = []
    for table in ("tcp", "tcp6"):
        path = Path(f"/proc/net/{table}")
        if not path.exists():
            continue
        for line in path.read_text().splitlines()[1:]:
            fields = line.split()
            address, encoded_port = fields[1].split(":")
            if fields[3] == "0A" and int(encoded_port, 16) == port:
                rows.append((address, fields[9]))
    checked(len(rows) == 1 and rows[0][0] == "0100007F",
            f"TCP {port} is not an exclusive IPv4 loopback listener")
    inode = rows[0][1]
    for fd in Path(f"/proc/{pid}/fd").iterdir():
        try:
            if os.readlink(fd) == f"socket:[{inode}]":
                return {"pid": pid, "inode": int(inode)}
        except FileNotFoundError:
            continue
    raise ValueError(f"fixture route TCP {port} does not belong to its registered owner")


def ssh_routes(bridge, slot):
    tunnel = record(bridge / "tunnel.json")
    pid, args = process(tunnel)
    expected = {f"{bridge}/api.sock:127.0.0.1:55421", f"{bridge}/sql.sock:127.0.0.1:55422"}
    port = {"a": 18891, "b": 18892}[slot]
    forward = {value for option, value in zip(args, args[1:]) if option == "-L"}
    reverse = {value for option, value in zip(args, args[1:]) if option == "-R"}
    checked(Path(args[0]).name == "ssh" and "nikolas@protopi" in args and "ExitOnForwardFailure=yes" in args
            and expected | {f"127.0.0.1:{port}:{REMOTE_WORK}/{slot}/gateway.sock"} <= forward
            and f"{REMOTE_WORK}/{slot}/callback.sock:127.0.0.1:5199" in reverse,
            "SSH forward arguments do not bind the selected fixture slot")
    return pid


def serving_routes(bridge, slot):
    route = record(bridge / "route.json")
    local = backend(bridge) == "local"
    relay, args = process(route["relay"])
    work = Path.home() / WORK
    checked(len(args) >= 2 and Path(args[0]).name == "node"
            and Path(args[1]).resolve() == HERE / "relay.mjs"
            and args[2:] == relay_args(bridge, work, local), "relay arguments do not match owned routes")
    hub_socket = unix_peer(bridge / "live/hub.sock")
    control_socket = unix_peer(bridge / "control/hub-identity.sock")
    checked(hub_socket[0] == control_socket[0], "Hub HTTP peer differs from protected supervisor")
    route_pid = relay if local else ssh_routes(bridge, slot)
    result = {
        "backend": route["backend"], "hub_http": tcp_owner(5199, relay),
        "hub_socket_inode": hub_socket[1], "hub_supervisor_pid": hub_socket[0],
        "browser_ws": tcp_owner({"a": 18891, "b": 18892}[slot], route_pid),
    }
    if local:
        callback = unix_peer(work / slot / "callback.sock")
        checked(callback[0] == relay, "callback socket does not belong to its registered relay")
        result["callback_socket_inode"] = callback[1]
    return result


def gateway_socket(path, container_pid):
    peer, inode = unix_peer(path)
    init = Path(f"/proc/{container_pid}/cgroup").read_bytes()
    checked(init == Path(f"/proc/{peer}/cgroup").read_bytes(), "Gateway socket peer is outside the container cgroup")
    print(inode)


if __name__ == "__main__":
    import sys

    try:
        if len(sys.argv) != 3 or not sys.argv[2].isdigit():
            raise ValueError("expected a Gateway socket and its container PID")
        gateway_socket(Path(sys.argv[1]), int(sys.argv[2]))
    except (ValueError, OSError) as error:
        sys.exit(str(error))
