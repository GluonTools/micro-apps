"""End-to-end: real `uv tool install`s into a throwaway sandbox (integration tier, minutes).

Each test gets its own tool dir, bin dir and XDG dirs, but shares your uv cache
and Python downloads, so built packages (PyGObject…) are reused between runs.
Apps are started on the headless displays the runner provides.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from automatall.catalog import Catalog, Source
from tests.headless import tier, toolkit_env, toolkit_of

REPO = Path(__file__).resolve().parent.parent


def _uv_dir(*args: str) -> str:
    return subprocess.run(["uv", *args], capture_output=True, text=True, check=True).stdout.strip()


@tier("integration")
class IntegrationTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Resolved before any test changes XDG_* (uv derives these from them)
        cls.uv_cache = _uv_dir("cache", "dir")
        cls.uv_pythons = _uv_dir("python", "dir")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="automatall-it-")
        self.addCleanup(tmp.cleanup)
        self.sandbox = Path(tmp.name)
        self.env = {
            **os.environ,
            "UV_TOOL_DIR": str(self.sandbox / "tools"),
            "UV_TOOL_BIN_DIR": str(self.sandbox / "bin"),
            "XDG_DATA_HOME": str(self.sandbox / "data"),
            "XDG_CONFIG_HOME": str(self.sandbox / "config"),
            "XDG_CACHE_HOME": str(self.sandbox / "cache"),
            "UV_CACHE_DIR": self.uv_cache,
            "UV_PYTHON_INSTALL_DIR": self.uv_pythons,
        }
        self.env.pop("AUTOMATALL_CATALOG", None)

    def automatall(self, *args: str, catalog: str | None = str(REPO), executable: list[str] | None = None,
                   env: dict | None = None) -> str:
        command = (executable or [sys.executable, "-m", "automatall"])
        command = command + (["--catalog", catalog] if catalog else []) + list(args)
        result = subprocess.run(command, env=env or self.env, capture_output=True, text=True, timeout=900)
        if result.returncode != 0:
            self.fail(f"`automatall {' '.join(args)}` failed:\n{result.stdout[-3000:]}\n{result.stderr[-3000:]}")
        return result.stdout

    def assert_starts(self, command: str, toolkit: str | None, seconds: float = 5):
        """The installed app is still running after `seconds` (it did not crash on start)."""
        executable = self.sandbox / "bin" / command
        self.assertTrue(executable.exists(), f"{executable} was not installed")
        try:
            result = subprocess.run([str(executable)], env=toolkit_env(toolkit, self.env),
                                    capture_output=True, text=True, timeout=seconds, cwd=self.sandbox)
        except subprocess.TimeoutExpired:
            return
        self.fail(f"{command} exited with {result.returncode} within {seconds}s:\n{result.stderr[-2000:]}")

    def git(self, folder: Path, *args: str):
        subprocess.run(["git", "-C", str(folder), "-c", "user.name=test", "-c", "user.email=test@example.com",
                        *args], check=True, capture_output=True)


class TestInstallLifecycle(IntegrationTestCase):
    def test_install_launch_remove(self):
        self.automatall("install", "--skip-system-deps", "symlink_creator")

        entry = self.sandbox / "data" / "applications" / "automatall-symlink_creator.desktop"
        self.assertIn(f"Exec={self.sandbox / 'bin' / 'symlink-creator'}", entry.read_text())
        state = json.loads((self.sandbox / "data" / "automatall" / "installed.json").read_text())
        self.assertEqual(state["apps"]["symlink_creator"]["package"], "automatall-symlink-creator")
        self.assertIn("symlink_creator  v1.0.0", self.automatall("list", "--installed"))
        self.assert_starts("symlink-creator", "gtk3")

        self.automatall("remove", "symlink_creator")
        self.assertFalse(entry.exists())
        self.assertFalse((self.sandbox / "bin" / "symlink-creator").exists())
        self.assertIn("No apps match", self.automatall("list", "--installed"))


class TestNewMachine(IntegrationTestCase):
    """Install the manager itself from git, use a git catalog, pick up an upstream change."""

    def test_manager_from_git_and_update(self):
        remote = self.sandbox / "remote"
        subprocess.run(["git", "clone", "-q", str(REPO), str(remote)], check=True)
        subprocess.run(["uv", "tool", "install", "--quiet", "--managed-python", f"git+file://{remote}"],
                       env=self.env, check=True, capture_output=True, timeout=900)
        manager = [str(self.sandbox / "bin" / "automatall")]
        catalog = f"file://{remote}"

        self.assertIn("symlink_creator", self.automatall("list", catalog=catalog, executable=manager))
        self.automatall("install", "--skip-system-deps", "symlink_creator", catalog=catalog, executable=manager)
        self.assertIn("up to date", self.automatall("update", "--check", catalog=catalog, executable=manager))

        logic = remote / "apps" / "symlink_creator" / "src" / "symlink_creator" / "logic.py"
        logic.write_text(logic.read_text() + "\n# upstream change\n")
        self.git(remote, "commit", "-qam", "change symlink_creator")
        out = self.automatall("update", "--check", catalog=catalog, executable=manager)
        self.assertIn("symlink_creator: update available (changed since installed)", out)

        self.assertIn("Updated: symlink_creator", self.automatall("update", catalog=catalog, executable=manager))
        installed = next((self.sandbox / "tools" / "automatall-symlink-creator").glob(
            "lib/python*/site-packages/symlink_creator/logic.py"))
        self.assertIn("# upstream change", installed.read_text())
        self.assertIn("up to date", self.automatall("update", "--check", catalog=catalog, executable=manager))


class TestAppGenerator(IntegrationTestCase):
    def test_generated_app_installs_and_starts(self):
        catalog = self.sandbox / "catalog"
        (catalog / "apps").mkdir(parents=True)
        (catalog / "catalog.yaml").write_text("external: []\n")
        subprocess.run(["uv", "run", "--quiet", "--project", str(REPO / "apps" / "app_template"), "python", "-c",
                        "import sys; from app_template.logic import create_app_structure as c; "
                        "ok, msg, _ = c(sys.argv[1], 'word_counter', 'Counts words', 'tools', ['text']); "
                        "sys.exit(0 if ok else msg)", str(catalog / "apps")],
                       check=True, capture_output=True, timeout=600)

        self.assertIn("word_counter", self.automatall("list", catalog=str(catalog)))
        self.automatall("install", "--skip-system-deps", "word_counter", catalog=str(catalog))
        self.assert_starts("word-counter", "gtk3")


class TestEveryApp(IntegrationTestCase):
    def test_every_app_installs_and_starts(self):
        catalog = Catalog.load(Source(str(REPO)), log=lambda _: None)
        for app in catalog.apps.values():
            with self.subTest(app=app.id):
                missing = [d.name for d in app.system_dependencies if not d.optional and not d.is_satisfied()]
                if missing:
                    self.skipTest(f"{app.id} needs {', '.join(missing)} on this machine")
                self.automatall("install", "--skip-system-deps", app.id)
                self.assert_starts(app.command, toolkit_of([d.name for d in app.system_dependencies]))


if __name__ == "__main__":
    unittest.main()
