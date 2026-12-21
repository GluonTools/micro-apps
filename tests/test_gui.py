"""The manager's Tk window, driven on a headless display (gui tier; needs Xvfb or --show)."""
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from automatall.catalog import Source
from tests.offline import external_ids, offline_externals
from tests.headless import tier

REPO = Path(__file__).resolve().parent.parent

try:
    import tkinter as tk
except ImportError:
    tk = None


@tier("gui")
@unittest.skipIf(tk is None, "this Python has no Tkinter")
@unittest.skipUnless(os.environ.get("DISPLAY"), "Tk needs an X display: install Xvfb (sudo apt install xvfb)")
class TestManagerWindow(unittest.TestCase):
    def setUp(self):
        from automatall.gui import ManagerWindow

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root_dir = Path(tmp.name)
        patcher = mock.patch.dict(os.environ, {"UV_TOOL_DIR": str(root_dir / "tools"),
                                               "UV_TOOL_BIN_DIR": str(root_dir / "bin"),
                                               "XDG_DATA_HOME": str(root_dir / "data"),
                                               "XDG_CACHE_HOME": str(root_dir / "cache")})
        patcher.start()
        self.addCleanup(patcher.stop)
        offline = offline_externals()                   # apps in their own repositories: not cloned here
        offline.__enter__()
        self.addCleanup(offline.__exit__, None, None, None)

        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.window = ManagerWindow(self.root, Source(str(REPO)))
        self.wait_until(lambda: self.window.rows and not self.window.busy)

    def wait_until(self, condition, timeout=60):
        deadline = time.monotonic() + timeout
        while not condition():
            if time.monotonic() > deadline:
                self.fail("timed out waiting for the window")
            self.root.update()
            time.sleep(0.02)

    def shown(self):
        return list(self.window.tree.get_children())

    def test_lists_every_app(self):
        self.assertEqual(len(self.shown()), len(list(REPO.glob("apps/*/app.yaml"))) + len(external_ids()))
        self.assertIn("0 installed", self.window.status.cget("text"))

    def test_search_and_filters(self):
        self.window.search.set("pdf")
        self.root.update()
        self.assertEqual(sorted(self.shown()), ["pdf_compressor", "pdf_concatenator", "pdf_sanitizer"])
        self.window.search.set("")
        self.window.category.set("game")
        self.window._render()
        self.assertEqual(self.shown(), ["infinite_snake"])
        self.window.category.set("All categories")
        self.window.installed_only.set(True)
        self.window._render()
        self.assertEqual(self.shown(), [])

    def test_details_and_buttons(self):
        self.window.tree.selection_set("pdf_sanitizer")
        self.root.update()
        self.assertEqual(self.window.d_name.cget("text"), "PDF Sanitizer")
        self.assertIn("System dependencies:", self.window.d_deps.cget("text"))
        enabled = {b.cget("text"): "disabled" not in b.state()
                   for b in (self.window.b_install, self.window.b_launch, self.window.b_update, self.window.b_remove)}
        self.assertEqual(enabled, {"Install": True, "Launch": False, "Update": False, "Remove": False})

    def test_manager_update_bar(self):
        from automatall import selfupdate
        self.assertFalse(self.window.self_bar.winfo_ismapped())  # run from this checkout: nothing to update
        mine = selfupdate.SelfUpdate("0.2.0", "0.3.0", Source(str(REPO)))
        with mock.patch.object(self.window.manager, "self_update", return_value=mine), \
                mock.patch.object(self.window.manager, "update_self") as update_self, \
                mock.patch.object(selfupdate, "restart_gui") as restart, \
                mock.patch.object(self.root, "destroy") as destroy:
            self.window.reload(refresh=False)
            self.wait_until(lambda: self.window.self_bar.winfo_ismapped() and not self.window.busy)
            self.assertIn("0.2.0 → 0.3.0", self.window.self_label.cget("text"))
            self.window.self_button.invoke()
            self.wait_until(lambda: destroy.called)
            update_self.assert_called_once()
            restart.assert_called_once()

    def test_installed_app_offers_launch_and_remove(self):
        app = self.window.rows["symlink_creator"]["app"]
        self.window.rows["symlink_creator"]["installed"] = app.version
        self.window._render()
        self.window.tree.selection_set("symlink_creator")
        self.root.update()
        self.assertFalse("disabled" in self.window.b_launch.state())
        self.assertFalse("disabled" in self.window.b_remove.state())
        self.assertTrue("disabled" in self.window.b_install.state())


if __name__ == "__main__":
    unittest.main()
