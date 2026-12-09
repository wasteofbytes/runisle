"""Select a host interpreter with the RFC 2217 gateway dependencies."""

import fcntl
from pathlib import Path
import subprocess
import sys


def supports_gateway(python):
    return python.is_file() and subprocess.run(
        [str(python), "-c", "from serial import Serial; from esp_rfc2217_server.redirector import Redirector"],
        stderr=subprocess.DEVNULL,
    ).returncode == 0


def gateway_python():
    host = Path(sys.executable)
    if supports_gateway(host):
        return host

    if sys.version_info < (3, 10):
        sys.exit("runisle: Install Python 3.10 or later to set up --serial.")
    store = Path.home() / ".local" / "share" / "runisle"
    store.mkdir(parents=True, exist_ok=True)
    env = store / f"serial-venv-{sys.version_info.major}.{sys.version_info.minor}"
    python = env / "bin" / "python"
    with (store / "serial-setup.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not supports_gateway(python):
            print("runisle: Setting up the host serial gateway...", file=sys.stderr)
            subprocess.run([host, "-m", "venv", env], check=True, stdout=sys.stderr)
            subprocess.run(
                [python, "-m", "pip", "install", "pyserial>=3.5,<4", "esptool>=5,<6"],
                check=True, stdout=sys.stderr,
            )
            if not supports_gateway(python):
                sys.exit("runisle: The serial environment could not load pySerial and esptool.")
    return python


if __name__ == "__main__":
    try:
        print(gateway_python())
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"runisle: Could not prepare the host serial gateway: {error}")
