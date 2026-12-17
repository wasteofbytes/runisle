"""Forward one Mac serial device over RFC 2217."""

import errno
import select
import socket
import threading
import time
from types import SimpleNamespace

import serial
from serial import rfc2217
from devices import resolve
from esp_rfc2217_server.redirector import Redirector


class USBRedirector(Redirector):
    def reader(self):
        try:
            super().reader()
        finally:
            # Release the writer blocked in recv() when the adapter disappears.
            try:
                self.socket.shutdown(socket.SHUT_RD)
            except OSError as error:
                if error.errno != errno.ENOTCONN:
                    raise


def forward_native(port, client):
    # Espressif's UART redirector replaces DTR/RTS changes with local reset
    # sequences. USB Serial/JTAG needs the exact transitions from esptool.
    manager = rfc2217.PortManager(port, SimpleNamespace(write=client.sendall))
    while True:
        ready, _, _ = select.select([client, port], [], [], 1)
        if client in ready:
            data = client.recv(4096)
            if not data:
                return
            payload = b"".join(manager.filter(data))
            if payload:
                port.write(payload)
        if port in ready:
            data = port.read(port.in_waiting or 1)
            if not data:
                return
            client.sendall(b"".join(manager.escape(data)))
        if not ready:
            manager.check_modem_lines()


def forward_uart(port, client):
    redirector = USBRedirector(port, client)
    try:
        redirector.shortcircuit()
    finally:
        redirector.stop()


def serial_port(device):
    port = serial.Serial(baudrate=115200, timeout=1, exclusive=True)
    port.dtr = port.rts = False
    port.port = device
    return port


def serve(listener, device, active, update):
    forward = forward_native if device["mode"] == "native" else forward_uart
    listener.settimeout(0.25)
    client_thread = None
    last_path = device["path"]
    disconnected = False

    def connect(client):
        with client:
            try:
                # A reachability probe closes without sending Telnet negotiation.
                client.settimeout(3)
                if not client.recv(1, socket.MSG_PEEK):
                    return
                client.settimeout(None)
                client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                path = resolve(device)
                if disconnected or not path or not active():
                    return
                with serial_port(path) as port:
                    update(error="")
                    try:
                        forward(port, client)
                    finally:
                        port.dtr = port.rts = False
            except (ConnectionError, TimeoutError):
                return
            except OSError as error:
                if resolve(device):
                    update(error=f"{error}. Check permissions and close other serial clients.")

    next_scan = 0
    while active():
        if time.monotonic() >= next_scan:
            path = None if disconnected else resolve(device)
            if not path and not device.get("unique"):
                # Without a unique identity, a replacement can reuse the same path.
                disconnected = True
            if path != last_path:
                update(connected=bool(path), path=path or last_path, error="")
                last_path = path
            next_scan = time.monotonic() + 1
        try:
            client, _ = listener.accept()
        except TimeoutError:
            continue
        if client_thread and client_thread.is_alive():
            client.close()
            update(error="Serial port busy. Close the other monitor or wait for the command to finish.")
            continue
        client_thread = threading.Thread(target=connect, args=(client,), daemon=True)
        client_thread.start()
