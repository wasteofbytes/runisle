import os
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import Mock, patch

helper = runpy.run_path(str(Path(__file__).resolve().parents[1] / "serial-gateway/runisle-serial"))
native = dict(url="rfc2217://host.docker.internal:1234", mode="native", token="first", connected=True, unique=True)
uart = dict(native, url=native["url"] + "?ign_set_control", mode="uart", token="second")


class SerialHelperTest(unittest.TestCase):
    def invoke(self, state, *args):
        with patch.object(sys, "argv", ["runisle-serial", *args]), patch.dict(
                helper["main"].__globals__, connection=lambda: state):
            return helper["main"]()

    @patch("socket.socket", side_effect=AssertionError("status opened a socket"))
    @patch("builtins.print")
    def test_status(self, output, _socket):
        self.assertEqual(self.invoke(native, "status"), 0)
        self.assertIn(native["url"], output.call_args.args[0])
        self.assertEqual(self.invoke({"name": "bench"}, "status"), 0)
        self.assertIn("runisle serial attach bench", output.call_args.args[0])

    @patch.dict(os.environ, {"RUNISLE_SERIAL_URL": "stale"})
    def test_detach_ignores_environment(self):
        with patch.object(Path, "read_text", return_value='{"name":"bench"}'):
            self.assertEqual(helper["connection"](), {"name": "bench"})

    @patch("os.execvpe")
    def test_exec(self, execute):
        for state in (native, uart):
            self.invoke(state, "exec", "pio", "run", "-t", "upload")
            _, command, env = execute.call_args.args
            self.assertEqual(command, ["pio", "run", "-t", "upload"])
            self.assertEqual(env["PLATFORMIO_UPLOAD_PORT"], state["url"])
            self.assertEqual(env["ESPTOOL_PORT"], state["url"])
        self.invoke({}, "exec", "esptool", "write-flash")
        self.assertEqual(execute.call_count, 2)

    @patch("subprocess.run")
    def test_check(self, run):
        run.return_value.returncode = 0
        self.assertEqual(self.invoke(native, "check"), 0)
        self.assertEqual(run.call_args.args[0], ["esptool", "--before", "usb-reset", "flash-id"])
        self.assertEqual(self.invoke(uart, "check"), 0)
        self.assertEqual(run.call_args.args[0], ["esptool", "flash-id"])
        for flag in ("--before=no-reset", "--port=/dev/tty0"):
            argv = ["esptool", flag, "flash-id"]
            self.assertEqual(helper["command"](native, argv)[0], argv)

    @patch("time.sleep")
    @patch("serial.serial_for_url", side_effect=OSError("unplugged"))
    def test_monitor_follows_same_attachment_only(self, connect, _sleep):
        states = Mock(side_effect=[dict(native, connected=False), native, uart])
        with patch.dict(helper["monitor"].__globals__, connection=states), patch("sys.stdin.isatty", return_value=False):
            self.assertEqual(helper["monitor"](native, 9600), 1)
        self.assertEqual(connect.call_count, 2)
        connect.assert_called_with(native["url"], 9600, timeout=0.1)
