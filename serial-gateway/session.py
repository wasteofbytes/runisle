"""Manage a single background RFC 2217 listener per running Colima container."""

import fcntl
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import uuid

from devices import choose, devices, display
from rfc2217 import serve

DOCKER = ["docker", "--context", "colima"]
STORE = Path.home() / ".local/share/runisle/serial"
PUBLISH = """
import os, sys, tempfile
with tempfile.NamedTemporaryFile(mode='w', dir='/tmp', delete=False) as f:
    f.write(sys.argv[1])
os.replace(f.name, '/tmp/runisle-serial.json')
"""
PROBE = """
const socket = require('net').connect(+process.argv[1], 'host.docker.internal');
socket.setTimeout(3000, () => process.exit(1));
socket.once('error', () => process.exit(1));
socket.once('connect', () => socket.destroy());
"""


def docker(*args):
    return subprocess.check_output([*DOCKER, *args], text=True, timeout=15).strip()


def publish(container, state):
    docker("exec", container, "/opt/runisle-serial/bin/python", "-c", PUBLISH, json.dumps(state))


def running(name):
    uid = os.getuid()
    container = docker("ps", "--no-trunc", "-q", "--filter", f"label=io.runisle.owner={uid}",
                       "--filter", f"label=io.runisle.workspace=runisle-{uid}-{name}")
    if not re.fullmatch("[a-f0-9]{64}", container):
        raise ValueError(f"Expected one running Runisle workspace named {name}.")
    return container


def listen(device):
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(2)
    url = f"rfc2217://host.docker.internal:{listener.getsockname()[1]}"
    if device["mode"] == "uart":
        url += "?ign_set_control"
    return listener, url


def manage(container, name, device, listener=None, url=None):
    STORE.mkdir(mode=0o700, parents=True, exist_ok=True)
    marker = STORE / container
    with (STORE / "changes.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if device and not listener:
            listener, url = listen(device)
        if device:
            try:
                docker("exec", container, "test", "-x", "/opt/runisle-serial/bin/runisle-serial")
            except subprocess.CalledProcessError as error:
                raise ValueError(f"Missing workspace helper. Exit and run runisle open {name} --serial.") from error
            try:
                docker("exec", container, "node", "-e", PROBE, str(listener.getsockname()[1]))
                listener.settimeout(3)
                probe, _ = listener.accept()
                probe.close()
            except (OSError, subprocess.SubprocessError) as error:
                raise ValueError("Workspace cannot reach the gateway. Check Colima host networking.") from error
        marker.unlink(missing_ok=True)
        publish(container, {"name": name})
        if not device:
            (STORE / f"{container}.log").unlink(missing_ok=True)
            return
        token = uuid.uuid4().hex
        state = dict(device, name=name, token=token, url=url, connected=True, error="")
        marker.write_text(token)
        try:
            with (STORE / f"{container}.log").open("w") as log:
                process = subprocess.Popen(
                    [sys.executable, __file__, "worker", container, json.dumps(state), str(listener.fileno())],
                    pass_fds=(listener.fileno(),), start_new_session=True, stdin=subprocess.DEVNULL,
                    stdout=log, stderr=log)
            publish(container, state)
            if process.poll() is not None:
                raise ValueError(f"Gateway exited. See {STORE / (container + '.log')}")
        except BaseException:
            marker.unlink(missing_ok=True)
            publish(container, {"name": name})
            raise
        print(f"Serial: {display(device)}. Run runisle-serial status in the workspace.", file=sys.stderr)


def worker(container, state, fd):
    marker = STORE / container
    waiter = subprocess.Popen([*DOCKER, "wait", container], stdout=subprocess.DEVNULL)

    def current():
        try:
            return marker.read_text() == state["token"]
        except FileNotFoundError:
            return False

    def update(**changes):
        if any(state.get(key) != value for key, value in changes.items()):
            with (STORE / "changes.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                if current():
                    state.update(changes)
                    publish(container, state)

    try:
        with socket.socket(fileno=fd) as listener:
            serve(listener, state.copy(), lambda: waiter.poll() is None and current(), update)
    finally:
        exited = waiter.poll() is not None
        if not exited:
            waiter.terminate()
            waiter.wait(timeout=5)
        with (STORE / "changes.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if current():
                marker.unlink()
                (STORE / f"{container}.log").unlink(missing_ok=True)
                if not exited:
                    publish(container, {"name": state["name"]})


def main(action, *args):
    if action == "worker":
        worker(args[0], json.loads(args[1]), int(args[2]))
        return
    if action == "list" and not args:
        print("\n".join(map(display, devices())) or "No USB serial devices found.")
        return
    if not args or not re.fullmatch("[a-z0-9]+(?:[a-z0-9-]*[a-z0-9])?", args[0]):
        raise ValueError("Supply a valid workspace name.")
    name = args[0]
    if action == "launch":
        device = choose(args[1], name)
        options = ["-e", f"RUNISLE_WORKSPACE={name}"]
        if device:
            listener, url = listen(device)
            for key in ("RUNISLE_SERIAL_URL", "ESPTOOL_PORT", "PLATFORMIO_UPLOAD_PORT"):
                options.extend(["-e", f"{key}={url}"])
        container = docker("run", "-d", *options, *args[2:])
        try:
            if device:
                manage(container, name, device, listener, url)
            print(container)
        except BaseException:
            docker("rm", "-f", container)
            raise
    elif action == "status" and len(args) == 1:
        print(docker("exec", running(name), "runisle-serial", "status"))
    elif action == "detach" and len(args) == 1:
        manage(running(name), name, None)
    elif action == "attach" and len(args) <= 2:
        container = running(name)
        device = choose(args[1] if len(args) == 2 else "", name)
        if device:
            manage(container, name, device)
    else:
        raise ValueError("See runisle --help for serial commands.")


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"runisle serial: {error}")
