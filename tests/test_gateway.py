import errno
from pathlib import Path
import runpy
import socket
import threading
import unittest
from unittest.mock import Mock, patch

import serial
from serial.tools import list_ports
from serial.tools.list_ports_common import ListPortInfo
from esp_rfc2217_server.redirector import Redirector


gateway = runpy.run_path(str(Path(__file__).resolve().parents[1] / "serial-gateway" / "rfc2217.py"))


class GatewayTest(unittest.TestCase):
    def test_disconnect_after_client_close(self):
        client = Mock()
        client.shutdown.side_effect = OSError(errno.ENOTCONN, "Socket is not connected")
        with patch.object(Redirector, "reader"):
            gateway["USBRedirector"](Mock(), client).reader()
        client.shutdown.assert_called_once_with(socket.SHUT_RD)

    def test_select_by_usb_identity(self):
        uart = ListPortInfo("/dev/cu.usbmodem1234")
        uart.vid, uart.pid = 0x1A86, 0x55D3
        native = ListPortInfo("/dev/cu.usbmodem2101")
        native.vid, native.pid = 0x303A, 0x1001
        with patch.object(list_ports, "comports", return_value=[uart, native]):
            self.assertTrue(gateway["native_usb"](native.device))
            self.assertFalse(gateway["native_usb"](uart.device))
            self.assertFalse(gateway["native_usb"]("/dev/unknown"))

    def test_native_control_and_binary_data(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            listener.settimeout(3)
            url = f"rfc2217://127.0.0.1:{listener.getsockname()[1]}"
            device, wire = socket.socketpair()
            self.addCleanup(device.close)
            self.addCleanup(wire.close)
            wire.settimeout(3)
            port = serial.serial_for_url("loop://", timeout=1)
            self.addCleanup(port.close)
            port.fileno = device.fileno
            port.read = device.recv
            port.write = device.sendall

            def accept():
                client, _ = listener.accept()
                with client:
                    gateway["forward_native"](port, client)

            worker = threading.Thread(target=accept, daemon=True)
            worker.start()
            with serial.serial_for_url(url, 115200, timeout=2) as remote:
                for dtr, rts in [(False, False), (True, False), (True, True),
                                 (False, True), (False, False)]:
                    remote.dtr, remote.rts = dtr, rts
                    self.assertEqual((port.dtr, port.rts), (dtr, rts))
                remote.write(b"a\xffb")
                self.assertEqual(wire.recv(3, socket.MSG_WAITALL), b"a\xffb")
                wire.sendall(b"c\xffd")
                self.assertEqual(remote.read(3), b"c\xffd")
            worker.join(3)
            self.assertFalse(worker.is_alive())
