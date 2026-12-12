import base64
from contextlib import contextmanager
import hashlib
import http.server
import io
import json
import multiprocessing
import os
from pathlib import Path
import sqlite3
import signal
import socket
import subprocess
import tarfile
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import uuid

import fixture_guard as guard
import hub_fixture
from fixture_routes import tcp_owner, unix_peer


class TargetBoundaryTest(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.root = Path(private.name)
        self.db = self.root / "legacy.db"
        self.target = self.root / "target.json"
        self.marker = str(uuid.uuid4())
        self.user = str(uuid.uuid4())
        self.issuer = "http://127.0.0.1:55421/auth/v1"
        self.sql = {"system_id": "281293212", "database_oid": "5", "name": "postgres"}
        self.user_data = {"id": self.user, "app_metadata": {
            "item136_project": guard.PROJECT, "item136_marker": self.marker,
        }}
        payload = base64.urlsafe_b64encode(json.dumps({"iss": self.issuer, "sub": self.user}).encode())
        self.config = {
            "project": guard.PROJECT,
            "auth": {"probe_access_token": "header." + payload.decode().rstrip("=") + ".signature",
                     "probe_user": self.user, "issuer": self.issuer, "marker": self.marker,
                     "anon_key": "synthetic", "service_role_key": "synthetic"},
            "sql": {**self.sql, "password": "synthetic"},
            "legacy": {"marker": self.marker}, "encryption_key": "e" * 64,
        }
        self.target.touch(mode=0o600)
        self.target.write_text(json.dumps(self.config))
        self.create_legacy(self.db, self.marker)

    def create_legacy(self, path, marker):
        database = sqlite3.connect(path)
        try:
            database.execute("create table item136_fixture_identity (project text, marker text)")
            database.execute("insert into item136_fixture_identity values (?, ?)", (guard.PROJECT, marker))
            database.commit()
        finally:
            database.close()
        path.chmod(0o600)

    @contextmanager
    def auth_server(self, user):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200 if self.path == "/auth/v1/user" else 404)
                self.end_headers()
                self.wfile.write(json.dumps(user).encode())

            def log_message(self, *_):
                pass

        with http.server.HTTPServer(("127.0.0.1", 0), Handler) as server:
            with patch.object(guard, "AUTH_USER", f"http://127.0.0.1:{server.server_port}/auth/v1/user"):
                thread = threading.Thread(target=server.serve_forever)
                thread.start()
                try:
                    yield
                finally:
                    server.shutdown()
                    thread.join()

    def check_modes(self, error, sql, auth, legacy):
        original = legacy.read_bytes()

        @contextmanager
        def fake_managed(*_):
            yield object()

        verify_real = guard.verify
        with self.auth_server(auth), patch.object(guard, "sql_read", return_value=json.dumps(sql)), \
                patch.object(hub_fixture, "managed", fake_managed), patch.object(hub_fixture, "wait_relays"), \
                patch.object(hub_fixture, "verify", side_effect=lambda **_: verify_real(self.target, legacy=legacy)), \
                patch.object(hub_fixture, "serve") as serve, patch.object(hub_fixture.subprocess, "run") as run:
            for mode in ("bootstrap", "migrate", "seed-pair", "build", "serve-built"):
                with self.subTest(mode=mode):
                    with self.assertRaisesRegex(ValueError, error):
                        hub_fixture.inside(mode)
            run.assert_not_called()
            serve.assert_not_called()
        self.assertEqual(legacy.read_bytes(), original)

    def test_wrong_sql_never_launches_candidate(self):
        self.check_modes("SQL system and database", {**self.sql, "system_id": "0"}, self.user_data, self.db)
        self.check_modes("SQL system and database", {**self.sql, "database_oid": "12"}, self.user_data, self.db)

    def test_wrong_auth_never_launches_candidate(self):
        self.check_modes("GoTrue user", self.sql, {**self.user_data, "app_metadata": {
            "item136_project": guard.PROJECT, "item136_marker": str(uuid.uuid4()),
        }}, self.db)

    def test_wrong_legacy_file_never_launches_candidate(self):
        other = self.root / "other.db"
        self.create_legacy(other, str(uuid.uuid4()))
        self.check_modes("legacy marker", self.sql, self.user_data, other)
        unchanged = other.read_bytes()
        link = self.root / "simulated-swap.db"
        link.symlink_to(other)
        self.check_modes("legacy path", self.sql, self.user_data, link)
        self.assertEqual(unchanged, other.read_bytes())

    def test_verified_target_derives_only_fixed_routes_and_includes_ledger(self):
        ledger = "20261212090000\n20261212120000\n"
        with self.auth_server(self.user_data), patch.object(guard, "sql_read", side_effect=[
            json.dumps(self.sql), ledger,
        ]):
            env, result = guard.verify(self.target, include_schema=True, legacy=self.db)
        self.assertEqual(env["PUBLIC_SUPABASE_URL"], "http://127.0.0.1:54421")
        self.assertEqual(set(result["data"]), {"auth", "legacy", "sql"})
        self.assertEqual(result["schema"], {"version": "20261212120000",
                                           "ledger_sha256": hashlib.sha256(ledger.encode()).hexdigest()})
        self.assertNotIn("OPENAI_API_KEY", env)

    def test_runtime_snapshot_captures_dependencies_and_refuses_escape(self):
        for link in (None, "../../outside"):
            bundle = self.root / f"hub-{bool(link)}.tar"
            output = self.root / f"unpack-{bool(link)}"
            output.mkdir()
            with tarfile.open(bundle, "w") as archive:
                for path, contents in (("build/index.js", b"index"), ("node_modules/module/main.js", b"dep")):
                    entry = tarfile.TarInfo(path)
                    entry.size = len(contents)
                    archive.addfile(entry, io.BytesIO(contents))
                if link:
                    entry = tarfile.TarInfo("node_modules/escape")
                    entry.type = tarfile.SYMTYPE
                    entry.linkname = link
                    archive.addfile(entry)
            if link:
                with self.assertRaises((tarfile.TarError, ValueError)):
                    hub_fixture.snapshot(bundle, output)
            else:
                hub_fixture.snapshot(bundle, output)
                before = hub_fixture.fingerprint(output)
                (output / "node_modules/module/main.js").write_bytes(b"changed")
                self.assertNotEqual(hub_fixture.fingerprint(output), before)

    def test_bootstrap_uses_only_the_guarded_stock_connection(self):
        @contextmanager
        def fake_managed(*_):
            yield object()

        # The pinned Hub bootstrap defaults to this exact disposable URI when no URI argument is supplied.
        with patch.object(hub_fixture, "managed", fake_managed), patch.object(hub_fixture, "wait_relays"), \
                patch.object(hub_fixture, "verify") as verify, patch.object(hub_fixture.subprocess, "run") as run:
            verify.return_value = ({"SUPABASE_DB_URL": "postgresql://postgres:other@127.0.0.1:54422/postgres"}, {})
            for mode in ("bootstrap", "migrate"):
                with self.assertRaisesRegex(ValueError, "bootstrap stock SQL"):
                    hub_fixture.inside(mode)
            run.assert_not_called()
            verify.return_value = ({"SUPABASE_DB_URL": hub_fixture.STOCK_SQL}, {})
            hub_fixture.inside("bootstrap")
            bootstrap = run.call_args_list[0]
            self.assertEqual(bootstrap.args[0], ["bun", "--no-env-file", "scripts/qa/db-bootstrap.ts"])
            self.assertEqual(bootstrap.kwargs["env"]["SUPABASE_DB_URL"], hub_fixture.STOCK_SQL)

    def test_candidate_command_has_no_supervisor_mount_or_parent_process_namespace(self):
        command = hub_fixture.candidate_command(Path("/runtime"))
        self.assertIn("--unshare-pid", command)
        self.assertIn("--unshare-user", command)
        for private in ("/control", "/bridge", "/live", "/fixture-archive"):
            self.assertNotIn(private, command)

    def test_running_hub_proof_measures_its_launched_archive(self):
        runtime = self.root / "runtime"
        runtime.mkdir()
        (runtime / "build").mkdir()
        (runtime / "build/index.js").write_text(
            'require("http").createServer((_req,res)=>res.end("fixture"))'
            '.listen(Number(process.env.PORT), "127.0.0.1");'
        )
        (runtime / "release.json").write_text(json.dumps({"revision": "a" * 40}))
        archive = self.root / "archive"
        archive.write_bytes(b"running artifact")
        live = self.root / "live"
        live.mkdir()
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]

        def child():
            def interrupt(*_):
                raise KeyboardInterrupt
            signal.signal(signal.SIGTERM, interrupt)
            targets = {"data": {}, "schema": {}}
            with patch.object(hub_fixture, "verify", return_value=({}, targets)), patch.object(
                    hub_fixture, "candidate_command", return_value=["node", str(runtime / "build/index.js")]):
                try:
                    hub_fixture.serve(os.environ.copy(), targets, runtime, archive, live, port)
                except KeyboardInterrupt:
                    pass

        process = multiprocessing.get_context("fork").Process(target=child)
        process.start()
        try:
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                        break
                except OSError:
                    time.sleep(0.05)
            supervisor, _ = unix_peer(live / "hub-identity.sock")
            self.assertEqual(supervisor, process.pid)
            self.assertEqual(unix_peer(live / "hub.sock")[0], supervisor)
            with socket.socket(socket.AF_UNIX) as http:
                http.settimeout(5)
                http.connect(str(live / "hub.sock"))
                http.sendall(b"GET / HTTP/1.0\r\n\r\n")
                self.assertTrue(http.makefile("rb").read().endswith(b"fixture"))
            operation = "2" * 64
            with socket.socket(socket.AF_UNIX) as control:
                control.settimeout(5)
                control.connect(str(live / "hub-identity.sock"))
                control.sendall(operation.encode() + b"\n")
                with control.makefile("rb") as stream:
                    evidence = json.loads(stream.readline())
            self.assertEqual(evidence["operation"], operation)
            self.assertRegex(evidence["hub"]["launch_id"], "^[0-9a-f]{64}$")
            self.assertEqual(evidence["launch_targets"], {"data": {}, "schema": {}})
            self.assertEqual(evidence["hub"]["archive_sha256"], hashlib.sha256(b"running artifact").hexdigest())
            self.assertNotEqual(evidence["hub"]["archive_sha256"], hashlib.sha256(b"staged candidate").hexdigest())
            self.assertEqual(evidence["hub"]["tree_sha256"], hub_fixture.fingerprint(runtime))
        finally:
            process.terminate()
            process.join(timeout=8)
            if process.is_alive():
                process.kill()
                process.join()


class HostBudgetTest(unittest.TestCase):
    def test_unrelated_tcp_listener_is_not_the_owned_route(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            port = listener.getsockname()[1]
            self.assertEqual(tcp_owner(port, os.getpid())["pid"], os.getpid())
            with subprocess.Popen(["sleep", "5"]) as registered:
                try:
                    with self.assertRaisesRegex(ValueError, "registered owner"):
                        tcp_owner(port, registered.pid)
                finally:
                    registered.terminate()

    def assert_no_start(self, responses):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            work = home / ".local/state/minion-item136-s1"
            (work / "b").mkdir(parents=True, mode=0o700)
            work.chmod(0o700)
            (work / "b/token").touch(mode=0o600)
            binary = home / "bin"
            binary.mkdir()
            image = "sha256:" + "e" * 64
            revision = "d" * 40
            docker = binary / "docker"
            docker.write_text("#!/bin/sh\n"
                              f"if [ \"$1\" = image ]; then printf '%s\\n' '{image} linux/arm64 {revision}'; exit; fi\n"
                              f"{responses}\n"
                              'printf "%s\\n" "unexpected docker action: $*" >>"$HOME/docker-write"; exit 1\n')
            docker.chmod(0o700)
            result = subprocess.run(["sh", str(hub_fixture.HERE / "gateway-fixture.sh"), "b", image, revision],
                                    env={**os.environ, "HOME": str(home), "PATH": f"{binary}:{os.environ['PATH']}"},
                                    capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((home / "docker-write").exists())

    def test_live_other_slot_refuses_before_resource_creation(self):
        self.assert_no_start('if [ "$1" = ps ]; then printf "%s\\n" item136-s1-gateway-a; exit; fi')

    def test_unbounded_database_refuses_before_resource_creation(self):
        self.assert_no_start('''
case "$1" in
  ps)
    case "$*" in
      *com.supabase.cli.project*) printf '%s\\n' supabase_db supabase_auth supabase_kong supabase_rest ;;
    esac
    exit ;;
  inspect)
    case "$2" in
      -f) case "$3" in *State.Running*) printf '%s\\n' 'minion-hub-item136-s1 true';; *) printf '%s\\n' 0;; esac
          exit ;;
    esac ;;
esac
''')

    def test_interrupted_provision_registers_expiry_and_stops_only_project(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            work = home / ".local/state/minion-item136-s1"
            (work / "supabase").mkdir(parents=True, mode=0o700)
            work.chmod(0o700)
            (work / "supabase/config.toml").write_text('project_id = "minion-hub-item136-s1"\n')
            binary = home / "bin"
            binary.mkdir()
            fixture = hub_fixture.HERE / "gateway-fixture.sh"
            scripts = {
                "awk": 'printf "2300\\n"',
                "cat": '''
case "$1" in
  */memory.max) echo 1677721600 ;;
  */memory.swap.max) echo 0 ;;
  */cpu.max) echo "200000 100000" ;;
  /proc/123/cgroup) echo "0::/item136fixture.slice/docker-sentinel.scope" ;;
  *) /usr/bin/cat "$@" ;;
esac
''',
                "docker": '''
case "$1" in
  ps|volume|run|stop) exit 0 ;;
  inspect)
    case "$3" in *State.Pid*) echo 123 ;; *) echo 136-s1-budget ;; esac ;;
  *) exit 1 ;;
esac
''',
                "systemctl": 'grep -q "^expiry$" "$HOME/events"',
                "systemd-run": f'''
for arg do
  if [ "$arg" = --on-active=90m ]; then printf 'expiry\\n' >>"$HOME/events"; exit 0; fi
done
while [ "$#" -gt 0 ]; do
  if [ "$1" = '{fixture}' ]; then export INVOCATION_ID=fixture-test; exec "$@"; fi
  shift
done
exit 1
''',
                "supabase": '''
case "$1" in
  start) printf 'start\\n' >>"$HOME/events"; kill -TERM "$PPID"; exit 143 ;;
  stop) test "$*" = "stop --workdir $HOME/.local/state/minion-item136-s1 --network-id item136-s1-qa"
        printf 'scoped-stop\\n' >>"$HOME/events" ;;
  *) exit 1 ;;
esac
''',
            }
            for name, body in scripts.items():
                command = binary / name
                command.write_text(f"#!/bin/sh\nset -eu\n{body}\n")
                command.chmod(0o700)
            result = subprocess.run([str(fixture), "provision-supabase", str(binary / "supabase")],
                                    env={**os.environ, "HOME": str(home), "PATH": f"{binary}:{os.environ['PATH']}"},
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, result.stderr)
            self.assertEqual((home / "events").read_text().splitlines(), ["expiry", "start", "scoped-stop"])


if __name__ == "__main__":
    unittest.main()
