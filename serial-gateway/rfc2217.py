"""Forward one Mac serial device over RFC 2217."""

import errno
import os
import select
import socket
import sys
from types import SimpleNamespace

import serial
from serial import rfc2217
from serial.tools import list_ports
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


def native_usb(device):
    return any(
        port.device == device and (port.vid, port.pid) == (0x303A, 0x1001)
        for port in list_ports.comports()
    )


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


def serve(device, ready_file):
    parent = os.getppid()
    native = native_usb(device)
    forward = forward_native if native else forward_uart
    # Keep startup validation, then acquire a fresh device handle for each client.
    with serial_port(device):
        pass
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(1)
        # Publish only once the serial port and listening socket are ready.
        with open(ready_file + ".tmp", "w") as ready:
            print(listener.getsockname()[1], "native" if native else "uart", file=ready)
        os.replace(ready_file + ".tmp", ready_file)
        while os.getppid() == parent:
            try:
                client, _ = listener.accept()
            except TimeoutError:
                continue
            with client:
                client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                try:
                    with serial_port(device) as port:
                        try:
                            forward(port, client)
                        finally:
                            port.dtr = port.rts = False
                except OSError as error:
                    print(f"runisle serial connection: {error}", file=sys.stderr)


if __name__ == "__main__":
    try:
        serve(*sys.argv[1:])
    except (OSError, serial.SerialException) as error:
        sys.exit(f"runisle serial gateway: {error}")
