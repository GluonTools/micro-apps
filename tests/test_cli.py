"""The `micro-apps` command line against this repository's catalog (unit tier: nothing is installed)."""
import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from micro_apps import cli
from tests.offline import offline_externals

REPO = Path(__file__).resolve().parent.parent


class CliTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        # An empty uv tool dir: `uv tool list` sees nothing installed
        env = {"UV_TOOL_DIR": str(root / "tools"), "UV_TOOL_BIN_DIR": str(root / "bin"),
               "XDG_DATA_HOME": str(root / "data"), "XDG_CONFIG_HOME": str(root / "config"),
               "XDG_CACHE_HOME": str(root / "cache")}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_cli(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), offline_externals():
            code = cli.main(["--catalog", str(REPO), *args])
        return code, out.getvalue(), err.getvalue()


class TestCli(CliTestCase):
    def test_list_shows_every_app(self):
        code, out, err = self.run_cli("list")
        self.assertEqual(code, 0, err)
        for folder in REPO.glob("apps/*/app.yaml"):
            self.assertIn(folder.parent.name, out)
        self.assertNotIn("warning", err)

    def test_list_filters(self):
        _, out, _ = self.run_cli("list", "pdf")
        self.assertEqual(sorted(line.split()[0] for line in out.splitlines()),
                         ["pdf_compressor", "pdf_concatenator", "pdf_sanitizer"])
        _, out, _ = self.run_cli("list", "--installed")
        self.assertIn("No apps match", out)

    def test_info(self):
        code, out, _ = self.run_cli("info", "pdf_sanitizer")
        self.assertEqual(code, 0)
        self.assertIn("automatall-pdf-sanitizer", out)
        self.assertIn("command: pdf-sanitizer", out)
        self.assertIn("installed: no", out)
        self.assertIn("poppler", out)

    def test_info_accepts_display_name_and_command(self):
        for name in ("Symlink Creator", "symlink-creator"):
            code, out, _ = self.run_cli("info", name)
            self.assertEqual(code, 0)
            self.assertIn("(symlink_creator)", out)

    def test_unknown_app_is_an_error(self):
        code, _, err = self.run_cli("info", "no_such_app")
        self.assertEqual(code, 1)
        self.assertIn("unknown app", err)

    def test_check_reports_missing_dependencies(self):
        # Pretend nothing is installed on this machine
        with mock.patch("micro_apps.sysdeps.SystemDependency.is_satisfied", return_value=False), \
                mock.patch("micro_apps.manager.detect_package_manager", return_value="apt"):
            code, out, _ = self.run_cli("check", "pdf_compressor")
        self.assertEqual(code, 1)
        self.assertIn("✗ ghostscript", out)
        self.assertIn("sudo apt-get install -y", out)

    def test_check_passes_without_system_dependencies(self):
        code, out, _ = self.run_cli("check", "infinite_snake")
        self.assertEqual(code, 0)
        self.assertIn("all system dependencies are present", out)

    def test_update_check_with_nothing_installed(self):
        code, out, _ = self.run_cli("update", "--check")
        self.assertEqual(code, 0)
        self.assertIn("up to date", out)


if __name__ == "__main__":
    unittest.main()
