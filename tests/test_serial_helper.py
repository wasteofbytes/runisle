import os
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch


helper = runpy.run_path(str(Path(__file__).resolve().parents[1] / "serial-gateway" / "runisle-serial"))
endpoint = "rfc2217://host.docker.internal:1234?ign_set_control"


class SerialHelperTest(unittest.TestCase):
    def invoke(self, *args):
        with patch.object(sys, "argv", ["runisle-serial", *args]):
            return helper["main"]()

    @patch.dict(os.environ, {"RUNISLE_SERIAL_URL": endpoint})
    @patch("socket.socket", side_effect=AssertionError("status opened a socket"))
    @patch("builtins.print")
    def test_status(self, output, _socket):
        self.assertEqual(self.invoke("status"), 0)
        self.assertIn(endpoint, output.call_args.args[0])
        self.assertIn("runisle-serial monitor", output.call_args.args[0])

    @patch.dict(os.environ, {}, clear=True)
    @patch("builtins.print")
    def test_missing_gateway(self, output):
        for command in ("status", "monitor"):
            self.assertEqual(self.invoke(command), 1)
            self.assertIn("--serial DEVICE", output.call_args.args[0])

    @patch.dict(os.environ, {"RUNISLE_SERIAL_URL": endpoint})
    @patch("os.execl")
    def test_monitor(self, execute):
        for args, baud in [((), "115200"), (("--baud", "9600"), "9600")]:
            self.invoke("monitor", *args)
            execute.assert_called_with(sys.executable, sys.executable, "-m", "serial.tools.miniterm", endpoint, baud)


if __name__ == "__main__":
    unittest.main()
