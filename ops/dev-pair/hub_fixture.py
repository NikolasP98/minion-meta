#!/usr/bin/env python3
"""Guard, launch and inspect the synthetic Hub in its private network namespace."""

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import secrets
import select
import threading
import signal
import socket
import socketserver
import stat
import subprocess
import sys
import tarfile
import tempfile
import time

from fixture_guard import checked, private_file, verify

HERE = Path(__file__).resolve().parent
LIVE = Path("/live")
CONTROL = Path("/control")
ARCHIVE = Path("/fixture-archive")
STOCK_SQL = "postgresql://postgres:postgres@127.0.0.1:54422/postgres"
MODES = {"bootstrap", "migrate", "build", "seed-pair", "probe", "serve-built"}


def snapshot(archive, destination):
    allowed = {"build", "node_modules", "package.json", "release.json"}
    size = 0
    files = 0
    with tarfile.open(archive) as tf:
        for member in tf:
            name = PurePosixPath(member.name)
            checked(bool(name.parts) and name.parts[0] in allowed
                    and ".." not in name.parts and not name.is_absolute()
                    and (member.isreg() or member.isdir() or member.issym()), "archive entry")
            size += member.size
            files += 1
            checked(size <= 8 * 1024**3 and files <= 350_000, "archive resource budget")
            tf.extract(member, destination, filter="data")
    for link in destination.rglob("*"):
        if link.is_symlink():
            checked(link.resolve().is_relative_to(destination), "runtime dependency link")
    checked((destination / "build/index.js").is_file() and (destination / "node_modules").is_dir(),
            "runtime dependency closure")


def fingerprint(root):
    result = hashlib.sha256()
    for file in sorted(root.rglob("*")):
        key = file.relative_to(root).as_posix()
        if file.is_symlink():
            payload = ("link", os.readlink(file))
        elif file.is_file():
            with file.open("rb") as stream:
                payload = ("file", hashlib.file_digest(stream, "sha256").hexdigest())
        else:
            continue
        result.update(json.dumps((key, payload), separators=(",", ":")).encode() + b"\n")
    return result.hexdigest()


@contextmanager
def managed(command, env=None):
    process = subprocess.Popen(command, env=env)
    try:
        yield process
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def wait_relays(process):
    for _ in range(60):
        try:
            with socket.create_connection(("127.0.0.1", 54422), timeout=0.1):
                return
        except OSError:
            checked(process.poll() is None, "relay process")
            time.sleep(0.05)
    raise ValueError("fixture relay did not start")


def candidate_command(runtime):
    # Share only the fixture loopback network. Neither supervisor mount nor its
    # PID namespace is visible to the application.
    return [
        "bwrap", "--unshare-user", "--unshare-pid", "--die-with-parent",
        "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib", "/lib64",
        "--symlink", "usr/bin", "/bin", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
        "--ro-bind", str(runtime), "/app", "--ro-bind", "/tools/node", "/tools/node",
        "--bind", "/fixture-data", "/fixture-data", "--chdir", "/app",
        "--", "/tools/node/bin/node", "/app/build/index.js",
    ]


def serve(env, launch_targets, runtime=Path("/app"), archive=ARCHIVE, control=CONTROL, port=5199,
          hub_socket=None):
    hub_socket = hub_socket or control / "hub.sock"
    release = json.loads((runtime / "release.json").read_text())
    revision = release["revision"]
    checked(len(revision) == 40 and all(char in "0123456789abcdef" for char in revision), "Hub revision")
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    tree = fingerprint(runtime)
    env.update(HOST="127.0.0.1", PORT=str(port), ORIGIN=f"http://127.0.0.1:{port}")
    launch_id = secrets.token_hex(32)
    with managed(candidate_command(runtime), env) as hub:
        class Readback(socketserver.StreamRequestHandler):
            def handle(self):
                self.connection.settimeout(5)
                operation = self.rfile.readline(128).strip().decode()
                if not operation:
                    return
                checked(len(operation) == 64 and all(c in "0123456789abcdef" for c in operation),
                        "readback operation")
                checked(hub.poll() is None, "running Hub child process")
                # Check the server responds in the same namespace before sampling its data.
                with socket.create_connection(("127.0.0.1", port), timeout=2):
                    _, targets = verify(include_schema=True)
                checked(hub.poll() is None and targets == launch_targets, "running Hub and launch data")
                receipt = {
                    "operation": operation, "observed_at_ns": time.time_ns(),
                    "hub": {"archive_sha256": digest, "tree_sha256": tree,
                            "revision": revision, "pid": hub.pid, "launch_id": launch_id},
                    "launch_targets": launch_targets, **targets,
                }
                self.wfile.write(json.dumps(receipt).encode() + b"\n")

        class HubRoute(socketserver.BaseRequestHandler):
            def handle(self):
                with socket.create_connection(("127.0.0.1", port), timeout=5) as upstream:
                    upstream.settimeout(15)
                    self.request.settimeout(15)
                    peers = {self.request: upstream, upstream: self.request}
                    pending = set(peers)
                    while pending:
                        ready, _, _ = select.select(pending, [], [], 45)
                        if not ready:
                            return
                        for source in ready:
                            chunk = source.recv(65536)
                            if chunk:
                                peers[source].sendall(chunk)
                            else:
                                pending.remove(source)
                                peers[source].shutdown(socket.SHUT_WR)

        path = control / "hub-identity.sock"
        old_umask = os.umask(0o077)
        try:
            with socketserver.UnixStreamServer(str(path), Readback) as server, \
                    socketserver.ThreadingUnixStreamServer(str(hub_socket), HubRoute) as route:
                server.timeout = 0.5
                route.daemon_threads = True
                worker = threading.Thread(target=route.serve_forever, daemon=True)
                worker.start()
                try:
                    while hub.poll() is None:
                        server.handle_request()
                finally:
                    route.shutdown()
        finally:
            os.umask(old_umask)
            path.unlink(missing_ok=True)
            hub_socket.unlink(missing_ok=True)
        return hub.returncode


def inside(mode):
    endpoints = ["tcp:54421", "unix:/bridge/api.sock", "tcp:54422", "unix:/bridge/sql.sock",
                 "tcp:18891", "unix:/bridge/gateway-a.sock", "tcp:18892", "unix:/bridge/gateway-b.sock"]
    with managed(["node", "/tools/relay.mjs", *endpoints]) as transport:
        try:
            wait_relays(transport)
            synthetic, targets = verify(include_schema=mode in ("probe", "serve-built"))
            env = {"HOME": "/tmp", "PATH": os.environ["PATH"], **synthetic}
            if mode == "serve-built":
                return serve(env, targets, hub_socket=LIVE / "hub.sock")
            if mode == "probe":
                print(json.dumps(targets))
                return 0
            if mode in ("bootstrap", "migrate"):
                checked(env["SUPABASE_DB_URL"] == STOCK_SQL, "pinned bootstrap stock SQL connection")
            commands = {
                "bootstrap": (["scripts/qa/db-bootstrap.ts"], ["src/server/run-migrations.ts"],
                              ["scripts/qa/seed/index.ts"]),
                "migrate": (["scripts/qa/db-bootstrap.ts"], ["src/server/run-migrations.ts"]),
                "seed-pair": (["/tools/seed-pair.mjs"],),
                "build": (["run", "build"],),
            }
            if mode == "build":
                env["DESKTOP"] = "1"
            for command in commands[mode]:
                subprocess.run(["bun", "--no-env-file", *command], env=env, check=True)
            return 0
        finally:
            if mode == "serve-built":
                (LIVE / "hub.sock").unlink(missing_ok=True)


def verify_tunnel(bridge):
    tunnel = json.loads(private_file(bridge / "tunnel.json").read_text())
    pid = tunnel["pid"]
    checked(type(pid) is int and pid > 1, "tunnel PID")
    proc = Path(f"/proc/{pid}")
    current_start = (proc / "stat").read_text().rsplit(")", 1)[1].split()[19]
    checked(current_start == tunnel["start_ticks"], "tunnel start")
    args = (proc / "cmdline").read_bytes().rstrip(b"\x00").decode().split("\x00")
    bindings = {f"{bridge}/api.sock:127.0.0.1:55421", f"{bridge}/sql.sock:127.0.0.1:55422"}
    used = {value for option, value in zip(args, args[1:]) if option == "-L"}
    checked(Path(args[0]).name == "ssh" and "nikolas@protopi" in args and bindings <= used,
            "tunnel target peers")
    host = subprocess.check_output(
        ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "nikolas@protopi",
         "~/.local/state/minion-item136-s1/gateway-fixture.sh", "target-peers"],
        text=True, timeout=15,
    )
    checked(host.strip() == "minion-hub-item136-s1", "host project and ports")


def outer(mode, source, bridge, node):
    from fixture_routes import backend, command

    checked(mode in MODES, "launcher mode")
    source, bridge, node = [Path(value).resolve(strict=True) for value in (source, bridge, node)]
    for directory in (bridge, bridge / "legacy", bridge / "live", bridge / "control"):
        info = directory.lstat()
        checked(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077,
                "private bridge directory")
    for peer in ("api.sock", "sql.sock"):
        info = (bridge / peer).lstat()
        checked(stat.S_ISSOCK(info.st_mode) and info.st_uid == os.getuid(), "bridge peer endpoint")
    checked(not source.is_relative_to(bridge) and not bridge.is_relative_to(source), "separate source and bridge")
    if mode != "serve-built":
        autoload = (".env", ".env.s1", ".env.local", ".env.development", ".env.development.local",
                    ".env.production", ".env.production.local", ".env.test", ".env.test.local")
        checked(not (source / ".git").exists() and not any((source / item).exists() or
                (source / item).is_symlink() for item in autoload), "disposable source archive")
    if backend(bridge) == "protopi":
        verify_tunnel(bridge)
    else:
        observed = subprocess.check_output(command(bridge, "control", "target-peers"), text=True, timeout=15)
        checked(observed.strip() == "minion-hub-item136-s1", "local project and ports")
    checked(hasattr(tarfile, "data_filter"), "Python tar extraction support")
    bun = Path(shutil.which("bun")).resolve(strict=True)
    with tempfile.TemporaryDirectory(dir=bridge, prefix="hub-runtime-") as temporary:
        runtime = Path(temporary) / "tree"
        if mode == "serve-built":
            runtime.mkdir()
            stable_archive = Path(temporary) / "hub.tar"
            shutil.copyfile(source, stable_archive)
            stable_archive.chmod(0o400)
            snapshot(stable_archive, runtime)
        args = [
            "bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
            "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib", "/lib64",
            "--symlink", "usr/bin", "/bin", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
            "--ro-bind", str(node), "/tools/node", "--ro-bind", str(bun), "/tools/bun",
            "--ro-bind", str(bridge), "/bridge", "--bind", str(bridge / "live"), "/live",
            "--bind", str(bridge / "legacy"), "/fixture-data",
        ]
        for trusted in ("hub_fixture.py", "fixture_guard.py", "relay.mjs", "seed-pair.mjs"):
            args += ["--ro-bind", str(HERE / trusted), f"/tools/{trusted}"]
        if mode == "serve-built":
            args += ["--ro-bind", str(runtime), "/app", "--ro-bind", str(stable_archive), str(ARCHIVE),
                     "--bind", str(bridge / "control"), str(CONTROL)]
        else:
            args += ["--bind", str(source), "/app"]
        args += ["--chdir", "/app", "--setenv", "HOME", "/tmp",
                 "--setenv", "PATH", "/tools/node/bin:/tools:/usr/bin",
                 "--", "/usr/bin/python3", "-B", "/tools/hub_fixture.py", "--inside", mode]
        with managed(args) as sandbox:
            return sandbox.wait()


if __name__ == "__main__":
    def shutdown(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, shutdown)
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--inside":
            sys.exit(inside(sys.argv[2]))
        if len(sys.argv) != 5:
            sys.exit("usage: hub-fixture.sh MODE HUB_TREE_OR_ARCHIVE BRIDGE_DIR NODE_ROOT")
        sys.exit(outer(*sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(130)
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as failure:
        # Do not include child environments or database connection strings.
        sys.exit(f"DEV Hub fixture refused: {failure}")
