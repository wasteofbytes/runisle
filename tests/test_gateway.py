import errno
from pathlib import Path
import sys
import socket
import threading
import unittest
from unittest.mock import Mock, patch

import serial
from serial.tools import list_ports
from serial.tools.list_ports_common import ListPortInfo
from esp_rfc2217_server.redirector import Redirector


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "serial-gateway"))
import devices
import rfc2217 as gateway


class GatewayTest(unittest.TestCase):
    def test_disconnect_after_client_close(self):
        client = Mock()
        client.shutdown.side_effect = OSError(errno.ENOTCONN, "Socket is not connected")
        with patch.object(Redirector, "reader"):
            gateway.USBRedirector(Mock(), client).reader()
        client.shutdown.assert_called_once_with(socket.SHUT_RD)

    def test_select_by_usb_identity(self):
        uart = ListPortInfo("/dev/cu.usbmodem1234")
        uart.vid, uart.pid = 0x1A86, 0x55D3
        native = ListPortInfo("/dev/cu.usbmodem2101")
        native.vid, native.pid = 0x303A, 0x1001
        with patch.object(list_ports, "comports", return_value=[uart, native]):
            self.assertEqual(devices.choose(native.device, "bench")["mode"], "native")
            self.assertEqual(devices.choose(uart.device, "bench")["mode"], "uart")

    def test_replug(self):
        port = ListPortInfo("/dev/cu.usbmodem1")
        port.vid, port.pid, port.serial_number = 0x303A, 0x1001, "original"
        with patch.object(list_ports, "comports", return_value=[port]):
            device = devices.choose("", "bench")
            port.device = "/dev/cu.usbmodem2"
            self.assertEqual(devices.resolve(device), port.device)
            port.serial_number = "replacement"
            self.assertIsNone(devices.resolve(device))
            port.device = device["path"]
            self.assertIsNone(devices.resolve(device))

    def test_picker(self):
        from io import StringIO
        ports = [ListPortInfo("/dev/" + path) for path in
                 ("tty.board", "cu.board", "cu.debug-console", "cu.other", "cu.Bluetooth")]
        for port in ports:
            port.vid, port.pid = 1, 2
        with patch.object(list_ports, "comports", return_value=ports):
            self.assertEqual([p["path"] for p in devices.devices()], ["/dev/cu.board", "/dev/cu.other"])
            with patch("sys.stdin", StringIO("2\n")) as terminal:
                terminal.isatty = lambda: True
                self.assertEqual(devices.choose("", "bench")["path"], "/dev/cu.other")
            with self.assertRaises(ValueError):
                devices.choose("", "bench")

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
                    gateway.forward_native(port, client)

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

    def test_ambiguous_identity(self):
        first, second = ListPortInfo("/dev/cu.one"), ListPortInfo("/dev/cu.two")
        for port in (first, second):
            port.vid, port.pid, port.serial_number = 1, 2, "duplicate"
        with patch.object(list_ports, "comports", return_value=[first]):
            device = devices.choose("", "bench")
        with patch.object(list_ports, "comports", return_value=[first, second]):
            self.assertIsNone(devices.resolve(device))
            explicit = devices.choose(first.device, "bench")
            self.assertFalse(explicit["unique"])
            self.assertEqual(devices.resolve(explicit), first.device)
        with patch.object(list_ports, "comports", return_value=[second]):
            self.assertIsNone(devices.resolve(explicit))

    def test_uart_binary_data_and_reset(self):
        with socket.socket() as listener, serial.serial_for_url("loop://", timeout=0.1) as port:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            listener.settimeout(4)
            url = f"rfc2217://127.0.0.1:{listener.getsockname()[1]}?ign_set_control"

            def accept():
                client, _ = listener.accept()
                with client:
                    gateway.forward_uart(port, client)

            from esp_rfc2217_server.redirector import EspPortManager
            with patch.object(EspPortManager, "_reset_thread") as reset, \
                    patch.object(EspPortManager, "_hard_reset_thread"):
                worker = threading.Thread(target=accept, daemon=True)
                worker.start()
                with serial.serial_for_url(url, 115200, timeout=2) as remote:
                    remote.dtr = False
                    remote.dtr = True
                    remote.write(b"a\xffb")
                    self.assertEqual(remote.read(3), b"a\xffb")
                    self.assertTrue(reset.called)
                worker.join(3)
                self.assertFalse(worker.is_alive())

    def test_passive_probe_and_busy_port(self):
        stop = threading.Event()
        busy = threading.Event()
        updates = []

        def update(**state):
            updates.append(state)
            busy.set()

        with socket.socket() as listener, patch.object(gateway, "resolve", return_value="/dev/example"), \
                patch.object(gateway, "serial_port", side_effect=PermissionError("busy")) as serial_port:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            worker = threading.Thread(target=gateway.serve, daemon=True,
                                      args=(listener, dict(mode="uart", path="/dev/example"),
                                            lambda: not stop.is_set(), update))
            worker.start()
            try:
                with socket.create_connection(listener.getsockname(), timeout=2) as probe:
                    probe.shutdown(socket.SHUT_WR)
                    self.assertEqual(probe.recv(1), b"")
                serial_port.assert_not_called()
                with socket.create_connection(listener.getsockname(), timeout=2) as client:
                    client.sendall(b"\xff")
                    self.assertTrue(busy.wait(2))
                serial_port.assert_called_once_with("/dev/example")
                self.assertIn("permissions", updates[-1]["error"])
            finally:
                stop.set()
                worker.join(2)
