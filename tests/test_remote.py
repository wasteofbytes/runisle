"""Exercise remote management without granting privileges or contacting a host."""

from contextlib import ExitStack
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch, call

import remote

ROOT = Path(__file__).resolve().parents[1]


class Remote(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        for name in ("OWNER", "UNIT", "SUDOERS", "STATE"):
            stack.enter_context(patch.object(remote, name, self.home / name))
        self.admin = stack.enter_context(patch.object(remote, "admin"))
        self.account = stack.enter_context(patch.object(remote, "account"))
        self.active = stack.enter_context(patch.object(remote, "active", return_value=True))
        stack.enter_context(patch("platform.freedesktop_os_release",
                                return_value={"ID": "ubuntu", "VERSION_ID": "24.04"}))

    def command(self, *args):
        remote.OWNER.write_text("1001")
        remote.UNIT.touch()
        with patch.object(sys, "platform", "linux"), \
                patch.object(sys, "argv", ["remote", *args]), patch.object(Path, "is_dir", return_value=True), \
                patch("pwd.getpwnam", return_value=type("User", (), dict(pw_uid=1001, pw_dir=str(remote.HOME)))):
            remote.main()

    def test_install_and_dispatch_offline(self):
        sha = "a" * 40
        with tarfile.open(self.home / "release.tar.gz", "w:gz") as archive:
            for name in ("runisle", "remote.py", "Dockerfile", "workspace-clone.mjs", "serial-gateway"):
                archive.add(ROOT / name, arcname=f"runisle-{sha}/{name}")
        uname = self.home / "uname"
        uname.write_text("#!/bin/bash\necho Linux\n")
        uname.chmod(0o755)
        curl = self.home / "curl"
        curl.write_text("""#!/bin/bash
set -eu
echo "$*" >> "$HOME/downloads"
case "$*" in
    *main/launcher*) cp "$ROOT/launcher" "${!#}" ;;
    *commits/main*) echo "$SHA" ;;
    *codeload*) cp "$HOME/release.tar.gz" "${!#}" ;;
    *) exit 1 ;;
esac
""")
        curl.chmod(0o755)
        env = dict(os.environ, HOME=str(self.home), ROOT=str(ROOT), SHA=sha,
                   SHELL="/bin/bash", PATH=f"{self.home}:{os.environ['PATH']}")
        with patch.dict(os.environ, env):
            subprocess.run(["bash", "-s", "--", "--remote"], check=True,
                           input=(ROOT / "install.sh").read_bytes(), capture_output=True)
            cli = self.home / ".local/bin/runisle"
            subprocess.run([cli, "remote", "--help"], check=True, capture_output=True)
            downloads = self.home / "downloads"
            self.assertEqual(len(downloads.read_text().splitlines()), 3)
            # Replace only the temporary package entrypoint to avoid system changes.
            entry = self.home / ".local/share/runisle/versions" / sha / "runisle"
            entry.write_text('#!/bin/bash\n[[ "$*" == "remote update" ]]\n')
            subprocess.run([cli, "remote", "update"], check=True)
            self.assertEqual(len(downloads.read_text().splitlines()), 4)

    def test_create_dedicated_account(self):
        with patch.object(remote, "HOME", self.home / "new"), \
                patch("pwd.getpwnam", side_effect=[KeyError(), type("User", (), dict(pw_uid=1002))]), \
                patch.object(remote, "install") as install:
            remote.create_account()
        install.assert_called_once_with(remote.OWNER, "1002\n")
        self.admin.assert_any_call("useradd", "--create-home", "--shell", "/bin/bash", "runisle")
        self.account.assert_called_with("mkdir", "-p", "projects", ".codex")

    def test_cli_dispatch(self):
        for args, code in [(("--help",), 0), (("ssh", "setup"), 2), (("stop", "now"), 2)]:
            result = subprocess.run([ROOT / "runisle", "remote", *args], capture_output=True)
            self.assertEqual(result.returncode, code)
            self.assertIn(b"runisle remote", result.stdout + result.stderr)

    def test_cancel_before_changes(self):
        with patch("builtins.input", return_value="yes"), self.assertRaises(SystemExit):
            remote.setup()
        self.admin.assert_not_called()
        self.account.assert_not_called()

    def test_refuse_unrelated_user(self):
        with patch("pwd.getpwnam") as user, self.assertRaises(SystemExit):
            user.return_value.pw_dir = str(remote.HOME)
            remote.create_account()
        self.admin.assert_not_called()

    def test_setup_and_repair(self):
        with patch("builtins.input", return_value="FULL ACCESS"), \
                patch.object(remote, "login_status", side_effect=[False, True, True]), \
                patch.object(remote, "install") as install:
            self.command("setup")
            self.command("setup")
        self.assertEqual(self.account.call_args_list.count(call(remote.CODEX, "login", "--device-auth")), 1)
        self.assertIn(call(remote.SUDOERS, "runisle ALL=(ALL:ALL) NOPASSWD: ALL\n", "0440"),
                      install.call_args_list)
        self.account.assert_called_with(remote.CODEX, "remote-control", "pair")
        self.admin.assert_called_with("systemctl", "enable", "--now", remote.UNIT.name)

    def test_failed_auth_does_not_grant_sudo(self):
        with patch("builtins.input", return_value="FULL ACCESS"), \
                patch.object(remote, "login_status", return_value=False), \
                patch.object(remote, "install") as install, self.assertRaises(SystemExit):
            self.command("setup")
        install.assert_not_called()

    def test_failed_first_pair_revokes_grant(self):
        with patch("builtins.input", return_value="FULL ACCESS"), \
                patch.object(remote, "login_status", return_value=True), \
                patch.object(remote, "install"), \
                patch.object(remote, "pair", side_effect=subprocess.CalledProcessError(1, "pair")), \
                self.assertRaises(subprocess.CalledProcessError):
            self.command("setup")
        self.admin.assert_any_call("rm", "-f", remote.SUDOERS)
        self.admin.assert_called_with("systemctl", "disable", "--now", remote.UNIT.name)

    def test_login_output_is_captured(self):
        self.account.return_value.stdout = "Logged in using an API key"
        self.assertFalse(remote.login_status())
        self.assertEqual(self.account.call_args.kwargs["stderr"], subprocess.STDOUT)
        self.account.return_value.stdout = "Logged in using ChatGPT"
        self.assertTrue(remote.login_status())

    def test_service_lifecycle(self):
        self.command("stop")
        self.admin.assert_called_with("systemctl", "disable", "--now", remote.UNIT.name)
        self.command("start")
        self.admin.assert_called_with("systemctl", "enable", "--now", remote.UNIT.name)
        self.command("restart")
        self.admin.assert_called_with("systemctl", "restart", remote.UNIT.name)
        self.active.return_value = False
        with self.assertRaises(SystemExit):
            self.command("pair")
        self.account.assert_not_called()
        self.command("uninstall")
        self.admin.assert_any_call("rm", "-f", remote.SUDOERS, remote.UNIT, remote.STATE / "start.py")
        self.assertTrue(remote.OWNER.exists())

    def test_update_failure_restores_running_service(self):
        with patch.object(remote, "install_codex", side_effect=OSError), self.assertRaises(OSError):
            self.command("update")
        self.admin.assert_called_with("systemctl", "start", remote.UNIT.name)

    def test_github_login(self):
        self.account.side_effect = [subprocess.CalledProcessError(1, "gh"), None, None, None]
        self.command("github", "setup")
        self.account.assert_any_call("gh", "auth", "login", "--hostname", "github.com",
                                     "--web", "--git-protocol", "https")
        self.account.assert_called_with("gh", "auth", "setup-git", "--hostname", "github.com")

    def test_reject_ssh_injection(self):
        for alias, host in [("../key", "example.org"), ("prod", "bad\nProxyCommand id")]:
            with patch("builtins.input", side_effect=[host, "deploy"]), self.assertRaises(SystemExit):
                remote.ssh_setup(alias)
        self.account.assert_not_called()

    def test_ssh_key_reuse_and_config(self):
        def local(*args, **kwargs):
            if args[0] != "ssh":
                return subprocess.run(args, cwd=self.home, check=True, capture_output=True)
        self.account.side_effect = local
        with patch("builtins.input", side_effect=["example.org", "deploy", ""] * 2):
            remote.ssh_setup("prod")
            key = self.home / ".ssh/runisle-prod"
            original = key.read_bytes()
            remote.ssh_setup("prod")
        self.assertEqual(original, key.read_bytes())
        config = key.parent / "config"
        self.assertEqual(config.read_text().count("Host prod"), 1)
        self.assertIn("StrictHostKeyChecking yes", config.read_text())
        self.assertEqual(config.stat().st_mode & 0o777, 0o600)
        self.account.assert_called_with("ssh", "prod", "true")

    @unittest.skipIf(sys.version_info < (3, 11), "Ubuntu setup uses tomllib")
    def test_config_preserves_existing_settings(self):
        directory = self.home / ".codex"
        directory.mkdir()
        config = directory / "config.toml"
        config.write_text('[projects."/home/runisle/projects"]\ntrust_level = "trusted"\n')
        for _ in range(2):
            subprocess.run([sys.executable, "-c", remote.CONFIGURE], cwd=self.home, check=True)
        self.assertEqual(config.read_text().count("approval_policy"), 1)
        self.assertIn('sandbox_mode = "danger-full-access"', config.read_text())
        self.assertIn("trust_level", config.read_text())

    def test_service_pid_translation(self):
        state = self.home / ".codex/app-server-daemon"
        state.mkdir(parents=True)
        (state / "daemon.pid").write_text('{"pid":1234,"processIdentity":{}}')
        with patch.object(Path, "home", return_value=self.home), patch("subprocess.run") as start:
            exec(remote.START.replace("/run/runisle-remote", str(self.home)), {})
            start.assert_called_once_with([remote.CODEX, "remote-control", "start"],
                                          stdout=subprocess.DEVNULL, check=True)
        self.assertEqual((self.home / "daemon.pid").read_text(), "1234\n")
        self.assertEqual(remote.SERVICE.count("ExecStart="), 1)
