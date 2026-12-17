"""Exercise the actual interactive launcher with a temporary Docker command recorder."""

import os
from pathlib import Path
import pty
import select
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

DOCKER = r'''#!/bin/bash
set -eu
[[ $1 == --context && $2 == colima ]]
shift 2
echo "$*" >> "$STATE/log"
case "$1 ${2:-}" in
    "volume inspect")
        if [[ $3 == --format ]]; then
            cat "$STATE/${!#}"
        elif [[ -f $STATE/collision ]]; then
            rm "$STATE/collision"
        else
            test -f "$STATE/$3"
        fi ;;
    "volume create")
        if [[ ${RACE:-} ]]; then echo other > "$STATE/${!#}"
        else echo "${8#io.runisle.creation=}" > "$STATE/${!#}"; fi ;;
    "volume ls") (cd "$STATE"; for f in runisle-*; do [[ ! -f $f ]] || echo "$f"; done) ;;
    "volume rm") rm "$STATE/$3" ;;
    "run -d") echo abc123 ;;
    "exec -i") cat > "$STATE/url"; exit "${CLONE_STATUS:-0}" ;;
    "build "*) test -f "${!#}/runisle-serial" ;;
esac
'''


class WorkspaceImage(unittest.TestCase):
    def test_serial_helper_with_legacy_builder(self):
        dockerfile = (ROOT / "Dockerfile").read_text()
        self.assertNotRegex(dockerfile, r"(?im)^\s*COPY\s+.*--chmod")
        helper = "/opt/runisle-serial/bin/runisle-serial"
        self.assertIn(f"COPY runisle-serial {helper}\nRUN chmod 755 {helper}", dockerfile)


class Launcher(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.state = Path(temp.name)
        self.launcher = ROOT / "runisle"
        self.path = f"{self.state}:{os.environ['PATH']}"
        for command, script in {
            "docker": DOCKER,
            "code": '#!/bin/bash\necho "$0 $DOCKER_CONTEXT $*" >> "$STATE/log"\nexit "${CODE_STATUS:-0}"\n',
            "python3": '''#!/bin/bash
if [[ $1 == */python_env.py ]]; then echo "$STATE/python3"
else
    echo "$*" >> "$STATE/log"
    if [[ $2 == launch ]]; then
        shift 4
        exec docker --context colima run -d "$@"
    fi
fi
''',
        }.items():
            path = self.state / command
            path.write_text(script)
            path.chmod(0o755)

    def launch(self, *args, success=True, answer="", **env):
        log = self.state / "log"
        log.write_text("")
        master, slave = pty.openpty()
        try:
            if answer:
                os.write(master, (answer + "\n").encode())
            result = subprocess.run(
                [self.launcher, *args], stdin=slave, stdout=slave, stderr=subprocess.PIPE,
                timeout=10, env=dict(os.environ, STATE=str(self.state),
                                     PATH=self.path, **env),
            )
            self.stderr = result.stderr.decode()
            self.assertEqual(result.returncode == 0, success, result.stderr)
            return log.read_text(), os.read(master, 4096).decode() if select.select([master], [], [], 0)[0] else ""
        finally:
            os.close(master)
            os.close(slave)

    def test_blank_and_reopen(self):
        (self.state / "collision").touch()
        log, output = self.launch("new")
        self.assertFalse((self.state / "collision").exists())
        self.assertIn("mkdir /workspace/repo && touch /workspace/.ready", log)
        self.assertIn("bash -i", log)
        self.assertNotIn("codex", log)
        self.assertNotIn("privileged", log)
        name = output.split("Reopen: runisle open ")[1].strip()
        self.assertRegex(name, r"^[a-z]+-[a-z]+-[0-9]+$")
        log, _ = self.launch("open", name, "--codex", "--vscode", "--serial", "/dev/example")
        self.assertIn("target=/home/node/.codex", log)
        self.assertIn("codex login", log)
        self.assertIn("attached-container+616263313233/workspace/repo", log)
        self.assertIn(f"session.py launch {name} /dev/example", log)
        self.assertNotIn("mkdir", log)

    def test_serial_without_path(self):
        log, _ = self.launch("new", "--name", "bench", "--serial")
        self.assertIn("session.py launch bench  --rm", log)

    def test_optional_device_and_live_commands(self):
        log, _ = self.launch("new", "--name", "bench", "--serial", "--codex")
        self.assertIn("session.py launch bench  --rm", log)
        self.assertIn("codex login", log)
        for args in ("list", "attach bench", "status bench", "detach bench"):
            log, _ = self.launch("serial", *args.split())
            self.assertIn("session.py " + args, log)
            self.assertNotIn("build", log)

    def test_vscode_discovery(self):
        # Keep the host's code executable out of the search path.
        self.path = str(self.state)
        for command in ("cat", "dirname", "id", "od", "tr"):
            (self.state / command).symlink_to(shutil.which(command))
        # Redirect /Applications so the test never opens a real Mac installation.
        self.launcher = self.state / "runisle"
        self.launcher.write_text((ROOT / "runisle").read_text().replace(
            '"/Applications/', '"$STATE/Applications/'))
        self.launcher.chmod(0o755)
        (self.state / "Dockerfile").symlink_to(ROOT / "Dockerfile")
        (self.state / "serial-gateway").symlink_to(ROOT / "serial-gateway")
        home = self.state / "home"
        bundle = "Applications/Visual Studio Code.app/Contents/Resources/app/bin/code"
        system, user = self.state / bundle, home / bundle
        cli = self.state / "code"
        for path in (system, user):
            path.parent.mkdir(parents=True)
            path.write_bytes(cli.read_bytes())
            path.chmod(0o755)
        self.launch("new", "--name", "notif")
        for path in (cli, system, user):
            log, _ = self.launch("open", "notif", "--vscode", HOME=str(home))
            self.assertIn(f"{path} colima --new-window --folder-uri "
                          "vscode-remote://attached-container+616263313233/workspace/repo", log)
            self.assertEqual(self.stderr, "")
            path.unlink()

        log, _ = self.launch("open", "notif", "--vscode", HOME=str(home))
        self.assertIn("bash -i", log)
        self.assertNotIn("command not found", self.stderr)
        self.assertIn("PATH", self.stderr)
        self.assertIn(f"attach to runisle-{os.getuid()}-notif", self.stderr)

    def test_vscode_failure_keeps_codex_running(self):
        log, _ = self.launch("new", "--name", "notif", "--vscode", "--codex", CODE_STATUS="1")
        self.assertIn("codex login", log)
        self.assertIn("in the Colima context and open /workspace/repo", self.stderr)

    def test_clone_and_switch_to_shell(self):
        url = "https://example.org/org/My.Repo.git"
        log, output = self.launch("new", url, "--codex")
        self.assertEqual((self.state / "url").read_text().strip(), url)
        self.assertIn("runisle open my-repo", output)
        log, _ = self.launch("open", "my-repo", "--serial", "/dev/example")
        self.assertIn("session.py launch my-repo /dev/example", log)
        self.assertIn("bash -i", log)
        self.assertNotIn("codex", log)
        self.assertIn("test -f /workspace/.ready", log)

    def test_delete_and_collisions(self):
        self.launch("new", "--name", "playground")
        self.launch("new", "--name", "playground", success=False)
        self.launch("delete", "playground", answer="n")
        self.launch("open", "playground")
        self.launch("delete", "playground", answer="y")
        self.launch("open", "playground", success=False)
        log, _ = self.launch("new", "--name", "taken", RACE="yes", success=False)
        self.assertNotIn("volume rm", log)
        self.assertNotIn("run -d", log)

    def test_rollback_and_invalid_args(self):
        log, _ = self.launch("new", "https://example.org/org/repo", CLONE_STATUS="1", success=False)
        self.assertIn("rm -f abc123", log)
        self.assertIn("volume rm", log)
        for args in ["new http://example.org/org/repo", "new --name Bad", "open",
                     "new --serial --serial", "delete foo --codex", "rebuild --codex"]:
            log, _ = self.launch(*args.split(), success=False)
            self.assertEqual(log, "")


if __name__ == "__main__":
    unittest.main()
