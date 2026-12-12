"""Provision and verify a private rootless fixture engine on Protopi."""

import fcntl
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import time

from fixture_routes import callback_owner, record, unix_peer

WORK = Path.home() / ".local/state/minion-item136-s1-protopi"
ENGINE = "item136-protopi-engine.service"
EXPIRY = "item136-protopi-engine-expire"
SLICE = "item136protopi.slice"
CAPS = {"memory.max": "1677721600", "memory.swap.max": "0", "cpu.max": "200000 100000", "pids.max": "1024"}
SOCKET = WORK / "engine.sock"
DATA = WORK / "engine-data"
NETWORK = "item136-s1-qa"
PROJECT = "minion-hub-item136-s1"
TIMERS = (EXPIRY + ".timer", "item136-s1-supabase-expire.timer",
          "item136-s1-gateway-a-expire.timer", "item136-s1-gateway-b-expire.timer")
PROVISION = "item136-s1-supabase-provision.service"


def run(*args, **kwargs):
    return subprocess.check_output(args, text=True, timeout=40, **kwargs).strip()


def user(*args):
    return run("systemctl", "--user", *args)


def manager_group():
    manager = run("systemctl", "show", f"user@{os.getuid()}.service", "-p", "ControlGroup", "--value")
    if not manager.startswith("/") or manager == "/":
        raise ValueError("user manager has no dedicated cgroup")
    return Path("/sys/fs/cgroup" + manager)


def private_work():
    st = WORK.lstat()
    if (WORK.resolve() != WORK or not stat.S_ISDIR(st.st_mode)
            or st.st_uid != os.getuid() or st.st_mode & 0o077):
        raise ValueError("expected private Protopi fixture directory")


def subordinate_id(path):
    names = {str(os.getuid()), Path.home().name}
    return any(len(parts) == 3 and parts[0] in names and parts[1].isdigit() and parts[2].isdigit()
               and int(parts[2]) >= 65536 for parts in
               (line.split(":") for line in path.read_text().splitlines()))


def preflight():
    # TODO(handoff): T006 needs the approved Protopi host prerequisites and live replay.
    # See specs/170-paired-dev-release/protopi-qualification.md.
    reasons = []
    for executable in ("dockerd-rootless.sh", "dockerd", "docker", "rootlesskit", "slirp4netns", "newuidmap", "newgidmap"):
        if not shutil.which(executable):
            reasons.append(f"{executable} missing")
    for name in ("subuid", "subgid"):
        if not subordinate_id(Path("/etc") / name):
            reasons.append(f"no sufficient /etc/{name} allocation")
    delegated = set((manager_group() / "cgroup.controllers").read_text().split())
    if not {"cpu", "memory", "pids"} <= delegated:
        reasons.append("the user manager lacks cpu, memory or pids delegation")
    available = int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:"))) // 1024
    if available < 2112:
        reasons.append("available memory is below 2,112 MiB")
    return {"available_mib": available, "blockers": reasons}


def slice_group():
    expected = manager_group() / SLICE
    actual = user("show", SLICE, "-p", "ControlGroup", "--value")
    if not actual.startswith("/") or Path("/sys/fs/cgroup" + actual) != expected:
        raise ValueError("private slice is missing or outside the user manager")
    if any((expected / key).read_text().strip() != value for key, value in CAPS.items()):
        raise ValueError("private engine slice is missing its hard limits")
    return expected


def cgroup(pid):
    return [line.removeprefix("0::") for line in Path(f"/proc/{pid}/cgroup").read_text().splitlines()
            if line.startswith("0::")][0]


def verify():
    private_work()
    peer, _ = unix_peer(SOCKET)
    group = slice_group() / ENGINE
    if not Path("/sys/fs/cgroup" + cgroup(peer)).is_relative_to(group):
        raise ValueError("engine socket peer is outside the bounded engine service")
    active = user("show", ENGINE, "-p", "ActiveState", "--value")
    executable = (Path(f"/proc/{peer}/comm")).read_text().strip()
    if active != "active" or executable != "dockerd":
        raise ValueError("engine socket peer is not the active rootless dockerd")
    features, driver, version, root = run(
        "docker", "--host", f"unix://{SOCKET}", "info", "--format",
        '{{json .SecurityOptions}}|{{.CgroupDriver}}|{{.CgroupVersion}}|{{.DockerRootDir}}',
        env=docker_env(),
    ).split("|")
    if ("name=rootless" not in json.loads(features) or (driver, version, Path(root)) != ("systemd", "2", DATA)):
        raise ValueError("engine does not have the dedicated rootless data and cgroup boundary")
    if idle_unit(EXPIRY + ".timer"):
        raise ValueError("private engine expiry is inactive")
    return str(slice_group()).removeprefix("/sys/fs/cgroup")


def docker_env():
    env = dict(os.environ)
    for key in ("DOCKER_CONTEXT", "DOCKER_TLS", "DOCKER_TLS_VERIFY", "DOCKER_CERT_PATH"):
        env.pop(key, None)
    return {**env, "DOCKER_HOST": f"unix://{SOCKET}", "DOCKER_CONFIG": str(WORK / "docker-config")}


def idle_unit(unit):
    return user("show", unit, "-p", "ActiveState", "--value") in ("inactive", "failed")


def fresh_data_root():
    # A failed or retained run owns its data root permanently. Each run starts with absent paths.
    for name in ("engine.sock", "engine-data", "engine-exec", "engine.pid", "docker-config",
                 "engine-config.json", "rootlesskit", "engine-closed.json"):
        if os.path.lexists(WORK / name):
            raise ValueError(f"new engine requires an absent {name}")


def start_locked():
    if (not (idle_unit(ENGINE) and idle_unit(EXPIRY + ".timer"))
            or remaining_cgroup(manager_group() / SLICE)):
        raise ValueError("an engine, expiry or process already owns this fixture")
    fresh_data_root()
    (WORK / "docker-config").mkdir(mode=0o700)
    # The staged single-platform image ID is its config digest. Keep classic
    # image identity on the private engine even on Docker 29's fresh data root.
    config = WORK / "engine-config.json"
    with config.open("x") as stream:
        stream.write('{"features":{"containerd-snapshotter":false}}\n')
    user("set-property", "--runtime", SLICE, "MemoryMax=1600M", "MemorySwapMax=0", "CPUQuota=200%", "TasksMax=1024")
    user("start", SLICE)
    slice_group()
    run("systemd-run", "--user", "--quiet", "--unit", EXPIRY, "--on-active=120m",
        "systemctl", "--user", "stop", ENGINE)
    # Transient user services do not inherit the caller's tool path.
    tool_path = ":".join(dict.fromkeys(str(Path(shutil.which(name)).resolve().parent) for name in
                        ("dockerd-rootless.sh", "rootlesskit", "dockerd", "slirp4netns", "newuidmap", "newgidmap")))
    run("systemd-run", "--user", "--quiet", "--unit", ENGINE.removesuffix(".service"),
        f"--slice={SLICE}", "--property=Delegate=yes", "--property=KillMode=control-group",
        "--property=TimeoutStopSec=45s", "--property=RuntimeMaxSec=120m",
        f"--setenv=PATH={tool_path}:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "--setenv=DOCKERD_ROOTLESS_ROOTLESSKIT_FLAGS=--disable-host-loopback",
        f"--setenv=DOCKERD_ROOTLESS_ROOTLESSKIT_STATE_DIR={WORK / 'rootlesskit'}",
        shutil.which("dockerd-rootless.sh"), "--host", f"unix://{SOCKET}", "--config-file", str(config),
        "--data-root", str(DATA), "--exec-root", str(WORK / "engine-exec"), "--pidfile", str(WORK / "engine.pid"),
        "--cgroup-parent", SLICE)
    try:
        for _ in range(100):
            if SOCKET.is_socket() and SOCKET.lstat().st_uid == os.getuid():
                SOCKET.chmod(0o600)
                print(verify())
                return
            time.sleep(0.2)
        raise ValueError("private engine did not bind its Unix socket")
    except (ValueError, OSError, subprocess.SubprocessError):
        user("stop", ENGINE, EXPIRY + ".timer")
        raise


def start():
    private_work()
    report = preflight()
    if report["blockers"]:
        raise ValueError("; ".join(report["blockers"]))
    with (WORK / "engine.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        start_locked()


def docker(*args):
    return run("docker", "--host", f"unix://{SOCKET}", *args, env=docker_env())


def daemon_inventory():
    # This daemon is dedicated to the fixture. Any unexpected label remains visible.
    containers = [json.loads(line) for line in docker(
        "ps", "-a", "--format", '{{json .}}').splitlines()]
    networks = [json.loads(line) for line in docker(
        "network", "ls", "--format", '{{json .}}').splitlines()]
    volumes = [json.loads(line) for line in docker(
        "volume", "ls", "--format", '{{json .}}').splitlines()]
    return {
        "containers": [{"name": row["Names"], "labels": row["Labels"]} for row in containers],
        "networks": [{"name": row["Name"], "labels": row["Labels"]} for row in networks
                     if (row["Name"], row["Driver"]) not in (("bridge", "bridge"), ("host", "host"), ("none", "null"))],
        "retained_volumes": [{"name": row["Name"], "labels": row["Labels"]} for row in volumes],
    }


def retained_volumes_valid(volumes):
    return all(row["name"] == f"supabase_db_{PROJECT}"
               and f"com.supabase.cli.project={PROJECT}" in row["labels"].split(",") for row in volumes)


def stop_engine():
    verify()
    inventory = daemon_inventory()
    if inventory["containers"] or not retained_volumes_valid(inventory["retained_volumes"]):
        raise ValueError("private engine still has containers or an unrecognized volume")
    if inventory["networks"]:
        if inventory["networks"] != [{"name": NETWORK, "labels": "minion.item=136-s1-network"}]:
            raise ValueError("private engine has an unrecognized network")
        details, = json.loads(docker("network", "inspect", NETWORK))
        if details.get("Containers") or details["Labels"] != {"minion.item": "136-s1-network"}:
            raise ValueError("fixture network still has attached endpoints or different labels")
        docker("network", "rm", NETWORK)
    inventory = daemon_inventory()
    if inventory["containers"] or inventory["networks"] or not retained_volumes_valid(inventory["retained_volumes"]):
        raise ValueError("private engine inventory changed during shutdown")
    if not all(idle_unit(unit) for unit in (*TIMERS[1:], PROVISION)):
        raise ValueError("fixture provision or slot units are still active")
    user("stop", ENGINE, TIMERS[0])
    require_stopped_engine()
    write_private(WORK / "engine-closed.json", {**inventory, "observed_at_ns": time.time_ns(),
                                                "data_inode": DATA.stat().st_ino})
    print(json.dumps(inventory))


def live_start(pid, start):
    if type(pid) is not int or pid <= 1 or not isinstance(start, str) or not start.isdecimal():
        raise ValueError("invalid registered process identity")
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    except FileNotFoundError:
        return False
    return fields[0] != "Z" and fields[19] == start


def unit_remaining(unit):
    state = user("show", unit, "-p", "ActiveState", "--value")
    if state not in ("inactive", "failed", "active", "activating", "deactivating", "reloading", "maintenance", "refreshing"):
        raise ValueError(f"systemd state could not be verified for {unit}")
    return state not in ("inactive", "failed")


def unreadable(error):
    raise error


def private_tree(path):
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return ()
    if not stat.S_ISDIR(mode):
        raise ValueError(f"unexpected runtime directory type for {path}")
    return os.walk(path, onerror=unreadable)


def remaining_cgroup(group):
    return [int(pid) for root, _, files in private_tree(group) if "cgroup.procs" in files
            for pid in (Path(root) / "cgroup.procs").read_text().split()]


def unit_processes(unit):
    cgroup_path = user("show", unit, "-p", "ControlGroup", "--value")
    if not cgroup_path:
        return []
    path = Path("/sys/fs/cgroup" + cgroup_path)
    if not cgroup_path.startswith("/") or not path.is_relative_to(manager_group()):
        raise ValueError(f"unable to confirm a private control group for {unit}")
    return remaining_cgroup(path)


def require_stopped_engine():
    if (os.path.lexists(SOCKET) or engine_sockets() or unit_remaining(ENGINE)
            or remaining_cgroup(manager_group() / SLICE)):
        raise ValueError("private engine still owns a socket, service or process")


def write_private(path, value):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
        json.dump(value, stream)


def register_tunnel():
    peers = [callback_owner(WORK / slot / "callback.sock") for slot in ("a", "b")]
    if (peers[0]["pid"], peers[0]["start_ticks"]) != (peers[1]["pid"], peers[1]["start_ticks"]):
        raise ValueError("the two callback listeners belong to different SSH sessions")
    write_private(WORK / "registered-tunnel.json", peers[0])


def engine_sockets():
    return [str(path.relative_to(WORK)) for runtime in ("engine-exec", "rootlesskit")
            for root, _, files in private_tree(WORK / runtime) for name in files
            if stat.S_ISSOCK((path := Path(root) / name).lstat().st_mode)]


def host_inventory():
    private_work()
    sockets = [str(path.relative_to(WORK)) for path in (SOCKET, *(WORK / slot / endpoint
               for slot in ("a", "b") for endpoint in ("gateway.sock", "callback.sock"))) if os.path.lexists(path)]
    sockets += engine_sockets()
    unit_names = (ENGINE, EXPIRY + ".service", *TIMERS, PROVISION, "item136-s1-supabase-expire.service",
                  "item136-s1-gateway-a-expire.service", "item136-s1-gateway-b-expire.service")
    units = [unit for unit in unit_names if unit_remaining(unit)]
    processes = remaining_cgroup(manager_group() / SLICE)
    processes += [pid for unit in unit_names if unit.endswith(".service") for pid in unit_processes(unit)]
    registration = WORK / "registered-tunnel.json"
    if os.path.lexists(registration):
        tunnel = record(registration)
        if live_start(tunnel["pid"], tunnel["start_ticks"]):
            processes.append(tunnel["pid"])
    if os.path.lexists(SOCKET):
        verify()
        inventory = daemon_inventory()
    elif os.path.lexists(DATA):
        inventory = record(WORK / "engine-closed.json")
        if inventory["data_inode"] != DATA.stat().st_ino or not retained_volumes_valid(inventory["retained_volumes"]):
            raise ValueError("closed engine does not match the retained fixture volume evidence")
    else:
        inventory = {"containers": [], "networks": [], "retained_volumes": []}
    return {"containers": inventory["containers"], "networks": inventory["networks"],
            "retained_volumes": inventory["retained_volumes"],
            "sockets": sockets, "units": units, "processes": sorted(set(processes))}


def main():
    action, = sys.argv[1:]
    if action == "engine-preflight":
        report = preflight()
        print(json.dumps(report))
        return bool(report["blockers"])
    if action == "engine-start":
        start()
    elif action == "engine-stop":
        stop_engine()
    elif action == "verify":
        print(verify())
    elif action == "inventory-v2":
        print(json.dumps(host_inventory()))
    elif action == "register-tunnel":
        private_work()
        register_tunnel()
    else:
        raise ValueError("unrecognized Protopi engine command")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, IndexError, subprocess.SubprocessError) as error:
        sys.exit(f"fixture engine refused: {error}")
