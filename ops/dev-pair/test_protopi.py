import getpass
import json
from pathlib import Path
import shlex
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import call, patch

import protopi_engine as engine


@unittest.skipUnless(all(shutil.which(tool) for tool in ("sshd", "ssh", "ssh-keygen")), "OpenSSH tools unavailable")
class CallbackTransportTest(unittest.TestCase):
    def test_reverse_socket_belongs_to_its_own_ssh_transport(self):
        with TemporaryDirectory(prefix="s1-ssh-") as directory, socket.socket() as sink:
            root = Path(directory)
            for key in ("host", "client"):
                subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(root / key)],
                               check=True, timeout=5)
            with socket.socket() as port_socket:
                port_socket.bind(("127.0.0.1", 0))
                port = port_socket.getsockname()[1]
            sink.bind(("127.0.0.1", 0))
            sink.listen()
            sink_port = sink.getsockname()[1]
            (root / "known_hosts").write_text(f"[127.0.0.1]:{port} " + (root / "host.pub").read_text())
            config = root / "sshd_config"
            config.write_text(f"""Port {port}
ListenAddress 127.0.0.1
HostKey {root}/host
PidFile {root}/sshd.pid
AuthorizedKeysFile {root}/client.pub
PubkeyAuthentication yes
UsePAM no
PasswordAuthentication no
StrictModes no
AllowUsers {getpass.getuser()}
""")
            logfile = root / "server.log"
            with logfile.open("w") as log, subprocess.Popen(
                    [shutil.which("sshd"), "-D", "-e", "-f", str(config)], stdout=log, stderr=log) as server:
                try:
                    host = f"{getpass.getuser()}@127.0.0.1"
                    base = ["ssh", "-F", "/dev/null", "-p", str(port), "-o", "BatchMode=yes",
                            "-o", f"UserKnownHostsFile={root}/known_hosts", "-o", "StrictHostKeyChecking=yes",
                            "-i", str(root / "client")]
                    for _ in range(50):
                        if subprocess.run([*base, host, "true"], capture_output=True, timeout=2).returncode == 0:
                            break
                        self.assertIsNone(server.poll(), logfile.read_text())
                        time.sleep(.04)
                    else:
                        self.fail(logfile.read_text())
                    callback = root / "callback.sock"
                    control = root / "ssh.sock"
                    source = ("import json; from pathlib import Path; from fixture_routes import callback_owner; "
                              f"print(json.dumps(callback_owner(Path({str(callback)!r}))))")
                    remote = shlex.join(["env", f"PYTHONPATH={Path(__file__).resolve().parent}",
                                         sys.executable, "-B", "-c", source])
                    with subprocess.Popen([*base, "-M", "-S", str(control), "-NT", "-o", "ExitOnForwardFailure=yes",
                                           "-R", f"{callback}:127.0.0.1:{sink_port}", host],
                                          stderr=log) as master:
                        try:
                            for _ in range(50):
                                if control.is_socket() and callback.is_socket():
                                    break
                                self.assertIsNone(master.poll(), logfile.read_text())
                                time.sleep(.04)
                            result = subprocess.run([*base, "-S", str(control), "-o", "ProxyCommand=/bin/false",
                                                     host, remote], capture_output=True, text=True, timeout=5)
                            self.assertEqual(result.returncode, 0, result.stderr)
                            proof = json.loads(result.stdout)
                            self.assertEqual(proof["inode"], callback.stat().st_ino)
                            self.assertGreater(proof["pid"], 1)
                            other = subprocess.run([*base, host, remote], capture_output=True, text=True, timeout=5)
                            self.assertNotEqual(other.returncode, 0)
                            self.assertIn("different SSH session", other.stderr)
                        finally:
                            master.terminate()
                            master.wait(timeout=5)
                    fallback = subprocess.run([*base, "-S", str(control), "-o", "ProxyCommand=/bin/false",
                                               host, "true"], capture_output=True, timeout=5)
                    self.assertNotEqual(fallback.returncode, 0)
                finally:
                    server.terminate()
                    server.wait(timeout=5)


class EngineBoundaryTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name) / "scoped"
        self.work.mkdir(mode=0o700)
        self.data = self.work / "engine-data"
        self.socket = self.work / "engine.sock"
        values = patch.multiple(engine, WORK=self.work, DATA=self.data, SOCKET=self.socket)
        values.start()
        self.addCleanup(values.stop)

    def test_missing_precondition_refuses_before_any_writes(self):
        with patch.object(engine, "preflight", return_value={"blockers": ["newuidmap missing"]}), \
                patch.object(engine, "run") as run:
            with self.assertRaisesRegex(ValueError, "newuidmap missing"):
                engine.start()
            run.assert_not_called()
        self.assertEqual(list(self.work.iterdir()), [])

    def test_fresh_root_never_reuses_retained_or_linked_data(self):
        self.data.mkdir()
        saved = self.data / "existing-volume"
        saved.write_bytes(b"keep synthetic data")
        with self.assertRaisesRegex(ValueError, "absent engine-data"):
            engine.fresh_data_root()
        self.assertEqual(saved.read_bytes(), b"keep synthetic data")
        (self.work / "engine.sock").symlink_to(self.work / "missing-socket")
        with self.assertRaisesRegex(ValueError, "absent engine.sock"):
            engine.fresh_data_root()

    def test_limits_and_expiry_precede_private_daemon_creation(self):
        operations = []
        with socket.socket(socket.AF_UNIX) as listener:
            def user(*args):
                operations.append(args)

            def make_unit(*args):
                operations.append(args)
                if f"unix://{self.socket}" in args:
                    network_runtime = self.work / "engine-exec/libnetwork"
                    self.assertEqual(network_runtime.stat().st_mode & 0o777, 0o700)
                    listener.bind(str(self.socket))

            with patch.object(engine, "idle_unit", return_value=True), \
                    patch.object(engine, "manager_group", return_value=self.work), \
                    patch.object(engine, "slice_group", side_effect=lambda: operations.append(("checked-slice",))), \
                    patch.object(engine.shutil, "which", side_effect=lambda name: f"/usr/bin/{name}"), \
                    patch.object(engine, "user", side_effect=user), patch.object(engine, "run", side_effect=make_unit), \
                    patch.object(engine, "verify", return_value="/fixture"), \
                    patch.object(engine, "reserved_listeners", return_value=[]):
                engine.start_locked()
        self.assertEqual(operations[0][:3], ("set-property", "--runtime", engine.SLICE))
        self.assertIn("MemorySwapMax=0", operations[0])
        self.assertEqual(operations[2], ("checked-slice",))
        self.assertIn("--on-active=120m", operations[3])
        self.assertIn("--on-active=110m", operations[4])
        self.assertIn(f"--slice={engine.SLICE}", operations[4])
        self.assertIn(f"unix://{self.socket}", operations[5])
        self.assertIn(str(self.data), operations[5])
        self.assertIn(engine.SLICE, operations[5])
        self.assertEqual(self.socket.stat().st_mode & 0o777, 0o600)

    def test_unrelated_engine_cannot_pass_before_docker_request(self):
        with patch.object(engine, "unix_peer", return_value=(200, 12)), \
                patch.object(engine, "slice_group", return_value=Path("/sys/fs/cgroup/private.slice")), \
                patch.object(engine, "cgroup", return_value="/system.slice/docker.service"), \
                patch.object(engine, "run") as run:
            with self.assertRaisesRegex(ValueError, "outside the bounded engine service"):
                engine.verify()
            run.assert_not_called()

    def test_closed_engine_requires_fresh_inventory_for_its_private_volume(self):
        with patch.object(engine, "manager_group", return_value=self.work), \
                patch.object(engine, "unit_remaining", return_value=False), \
                patch.object(engine, "unit_processes", return_value=[]):
            engine.write_private(self.work / "engine-scope.json", {"id": "a" * 32})
            with self.assertRaisesRegex(ValueError, "inventory is unknown"):
                engine.host_inventory()
            self.data.mkdir()
            with self.assertRaisesRegex(ValueError, "inventory is unknown"):
                engine.host_inventory()
            volume = {"name": f"supabase_db_{engine.PROJECT}",
                      "labels": f"com.supabase.cli.project={engine.PROJECT}"}
            engine.write_private(self.work / "engine-closed.json", {
                "data_inode": self.data.stat().st_ino, "containers": [], "networks": [], "retained_volumes": [volume],
            })
            readback = engine.host_inventory()
        self.assertEqual(readback["retained_volumes"], [volume])
        self.assertEqual(readback["processes"], [])
        self.assertTrue(self.data.is_dir())

    def test_engine_runtime_sockets_remain_visible_in_host_inventory(self):
        rootless = self.work / "rootlesskit"
        rootless.mkdir()
        self.data.mkdir()
        engine.write_private(self.work / "engine-scope.json", {"id": "a" * 32})
        engine.write_private(self.work / "engine-closed.json", {
            "data_inode": self.data.stat().st_ino, "containers": [], "networks": [], "retained_volumes": [],
        })
        with socket.socket(socket.AF_UNIX) as listener, \
                patch.object(engine, "manager_group", return_value=self.work), \
                patch.object(engine, "unit_remaining", return_value=False), \
                patch.object(engine, "unit_processes", return_value=[]):
            listener.bind(str(rootless / "api.sock"))
            self.assertIn("rootlesskit/api.sock", engine.host_inventory()["sockets"])
            with self.assertRaisesRegex(ValueError, "owns a socket"):
                engine.require_stopped_engine()

    def test_slot_headroom_charges_remaining_parent_growth(self):
        (self.work / "memory.max").write_text(str(1600 * engine.MIB))
        (self.work / "memory.current").write_text(str(500 * engine.MIB))
        with patch.object(engine, "slice_group", return_value=self.work), \
                patch.object(engine, "available_memory", return_value=1280 * engine.MIB):
            with self.assertRaisesRegex(ValueError, "remaining aggregate parent growth"):
                engine.slot_reserve()
        with patch.object(engine, "slice_group", return_value=self.work), \
                patch.object(engine, "available_memory", return_value=1612 * engine.MIB):
            engine.slot_reserve()

    def test_host_port_scan_refuses_wildcard_and_ipv6_listeners(self):
        for family, host in ((socket.AF_INET, "0.0.0.0"), (socket.AF_INET6, "::")):
            with self.subTest(family=family), socket.socket(family) as listener:
                listener.bind((host, 0))
                listener.listen()
                with patch.object(engine, "PORTS", (listener.getsockname()[1],)):
                    self.assertEqual(len(engine.reserved_listeners()), 1)
                    with self.assertRaisesRegex(ValueError, "reserved host TCP listeners"):
                        engine.require_ports_free()

    def test_dead_engine_recovery_requires_a_verified_drain(self):
        self.data.mkdir()
        with patch.object(engine, "require_stopped_engine"), patch.object(engine, "unit_remaining", return_value=False), \
                patch.object(engine, "require_ports_free"):
            with self.assertRaisesRegex(ValueError, "no verified drain"):
                engine.recover_engine()
            self.assertFalse((self.work / "engine-closed.json").exists())
            engine.write_private(self.work / "engine-drained.json", {
                "data_inode": self.data.stat().st_ino, "containers": [], "networks": [], "retained_volumes": [],
            })
            engine.recover_engine()
        self.assertTrue((self.work / "engine-closed.json").is_file())

    def test_graceful_expiry_matches_immutable_ids_with_reordered_labels(self):
        name = f"supabase_db_{engine.PROJECT}"
        label = f"com.supabase.cli.project={engine.PROJECT}"
        before = {"id": "a" * 64, "name": name, "labels": f"{label},other=1"}
        after = {**before, "labels": f"other=1,{label}"}
        with patch.object(engine, "daemon_inventory", return_value={"containers": [after]}), \
                patch.object(engine, "docker") as docker:
            engine.drain_owned_containers([before])
            self.assertEqual(docker.call_args_list, [
                call("stop", "--timeout", "35", before["id"], timeout=55), call("rm", before["id"]),
            ])
        with patch.object(engine, "daemon_inventory", return_value={"containers": [{**after, "id": "b" * 64}]}), \
                patch.object(engine, "docker") as docker:
            with self.assertRaisesRegex(ValueError, "inventory changed"):
                engine.drain_owned_containers([before])
            docker.assert_called_once_with("stop", "--timeout", "35", before["id"], timeout=55)

    def test_dead_engine_quarantine_preserves_data_and_never_settles(self):
        self.data.mkdir()
        payload = self.data / "retained-db"
        payload.write_text("synthetic data")
        before = set(self.work.parent.iterdir())
        with patch.object(engine, "owned_processes", return_value=[]), \
                patch.object(engine, "unit_remaining", return_value=False), patch.object(engine, "require_ports_free"):
            engine.quarantine_engine()
        archived, = set(self.work.parent.iterdir()) - before
        self.assertFalse(self.work.exists())
        self.assertEqual((archived / "scope/engine-data/retained-db").read_text(), "synthetic data")
        self.assertFalse((archived / "scope/engine-closed.json").exists())
        self.assertFalse(json.loads((archived / "quarantine.json").read_text())["settles_pending"])

    def test_failed_post_stop_readback_keeps_the_hard_fallback(self):
        with patch.object(engine, "require_parent_member"), patch.object(engine, "verify"), \
                patch.object(engine, "daemon_inventory", return_value={"containers": []}), \
                patch.object(engine, "verified_drain", return_value={}), patch.object(engine, "user") as user, \
                patch.object(engine, "stop_active") as cancel, patch.object(engine, "finish_close",
                            side_effect=ValueError("reserved host TCP listeners")):
            with self.assertRaisesRegex(ValueError, "reserved host TCP listeners"):
                engine.close_worker(expire=False)
        user.assert_called_once_with("stop", engine.ENGINE, timeout=55)
        cancel.assert_not_called()


if __name__ == "__main__":
    unittest.main()
