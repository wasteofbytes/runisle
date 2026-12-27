"""Exercise the installer and installed launcher with local release archives."""

import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Installer(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.cli = self.home / ".local/bin/runisle"
        self.current = self.home / ".local/share/runisle/current"
        self.downloads = self.home / "downloads"
        self.env = dict(HOME=str(self.home), ROOT=str(ROOT), SHELL="/bin/bash",
                        PATH=f"{self.home}:{os.defpath}")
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
        docker = self.home / "docker"
        docker.write_text("#!/bin/bash\nexit 0\n")
        docker.chmod(0o755)

    def release(self, revision, omit=None):
        self.env["SHA"] = revision * 40
        # Current launchers must work without the legacy compatibility marker.
        with tarfile.open(self.home / "release.tar.gz", "w:gz") as archive:
            for name in ("runisle", "Dockerfile", "workspace-clone.mjs", "serial-gateway"):
                if name != omit:
                    archive.add(ROOT / name, arcname=f"runisle-{self.env['SHA']}/{name}")

    def invoke(self, *args, success=True):
        result = subprocess.run(args, env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result

    def test_install_help_and_update(self):
        self.release("a")
        self.invoke(ROOT / "install.sh")
        self.assertEqual(self.current.read_text().strip(), "a" * 40)
        downloads = self.downloads.read_text()
        help_text = self.invoke(self.cli, "--help").stdout
        self.assertIn("runisle new", help_text)
        self.assertNotIn("runisle remote", help_text)
        self.invoke(self.cli, "remote", "update", success=False)
        self.assertEqual(self.downloads.read_text(), downloads)

        self.release("b")
        self.invoke(self.cli, "rebuild")
        self.assertEqual(self.current.read_text().strip(), "b" * 40)

    def test_incomplete_update_preserves_installed_version(self):
        self.release("a")
        self.invoke(ROOT / "install.sh")
        self.release("b", omit="Dockerfile")
        result = self.invoke(self.cli, "rebuild", success=False)
        self.assertIn("Update is missing Dockerfile", result.stderr)
        self.assertEqual(self.current.read_text().strip(), "a" * 40)
        self.invoke(self.cli, "--help")

    def test_reject_remote_install_before_downloading(self):
        # Older installers accepted this flag only on Linux.
        uname = self.home / "uname"
        uname.write_text("#!/bin/bash\necho Linux\n")
        uname.chmod(0o755)
        self.invoke(ROOT / "install.sh", "--remote", success=False)
        self.assertFalse(self.downloads.exists())
        self.assertFalse(self.cli.exists())

    def test_existing_launchers_can_validate_this_release(self):
        # Older Mac launchers check -s on this path before running any new code.
        self.assertGreater((ROOT / "remote.py").stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
