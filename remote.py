"""Management commands for a single-owner Ubuntu Codex host."""

import argparse
import os
from pathlib import Path
import platform
import pwd
import re
import subprocess
import sys
import tempfile

HOME = Path("/home/runisle")
STATE = Path("/var/lib/runisle-remote")
OWNER = STATE / "uid"
SUDOERS = Path("/etc/sudoers.d/runisle-remote")
UNIT = Path("/etc/systemd/system/runisle-remote.service")
PREFIX = "/opt/runisle"
CODEX = PREFIX + "/bin/codex"

# The managed daemon supports manual pairing. Its own PID file is JSON,
# whereas systemd expects a single decimal PID.
SERVICE = """[Unit]
Description=Runisle Codex Remote
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=0

[Service]
Type=forking
User=runisle
WorkingDirectory=/home/runisle/projects
Environment=HOME=/home/runisle CODEX_HOME=/home/runisle/.codex
Environment=PATH=/opt/runisle/bin:/usr/local/bin:/usr/bin:/bin
UMask=0077
RuntimeDirectory=runisle-remote
PIDFile=/run/runisle-remote/daemon.pid
ExecStart=/usr/bin/python3 /var/lib/runisle-remote/start.py
ExecStop=/opt/runisle/bin/codex remote-control stop
Restart=always
RestartSec=15
TimeoutStartSec=90
TimeoutStopSec=45

[Install]
WantedBy=multi-user.target
"""

START = """
import json
from pathlib import Path
import subprocess

subprocess.run(['/opt/runisle/bin/codex', 'remote-control', 'start'],
               stdout=subprocess.DEVNULL, check=True)
state = Path.home() / '.codex/app-server-daemon/daemon.pid'
pid = json.loads(state.read_text())['pid']
if not isinstance(pid, int) or pid <= 1:
    raise SystemExit('Invalid Codex daemon PID')
Path('/run/runisle-remote/daemon.pid').write_text(str(pid) + '\\n')
"""


def install_service():
    install(STATE / "start.py", START)
    install(UNIT, SERVICE)
    admin("systemctl", "daemon-reload")


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def admin(*args, **kwargs):
    return run("sudo", "--", *args, **kwargs)


def account(*args, **kwargs):
    # Avoid inheriting the operator's GitHub/API tokens or inaccessible cwd.
    return run("sudo", "-H", "-u", "runisle", "--", "env", "-i",
               f"HOME={HOME}", f"CODEX_HOME={HOME}/.codex", "USER=runisle",
               "PATH=/opt/runisle/bin:/usr/local/bin:/usr/bin:/bin",
               "LANG=C.UTF-8", "TERM=" + os.environ.get("TERM", "xterm"),
               "bash", "-c", 'cd "$HOME" && umask 077 && exec "$@"', "runisle",
               *args, **kwargs)


def install(path, contents, mode="0644"):
    with tempfile.NamedTemporaryFile(mode="w") as source:
        source.write(contents)
        source.flush()
        if path == SUDOERS:
            admin("visudo", "-cf", source.name)
        admin("install", "-o", "root", "-g", "root", "-m", mode, source.name, path)


def verify_account():
    user = pwd.getpwnam("runisle")
    if (user.pw_uid == 0 or user.pw_dir != str(HOME)
            or not OWNER.exists() or OWNER.read_text().strip() != str(user.pw_uid)):
        sys.exit("Refusing to manage an unrelated runisle account.")


def create_account():
    try:
        verify_account()
    except KeyError:
        if OWNER.exists() or HOME.exists():
            sys.exit("Existing Runisle data needs manual recovery before setup.")
        admin("useradd", "--create-home", "--shell", "/bin/bash", "runisle")
        admin("install", "-d", "-m", "0755", STATE)
        install(OWNER, str(pwd.getpwnam("runisle").pw_uid) + "\n")
    account("mkdir", "-p", "projects", ".codex")


def service(action):
    admin("systemctl", action, UNIT.name)


def active():
    return subprocess.run(["systemctl", "is-active", "--quiet", UNIT.name]).returncode == 0


def install_codex():
    admin("npm", "install", "--global", "--prefix", PREFIX, "@openai/codex@latest")
    account(CODEX, "remote-control", "pair", "--help", stdout=subprocess.DEVNULL)
    account(CODEX, "app-server", "daemon", "update", "--from-cli", "--yes")


def login_status():
    # API key authentication cannot enroll a ChatGPT Remote host.
    try:
        result = account(CODEX, "login", "status", stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True)
    except subprocess.CalledProcessError:
        return False
    return "chatgpt" in result.stdout.lower()


def pair():
    if not active():
        sys.exit("Remote is offline. Run runisle remote start or inspect runisle remote logs.")
    print("In ChatGPT mobile, open Codex Remote and use this temporary pairing code.", flush=True)
    account(CODEX, "remote-control", "pair")


def setup():
    print("Use a dedicated VM. Codex will have passwordless sudo and can read all "
          "credentials, change this host and deploy without approval. Setup restarts Remote.")
    if input("Type FULL ACCESS to continue: ") != "FULL ACCESS":
        sys.exit("Setup cancelled.")
    if not OWNER.exists() and (SUDOERS.exists() or UNIT.exists()):
        sys.exit("Refusing to overwrite an existing service or sudo policy.")
    admin("apt-get", "update")
    admin("apt-get", "install", "-y", "ca-certificates", "git", "gh", "openssh-client",
          "nodejs", "npm", "bubblewrap", "ripgrep")
    create_account()
    if UNIT.exists():
        service("stop")
    if not Path(CODEX).is_file():
        install_codex()
    else:
        account(CODEX, "app-server", "daemon", "update", "--from-cli", "--yes")
    account("python3", "-c", CONFIGURE)
    if not login_status():
        account(CODEX, "login", "--device-auth")
        if not login_status():
            sys.exit("ChatGPT login failed. Retry runisle remote setup.")
    install_service()
    first_grant = not SUDOERS.exists()
    install(SUDOERS, "runisle ALL=(ALL:ALL) NOPASSWD: ALL\n", "0440")
    try:
        account("sudo", "-n", "true")
        admin("systemctl", "enable", "--now", UNIT.name)
        pair()
    except (subprocess.CalledProcessError, OSError, SystemExit, KeyboardInterrupt):
        if first_grant:
            print("Activation failed. Removing the new sudo grant and stopping Remote. "
                  "Check runisle remote logs, then retry setup.", file=sys.stderr)
            try:
                admin("rm", "-f", SUDOERS)
            finally:
                admin("systemctl", "disable", "--now", UNIT.name)
        raise


# Preserve Codex settings and project trust entries across setup runs.
CONFIGURE = """
from pathlib import Path
import tomllib
path = Path('.codex/config.toml')
text = path.read_text() if path.exists() else ''
config = tomllib.loads(text)
for key, value in {'approval_policy':'never', 'sandbox_mode':'danger-full-access'}.items():
    if key in config and config[key] != value:
        raise SystemExit(f'Conflicting {key} in {path}. Review before retrying setup.')
    if key not in config:
        text = f'{key} = "{value}"\\n' + text
if not path.exists() or path.read_text() != text:
    path.write_text(text)
"""


def github():
    try:
        account("gh", "api", "user", "--jq", ".login")
    except subprocess.CalledProcessError:
        account("gh", "auth", "login", "--hostname", "github.com", "--web",
                "--git-protocol", "https")
        account("gh", "api", "user", "--jq", ".login")
    account("gh", "auth", "setup-git", "--hostname", "github.com")


def ssh_setup(alias):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", alias):
        sys.exit("Use a lowercase SSH alias with letters, digits and hyphens.")
    host = input("Target hostname or IPv4 address: ").strip()
    user = input("Target deployment username: ").strip()
    if not (re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", host)
            and re.fullmatch(r"[a-z_][a-z0-9_-]*", user)):
        sys.exit("Invalid hostname or username.")
    key = f".ssh/runisle-{alias}"
    block = (f"Host {alias}\n  HostName {host}\n  User {user}\n  IdentityFile ~/{key}\n"
             "  IdentitiesOnly yes\n  StrictHostKeyChecking yes\n  BatchMode yes\n")
    account("python3", "-c", ADD_HOST, alias, block, "check")
    account("mkdir", "-p", ".ssh")
    account("chmod", "700", ".ssh")
    account("bash", "-ec", 'if [[ ! -e $1 ]]; then ssh-keygen -t ed25519 -N "" -f "$1"; fi',
            "runisle", key)
    print("Add this public key to the target user's authorized_keys. "
          "Verify the host fingerprint independently before accepting it.", flush=True)
    account("cat", key + ".pub")
    input("Press Enter when ready to test the connection. ")
    account("ssh", "-F", "/dev/null", "-o", "IdentitiesOnly=yes", "-o",
            "StrictHostKeyChecking=ask", "-o", "PreferredAuthentications=publickey",
            "-i", key, f"{user}@{host}", "true")
    account("python3", "-c", ADD_HOST, alias, block)
    account("ssh", alias, "true")


ADD_HOST = """
from pathlib import Path
import sys
alias, block = sys.argv[1:3]
path = Path('.ssh/config')
text = path.read_text() if path.exists() else ''
if block not in text:
    for line in text.splitlines():
        parts = line.lower().split()
        if parts and parts[0] == 'host' and alias in parts[1:]:
            raise SystemExit('Existing SSH alias. Choose another name.')
    if len(sys.argv) > 3:
        sys.exit(0)
    path.write_text(block + '\\n' + text)
path.chmod(0o600)
"""


def main():
    parser = argparse.ArgumentParser(prog="runisle remote")
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("setup", "pair", "start", "stop", "restart", "status", "logs",
                 "update", "uninstall", "github", "ssh"):
        cmd = commands.add_parser(name)
        if name in ("github", "ssh"):
            cmd.add_argument("operation", choices=["setup"])
        if name == "ssh":
            cmd.add_argument("alias")
    args = parser.parse_args()
    action = args.action
    if sys.platform != "linux" or not Path("/run/systemd/system").is_dir():
        sys.exit("Remote requires an Ubuntu 24.04 VM running systemd.")
    os_info = platform.freedesktop_os_release()
    if (os_info.get("ID"), os_info.get("VERSION_ID")) != ("ubuntu", "24.04"):
        sys.exit("Remote requires Ubuntu 24.04.")
    if action == "setup":
        setup()
        return
    if not OWNER.exists():
        sys.exit("Run runisle remote setup first.")
    verify_account()
    if action == "uninstall":
        if UNIT.exists():
            admin("systemctl", "disable", "--now", UNIT.name)
        admin("rm", "-f", SUDOERS, UNIT, STATE / "start.py")
        admin("systemctl", "daemon-reload")
        print("Service and sudo rule removed. Account, credentials and projects retained.")
        return
    if not UNIT.exists():
        sys.exit("Run runisle remote setup first.")
    if action == "status":
        account(CODEX, "--version")
        online = active()
        signed_in = login_status()
        print("Service:", "active" if online else "inactive", flush=True)
        print("ChatGPT:", "signed in" if signed_in else "login required", flush=True)
        if online:
            account(CODEX, "app-server", "daemon", "version")
        if not (online and signed_in):
            sys.exit(1)
    elif action == "logs":
        admin("journalctl", "--unit", UNIT.name, "--lines", "100", "--no-pager")
    elif action == "pair":
        pair()
    elif action in ("start", "stop"):
        admin("systemctl", "enable" if action == "start" else "disable", "--now", UNIT.name)
    elif action == "restart":
        service("restart")
    elif action == "github":
        github()
    elif action == "ssh":
        ssh_setup(args.alias)
    elif action == "update":
        running = active()
        service("stop")
        try:
            install_codex()
            install_service()
        finally:
            if running:
                service("start")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"runisle remote: {error}")
    except (KeyboardInterrupt, EOFError):
        sys.exit("Cancelled.")
