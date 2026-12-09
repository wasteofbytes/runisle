"""Expose one USB-to-UART adapter using Espressif's RFC 2217 redirector."""

import os
import socket
import sys

import serial
from esp_rfc2217_server.redirector import Redirector


class USBRedirector(Redirector):
    def reader(self):
        try:
            super().reader()
        finally:
            # Release the writer blocked in recv() when the adapter disappears.
            self.socket.shutdown(socket.SHUT_RD)


def serial_port(device):
    port = serial.Serial(baudrate=115200, timeout=1, exclusive=True)
    port.dtr = port.rts = False
    port.port = device
    return port


def serve(device, ready_file):
    parent = os.getppid()
    # Keep startup validation, then acquire a fresh device handle for each client.
    with serial_port(device):
        pass
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(1)
        # Publish only once the serial port and listening socket are ready.
        with open(ready_file + ".tmp", "w") as ready:
            print(listener.getsockname()[1], file=ready)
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
                        redirector = USBRedirector(port, client, False, False)
                        try:
                            redirector.shortcircuit()
                        finally:
                            redirector.stop()
                            port.dtr = port.rts = False
                except OSError as error:
                    print(f"runisle serial connection: {error}", file=sys.stderr)


if __name__ == "__main__":
    try:
        serve(*sys.argv[1:])
    except (OSError, serial.SerialException) as error:
        sys.exit(f"runisle serial gateway: {error}")
