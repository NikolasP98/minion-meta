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
from unittest.mock import patch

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
                if "--on-active=120m" not in args:
                    listener.bind(str(self.socket))

            with patch.object(engine, "idle_unit", return_value=True), \
                    patch.object(engine, "manager_group", return_value=self.work), \
                    patch.object(engine, "slice_group", side_effect=lambda: operations.append(("checked-slice",))), \
                    patch.object(engine.shutil, "which", side_effect=lambda name: f"/usr/bin/{name}"), \
                    patch.object(engine, "user", side_effect=user), patch.object(engine, "run", side_effect=make_unit), \
                    patch.object(engine, "verify", return_value="/fixture"):
                engine.start_locked()
        self.assertEqual(operations[0][:3], ("set-property", "--runtime", engine.SLICE))
        self.assertIn("MemorySwapMax=0", operations[0])
        self.assertEqual(operations[2], ("checked-slice",))
        self.assertIn("--on-active=120m", operations[3])
        self.assertIn(f"unix://{self.socket}", operations[4])
        self.assertIn(str(self.data), operations[4])
        self.assertIn(engine.SLICE, operations[4])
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
        self.data.mkdir()
        with patch.object(engine, "manager_group", return_value=self.work), \
                patch.object(engine, "unit_remaining", return_value=False), \
                patch.object(engine, "unit_processes", return_value=[]):
            with self.assertRaises(FileNotFoundError):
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
        with socket.socket(socket.AF_UNIX) as listener, \
                patch.object(engine, "manager_group", return_value=self.work), \
                patch.object(engine, "unit_remaining", return_value=False), \
                patch.object(engine, "unit_processes", return_value=[]):
            listener.bind(str(rootless / "api.sock"))
            self.assertIn("rootlesskit/api.sock", engine.host_inventory()["sockets"])
            with self.assertRaisesRegex(ValueError, "owns a socket"):
                engine.require_stopped_engine()


if __name__ == "__main__":
    unittest.main()
