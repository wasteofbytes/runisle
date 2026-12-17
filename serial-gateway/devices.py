"""Discover Mac serial interfaces without opening them."""

import os
import sys
from pathlib import Path

from serial.tools import list_ports


def devices():
    ports = {}
    for port in list_ports.comports():
        path = port.device
        if port.vid is None or port.pid is None or path.startswith(("/dev/cu.Bluetooth", "/dev/cu.debug-console")):
            continue
        key = os.path.realpath(path).replace("/dev/tty.", "/dev/cu.")
        if key not in ports or path == key:
            ports[key] = port
    return [describe(ports[key]) for key in sorted(ports)]


def describe(port):
    usb = f"{port.vid:04X}:{port.pid:04X}"
    label = {"303A:1001": "Espressif USB Serial/JTAG", "1A86:55D3": "WCH UART"}.get(
        usb, port.product or port.description or "USB serial")
    return dict(path=port.device, usb=usb, serial=port.serial_number or "", label=label,
                mode="native" if usb == "303A:1001" else "uart")


def display(device):
    return f"{device['path']}  {device['label']}  {device['usb']} {device['serial']}".rstrip()


def choose(path, name):
    ports = devices()
    for port in ports:
        # Some adapters ship with the same serial number on every unit.
        port["unique"] = bool(port["serial"]) and sum(
            (p["usb"], p["serial"]) == (port["usb"], port["serial"]) for p in ports) == 1
    if path:
        for device in ports:
            if device["path"] == path or device["path"] == path.replace("/dev/tty.", "/dev/cu."):
                return dict(device, path=path)
        if not Path(path).is_char_device():
            raise ValueError(f"{path} is not a serial device. Try runisle serial list.")
        return dict(path=path, usb="", serial="", label="Serial port", mode="uart")
    if not ports:
        print(f"No USB serial device. On the Mac, run: runisle serial attach {name}", file=sys.stderr)
        return None
    if len(ports) == 1:
        return ports[0]
    for index, port in enumerate(ports, 1):
        print(f"{index}) {display(port)}", file=sys.stderr)
    if not sys.stdin.isatty():
        raise ValueError("Multiple devices. Supply an explicit device path.")
    print("Choose a device number: ", file=sys.stderr, end="", flush=True)
    choice = sys.stdin.readline().strip()
    if not choice.isdecimal() or not 1 <= int(choice) <= len(ports):
        raise ValueError("Invalid device selection.")
    return ports[int(choice) - 1]


def resolve(device):
    """Only follow a renamed path with a unique, matching hardware identity."""
    path = device["path"]
    if not device["usb"]:
        return path if os.path.exists(path) else None
    matches = [p for p in devices() if (p["usb"], p["serial"]) == (device["usb"], device["serial"])]
    if device["unique"]:
        return matches[0]["path"] if len(matches) == 1 else None
    if any(p["path"] == path.replace("/dev/tty.", "/dev/cu.") for p in matches):
        return path
    return None
