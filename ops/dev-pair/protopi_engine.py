"""Provision and verify a private rootless fixture engine on Protopi."""

import errno
import fcntl
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time

from fixture_routes import callback_owner, record, tcp_listener, unix_peer

WORK = Path.home() / ".local/state/minion-item136-s1-protopi"
ENGINE = "item136-protopi-engine.service"
EXPIRY = "item136-protopi-engine-expire"
HARD_STOP = "item136-protopi-engine-hard-stop"
CLOSE = "item136-protopi-engine-close.service"
SLICE = "item136protopi.slice"
CAPS = {"memory.max": "1677721600", "memory.swap.max": "0", "cpu.max": "200000 100000", "pids.max": "1024"}
SOCKET = WORK / "engine.sock"
DATA = WORK / "engine-data"
NETWORK = "item136-s1-qa"
PROJECT = "minion-hub-item136-s1"
ENGINE_TIMERS = (EXPIRY + ".timer", HARD_STOP + ".timer")
PROJECT_TIMERS = ("item136-s1-supabase-expire.timer", "item136-s1-gateway-a-expire.timer",
                  "item136-s1-gateway-b-expire.timer")
PROVISION = "item136-s1-supabase-provision.service"
PROJECT_UNITS = (*PROJECT_TIMERS, PROVISION, *(unit.removesuffix(".timer") + ".service" for unit in PROJECT_TIMERS))
UNITS = (ENGINE, CLOSE, *ENGINE_TIMERS, EXPIRY + ".service", HARD_STOP + ".service", *PROJECT_UNITS)
PORTS = (55421, 55422)
MIB = 1024**2
RESERVE = 512 * MIB


def run(*args, timeout=40, **kwargs):
    return subprocess.check_output(args, text=True, timeout=timeout, **kwargs).strip()


def user(*args, timeout=40):
    return run("systemctl", "--user", *args, timeout=timeout)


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


def data_inode():
    data = DATA.lstat()
    if not stat.S_ISDIR(data.st_mode) or data.st_uid != os.getuid():
        raise ValueError("expected an owned private data directory")
    return data.st_ino


def subordinate_id(path):
    names = {str(os.getuid()), Path.home().name}
    return any(len(parts) == 3 and parts[0] in names and parts[1].isdigit() and parts[2].isdigit()
               and int(parts[2]) >= 65536 for parts in
               (line.split(":") for line in path.read_text().splitlines()))


def available_memory():
    return int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines()
                    if line.startswith("MemAvailable:"))) * 1024


def reserved_listeners():
    listeners = []
    for table in ("tcp", "tcp6"):
        for line in Path(f"/proc/net/{table}").read_text().splitlines()[1:]:
            fields = line.split()
            address, encoded = fields[1].split(":")
            port = int(encoded, 16)
            if fields[3] == "0A" and port in PORTS:
                listeners.append({"family": table, "address_hex": address, "port": port, "inode": int(fields[9])})
    return sorted(listeners, key=lambda row: (row["port"], row["family"], row["inode"]))


def require_ports_free():
    listeners = reserved_listeners()
    if listeners:
        raise ValueError(f"reserved host TCP listeners are present: {json.dumps(listeners)}")


def project_ports():
    pids = remaining_cgroup(slice_group() / ENGINE)
    return {str(port): tcp_listener(port, pids) for port in PORTS}


def slot_reserve():
    parent = slice_group()
    maximum = int((parent / "memory.max").read_text())
    current = int((parent / "memory.current").read_text())
    available = available_memory()
    # Keep the existing slot floor and also charge every byte the parent can still allocate.
    required = RESERVE + max(768 * MIB, maximum - current)
    print(json.dumps({"available_bytes": available, "required_bytes": required, "parent_current_bytes": current,
                      "parent_max_bytes": maximum}))
    if available < required:
        raise ValueError("host reserve cannot cover remaining aggregate parent growth")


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
    available = available_memory() // MIB
    if available < 2112:
        reasons.append("available memory is below 2,112 MiB")
    listeners = reserved_listeners()
    if listeners:
        reasons.append("reserved host TCP listeners are present")
    return {"available_mib": available, "blockers": reasons, "tcp_listeners": listeners}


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
    if idle_unit(HARD_STOP + ".timer"):
        raise ValueError("private engine hard-stop timer is inactive")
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
                 "engine-config.json", "rootlesskit", "engine-closed.json", "engine-drained.json",
                 "engine-draining.json", "engine-scope.json"):
        if os.path.lexists(WORK / name):
            raise ValueError(f"new engine requires an absent {name}")


def start_locked():
    if (not all(idle_unit(unit) for unit in UNITS)
            or remaining_cgroup(manager_group() / SLICE)):
        raise ValueError("an engine, expiry or process already owns this fixture")
    fresh_data_root()
    require_ports_free()
    write_private(WORK / "engine-scope.json", {"id": secrets.token_hex(16)})
    (WORK / "docker-config").mkdir(mode=0o700)
    # Docker 29.3 can create this directory without search permission.
    # Keep the private socket inventory readable to the owning operator.
    (WORK / "engine-exec").mkdir(mode=0o700)
    (WORK / "engine-exec/libnetwork").mkdir(mode=0o700)
    # The staged single-platform image ID is its config digest. Keep classic
    # image identity on the private engine even on Docker 29's fresh data root.
    config = WORK / "engine-config.json"
    with config.open("x") as stream:
        stream.write('{"features":{"containerd-snapshotter":false}}\n')
    user("set-property", "--runtime", SLICE, "MemoryMax=1600M", "MemorySwapMax=0", "CPUQuota=200%", "TasksMax=1024")
    user("start", SLICE)
    slice_group()
    run("systemd-run", "--user", "--quiet", "--unit", HARD_STOP, "--on-active=120m", f"--slice={SLICE}",
        "systemctl", "--user", "--no-block", "stop", SLICE)
    run("systemd-run", "--user", "--quiet", "--unit", EXPIRY, "--on-active=110m", f"--slice={SLICE}",
        "--property=RuntimeMaxSec=240s", "--property=TimeoutStopSec=10s",
        sys.executable, "-B", str(Path(__file__).resolve()), "engine-expire")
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
        user("stop", ENGINE, *ENGINE_TIMERS)
        raise


def start():
    private_work()
    report = preflight()
    if report["blockers"]:
        raise ValueError("; ".join(report["blockers"]))
    with (WORK / "engine.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        start_locked()


def docker(*args, timeout=40):
    return run("docker", "--host", f"unix://{SOCKET}", *args, env=docker_env(), timeout=timeout)


def daemon_inventory():
    # This daemon is dedicated to the fixture. Any unexpected label remains visible.
    containers = [json.loads(line) for line in docker(
        "ps", "-a", "--no-trunc", "--format", '{{json .}}').splitlines()]
    networks = [json.loads(line) for line in docker(
        "network", "ls", "--format", '{{json .}}').splitlines()]
    volumes = [json.loads(line) for line in docker(
        "volume", "ls", "--format", '{{json .}}').splitlines()]
    return {
        "containers": [{"id": row["ID"], "name": row["Names"], "labels": row["Labels"]}
                       for row in containers],
        "networks": [{"name": row["Name"], "labels": row["Labels"]} for row in networks
                     if (row["Name"], row["Driver"]) not in (("bridge", "bridge"), ("host", "host"), ("none", "null"))],
        "retained_volumes": [{"name": row["Name"], "labels": row["Labels"]} for row in volumes],
    }


def retained_volumes_valid(volumes):
    return all(row["name"] == f"supabase_db_{PROJECT}"
               and f"com.supabase.cli.project={PROJECT}" in row["labels"].split(",") for row in volumes)


def require_parent_member():
    parent = str(slice_group()).removeprefix("/sys/fs/cgroup")
    if not cgroup(os.getpid()).startswith(parent + "/"):
        raise ValueError("fixture worker is outside the bounded parent")


def drain_owned_containers(containers):
    known = {f"supabase_{role}_{PROJECT}": f"com.supabase.cli.project={PROJECT}"
             for role in ("db", "auth", "kong", "rest")}
    known.update({f"item136-s1-gateway-{slot}": "minion.item=136-s1" for slot in ("a", "b")})
    known["item136-s1-cgroup-probe"] = "minion.item=136-s1-budget"
    if any(known.get(row["name"]) not in row["labels"].split(",") for row in containers):
        raise ValueError("expiry found an unrecognized container or label")
    if containers:
        docker("stop", "--timeout", "35", *(row["id"] for row in containers), timeout=55)
    remaining = daemon_inventory()["containers"]
    if remaining:
        # Docker can reorder labels and automatically remove some stopped containers.
        # An ID cannot change labels or refer to a replacement with the same name.
        owned = {row["id"] for row in containers}
        if any(row["id"] not in owned for row in remaining):
            raise ValueError("expiry inventory changed during stop")
        docker("rm", *(row["id"] for row in remaining))


def verified_drain():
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
    if not all(idle_unit(unit) for unit in PROJECT_UNITS):
        raise ValueError("fixture provision or slot units are still active")
    require_ports_free()
    receipt = {**inventory, "observed_at_ns": time.time_ns(), "data_inode": data_inode()}
    write_private(WORK / "engine-drained.json", receipt)
    return receipt


def close_worker(expire):
    require_parent_member()
    verify()
    inventory = daemon_inventory()
    if not expire and inventory["containers"]:
        raise ValueError("private engine still has containers")
    with (WORK / "engine.lock").open("a") as lifecycle:
        fcntl.flock(lifecycle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if not (WORK / "engine-draining.json").exists():
            write_private(WORK / "engine-draining.json", {"observed_at_ns": time.time_ns()})
        if expire:
            stop_active(PROJECT_UNITS)
            drain_owned_containers(daemon_inventory()["containers"])
        with (WORK / "provision.lock").open("a") as provision, (WORK / "gateway.lock").open("a") as gateway:
            for lease in (provision, gateway):
                # This worker has a bounded systemd lifetime. Let the stopped slot's wrapper exit.
                fcntl.flock(lease, fcntl.LOCK_EX)
            if (WORK / "engine-drained.json").exists():
                raise ValueError("verified drain already recorded; inspect or recover the stopped engine")
            if expire:
                remove_stale_slot_sockets()
            receipt = verified_drain()
            user("stop", ENGINE, timeout=55)
            finish_close(receipt, ignore_self=True)
            stop_active(ENGINE_TIMERS)


def stop_engine():
    verify()
    run("systemd-run", "--user", "--quiet", "--wait", "--collect", "--unit", CLOSE.removesuffix(".service"),
        f"--slice={SLICE}", "--property=RuntimeMaxSec=240s", "--property=TimeoutStopSec=10s",
        sys.executable, "-B", str(Path(__file__).resolve()), "engine-close-worker", timeout=255)
    print((WORK / "engine-closed.json").read_text())


def finish_close(inventory, *, ignore_self=False):
    require_stopped_engine(ignore_self=ignore_self)
    require_ports_free()
    if (inventory["data_inode"] != data_inode() or inventory["containers"] or inventory["networks"]
            or not retained_volumes_valid(inventory["retained_volumes"])):
        raise ValueError("drain receipt does not certify this private data root")
    write_private(WORK / "engine-closed.json", {**inventory, "closed_at_ns": time.time_ns()})
    print(json.dumps(inventory))


def recover_engine():
    private_work()
    require_stopped_engine()
    if not (WORK / "engine-drained.json").is_file():
        raise ValueError("dead engine has no verified drain; quarantine the retained scope without settling the journal")
    if any(unit_remaining(unit) for unit in UNITS):
        raise ValueError("fixture units have not stopped")
    finish_close(record(WORK / "engine-drained.json"))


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


def stop_active(units):
    active = [unit for unit in units if unit_remaining(unit)]
    if active:
        user("stop", *active, timeout=55)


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


def require_stopped_engine(*, ignore_self=False):
    processes = remaining_cgroup(manager_group() / SLICE)
    if ignore_self:
        processes = [pid for pid in processes if pid != os.getpid()]
    if os.path.lexists(SOCKET) or engine_sockets() or unit_remaining(ENGINE) or processes:
        raise ValueError("private engine still owns a socket, service or process")


def write_private(path, value):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
        json.dump(value, stream)
        stream.flush()
        os.fsync(stream.fileno())
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def register_tunnel():
    peers = [callback_owner(WORK / slot / "callback.sock") for slot in ("a", "b")]
    if (peers[0]["pid"], peers[0]["start_ticks"]) != (peers[1]["pid"], peers[1]["start_ticks"]):
        raise ValueError("the two callback listeners belong to different SSH sessions")
    write_private(WORK / "registered-tunnel.json", peers[0])


def engine_sockets():
    return [str(path.relative_to(WORK)) for runtime in ("engine-exec", "rootlesskit")
            for root, _, files in private_tree(WORK / runtime) for name in files
            if stat.S_ISSOCK((path := Path(root) / name).lstat().st_mode)]


def socket_paths():
    paths = (SOCKET, *(WORK / slot / endpoint for slot in ("a", "b") for endpoint in ("gateway.sock", "callback.sock")))
    return [str(path.relative_to(WORK)) for path in paths if os.path.lexists(path)] + engine_sockets()


def owned_processes():
    processes = remaining_cgroup(manager_group() / SLICE)
    processes += [pid for unit in UNITS if unit.endswith(".service") for pid in unit_processes(unit)]
    registration = WORK / "registered-tunnel.json"
    if os.path.lexists(registration):
        tunnel = record(registration)
        if live_start(tunnel["pid"], tunnel["start_ticks"]):
            processes.append(tunnel["pid"])
    return sorted(set(processes))


def assert_stale_socket(path):
    info = path.lstat()
    if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid():
        raise ValueError(f"unexpected fixture socket identity at {path}")
    with socket.socket(socket.AF_UNIX) as probe:
        probe.settimeout(1)
        if probe.connect_ex(str(path)) != errno.ECONNREFUSED:
            raise ValueError(f"socket absence cannot be verified at {path}")


def remove_stale_slot_sockets():
    for slot in ("a", "b"):
        path = WORK / slot / "gateway.sock"
        if os.path.lexists(path):
            assert_stale_socket(path)
            path.unlink()


def quarantine_engine():
    private_work()
    with (WORK / "engine.lock").open("a") as lifecycle:
        fcntl.flock(lifecycle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if not DATA.is_dir() or (WORK / "engine-closed.json").exists():
            raise ValueError("quarantine requires an unclosed private data root")
        # Stop only dormant scope timers after verifying there are no managed processes.
        if owned_processes() or any(unit_remaining(unit) for unit in UNITS if unit.endswith(".service")):
            raise ValueError("cannot quarantine a running fixture")
        require_ports_free()
        for socket_path in socket_paths():
            assert_stale_socket(WORK / socket_path)
        stop_active((*ENGINE_TIMERS, *PROJECT_TIMERS))
        if owned_processes() or any(unit_remaining(unit) for unit in UNITS):
            raise ValueError("fixture units or processes reappeared during quarantine")
        require_ports_free()
        archive = Path(tempfile.mkdtemp(prefix=f"{WORK.name}-quarantine-", dir=WORK.parent))
        write_private(archive / "quarantine.json", {"observed_at_ns": time.time_ns(), "inventory": "unknown",
                                                      "settles_pending": False, "data_inode": data_inode()})
        WORK.rename(archive / "scope")
    print(json.dumps({"quarantined_scope": str(archive / "scope"), "settles_pending": False}))


def host_inventory():
    private_work()
    sockets = socket_paths()
    units = [unit for unit in UNITS if unit_remaining(unit)]
    processes = owned_processes()
    if os.path.lexists(SOCKET):
        verify()
        inventory = daemon_inventory()
    else:
        if not (WORK / "engine-closed.json").is_file():
            raise ValueError("dead engine inventory is unknown; recover or quarantine the private scope")
        inventory = record(WORK / "engine-closed.json")
        if inventory["data_inode"] != data_inode() or not retained_volumes_valid(inventory["retained_volumes"]):
            raise ValueError("closed engine does not match the retained fixture volume evidence")
    return {"containers": inventory["containers"], "networks": inventory["networks"],
            "retained_volumes": inventory["retained_volumes"],
            "sockets": sockets, "units": units, "processes": processes, "tcp_listeners": reserved_listeners(),
            "scope_id": record(WORK / "engine-scope.json")["id"]}


def main():
    action, = sys.argv[1:]
    if action == "engine-preflight":
        report = preflight()
        print(json.dumps(report))
        return bool(report["blockers"])
    if action == "engine-start":
        start()
    elif action == "engine-scope":
        private_work()
        print(record(WORK / "engine-scope.json")["id"])
    elif action == "engine-stop":
        stop_engine()
    elif action == "engine-close-worker":
        close_worker(expire=False)
    elif action == "engine-expire":
        close_worker(expire=True)
    elif action == "engine-recover":
        recover_engine()
    elif action == "engine-quarantine":
        quarantine_engine()
    elif action == "ports-free":
        require_ports_free()
    elif action == "project-ports":
        print(json.dumps(project_ports()))
    elif action == "slot-reserve":
        slot_reserve()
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
