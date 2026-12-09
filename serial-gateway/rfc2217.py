"""Expose one USB-to-UART adapter using Espressif's RFC 2217 redirector."""

import os
import socket
import sys

import serial
from esp_rfc2217_server.redirector import Redirector


def serve(device, ready_file):
    parent = os.getppid()
    with serial.Serial(
        device, baudrate=115200, timeout=1, exclusive=True
    ) as port, socket.socket() as listener:
        port.dtr = False
        port.rts = False
        settings = port.get_settings()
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
                redirector = Redirector(port, client, False, False)
                try:
                    redirector.shortcircuit()
                except OSError:
                    pass
                finally:
                    redirector.stop()
                    port.dtr = False
                    port.rts = False
                    port.apply_settings(settings)


if __name__ == "__main__":
    try:
        serve(*sys.argv[1:])
    except (OSError, serial.SerialException) as error:
        sys.exit(f"runisle serial gateway: {error}")
