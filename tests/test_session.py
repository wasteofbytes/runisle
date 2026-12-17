"""Run real session processes and TCP listeners with a stand-in Colima CLI."""

import json
import os
from pathlib import Path
import pty
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SESSION = ROOT / "serial-gateway/session.py"
sys.path.insert(0, str(SESSION.parent))
import devices
import session

DOCKER = '''#!/usr/bin/env python3
from pathlib import Path
import os, socket, sys, time
args = sys.argv[3:]
assert sys.argv[1:3] == ["--context", "colima"]
home = Path.home()
if args[0] == "ps":
    assert f"label=io.runisle.owner={os.getuid()}" in args
    assert f"label=io.runisle.workspace=runisle-{os.getuid()}-bench" in args
    print("a" * 64)
elif args[0] == "run":
    (home / "run").write_text(" ".join(args))
    print("a" * 64)
elif args[0] == "wait":
    while not (home / "exit").exists():
        time.sleep(0.05)
elif args[0] == "exec":
    if args[2] == "node":
        socket.create_connection(("127.0.0.1", int(args[-1]))).close()
    elif args[2] == "test":
        assert args[-1].endswith("/runisle-serial")
    else:
        assert args[3] == "-c"
        os.execl(sys.executable, sys.executable, "-c",
                 args[4].replace("/tmp/", str(home)+"/").replace("'/tmp'", repr(str(home))), args[5])
else:
    raise AssertionError(args)
'''


class SessionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        docker = self.home / "docker"
        docker.write_text(DOCKER)
        docker.chmod(0o755)
        self.env = dict(os.environ, HOME=temp.name, PATH=temp.name + ":" + os.environ["PATH"])
        self.addCleanup(self.finish)
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        self.device = os.ttyname(slave)
        self.file = self.home / "runisle-serial.json"

    def finish(self):
        (self.home / "exit").touch()
        marker = self.home / ".local/share/runisle/serial" / ("a" * 64)
        for _ in range(60):
            if not marker.exists():
                return
            time.sleep(0.05)
        self.fail("Background gateway survived workspace exit")

    def invoke(self, *args):
        return subprocess.check_output([sys.executable, SESSION, *args], env=self.env, text=True, timeout=8)

    def verify_closed(self, url):
        for _ in range(60):
            with socket.socket() as sock:
                sock.settimeout(0.2)
                if sock.connect_ex(("127.0.0.1", urlparse(url).port)):
                    return
            time.sleep(0.05)
        self.fail("Old listener still open")

    def test_native_launch_defaults(self):
        device = dict(mode="native", path="/dev/cu.usbmodem1")
        with patch.object(session, "choose", return_value=device), patch.object(session, "manage") as manage, \
                patch.dict(os.environ, self.env):
            session.main("launch", "bench", "", "--rm", "image")
            listener, url = manage.call_args.args[-2:]
            listener.close()
        self.assertNotIn("ign_set_control", url)
        for key in ("RUNISLE_SERIAL_URL", "ESPTOOL_PORT", "PLATFORMIO_UPLOAD_PORT"):
            self.assertIn(f"{key}={url}", (self.home / "run").read_text())

    def test_no_device_opens_detached(self):
        with patch.object(devices, "devices", return_value=[]), patch.dict(os.environ, self.env):
            session.main("launch", "bench", "", "--rm", "image")
        self.assertIn("RUNISLE_WORKSPACE=bench", (self.home / "run").read_text())
        self.assertNotIn("ESPTOOL_PORT", (self.home / "run").read_text())
        self.assertFalse(self.file.exists())
        self.invoke("attach", "bench", self.device)
        self.assertTrue(json.loads(self.file.read_text())["connected"])

    def test_launch_switch_detach_and_exit(self):
        self.invoke("launch", "bench", self.device, "--rm", "image")
        first = json.loads(self.file.read_text())
        self.assertTrue(first["url"].endswith("?ign_set_control"))
        self.assertIn("ESPTOOL_PORT=" + first["url"], (self.home / "run").read_text())
        self.invoke("attach", "bench", self.device)
        second = json.loads(self.file.read_text())
        self.assertNotEqual(first["token"], second["token"])
        self.verify_closed(first["url"])
        self.invoke("detach", "bench")
        self.assertEqual(json.loads(self.file.read_text()), {"name": "bench"})
        self.verify_closed(second["url"])
        self.invoke("attach", "bench", self.device)
        last = json.loads(self.file.read_text())
        self.finish()
        self.verify_closed(last["url"])
