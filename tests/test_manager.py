"""Tests for the automatall manager. Run: uv run python -m unittest discover -s tests"""
import os
import shutil
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from automatall import desktop, selfupdate, sysdeps
from automatall.catalog import Catalog, Source, load_app
from automatall.environment import unsnap
from automatall.manager import Manager
from tests.offline import external_ids, offline_externals

REPO = Path(__file__).resolve().parent.parent


class TempDirTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        env = {"XDG_DATA_HOME": str(self.tmp / "data"), "XDG_CONFIG_HOME": str(self.tmp / "config"),
               "XDG_CACHE_HOME": str(self.tmp / "cache")}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self._tmp.cleanup)


def write_app(folder: Path, app_yaml: str, name: str = "automatall-demo", version: str = "1.0.0") -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "app.yaml").write_text(textwrap.dedent(app_yaml))
    (folder / "pyproject.toml").write_text(textwrap.dedent(f"""\
        [project]
        name = "{name}"
        version = "{version}"
        [project.gui-scripts]
        demo = "demo.app:main"
        """))
    return folder


class TestSystemDependencies(unittest.TestCase):
    PRESETS = {
        "a": {"description": "A", "check": {"binary": "sh"}, "packages": {"apt": "pkg-a", "brew": "a"}},
        "b": {"description": "B", "check": {"binary": "definitely-not-a-binary-xyz"}, "packages": {"apt": "pkg-b"}},
        "group": ["a", "b"],
        "loop": ["loop"],
    }

    def test_groups_expand_without_duplicates(self):
        deps = sysdeps.resolve(["group", "a"], self.PRESETS)
        self.assertEqual([d.name for d in deps], ["a", "b"])

    def test_inline_definition(self):
        deps = sysdeps.resolve([{"name": "own", "check": {"binary": "sh"}}], self.PRESETS)
        self.assertEqual(deps[0].name, "own")
        self.assertTrue(deps[0].is_satisfied())

    def test_unknown_preset_cycle_and_bad_check_are_errors(self):
        for entries in (["nope"], ["loop"], [{"name": "x", "check": {"magic": "y"}}], [{"name": "x"}]):
            with self.assertRaises(sysdeps.DependencyError):
                sysdeps.resolve(entries, self.PRESETS)

    def test_checks(self):
        a, b = sysdeps.resolve(["a", "b"], self.PRESETS)
        self.assertTrue(a.is_satisfied())
        self.assertFalse(b.is_satisfied())

    def test_install_command(self):
        deps = sysdeps.resolve(["group"], self.PRESETS)
        command, uncovered = sysdeps.install_command(deps, "apt")
        self.assertEqual(command, ["sudo", "apt-get", "install", "-y", "pkg-a", "pkg-b"])
        self.assertEqual(uncovered, [])
        command, uncovered = sysdeps.install_command(deps, "brew")
        self.assertEqual(command, ["brew", "install", "a"])
        self.assertEqual([d.name for d in uncovered], ["b"])
        self.assertEqual(sysdeps.install_command(deps, None), (None, deps))

    def test_shipped_presets_are_valid(self):
        presets = sysdeps.load_presets()
        sysdeps.resolve(list(presets), presets)


class TestUnsnap(unittest.TestCase):
    def test_restores_and_removes_snap_values(self):
        env = {
            "SNAP": "/snap/codium/1", "SNAP_USER_DATA": "/home/u/snap/codium/1", "SNAP_REAL_HOME": "/home/u",
            "HOME": "/home/u/snap/codium/1", "XDG_DATA_HOME": "/home/u/snap/codium/1/.local/share",
            "XDG_DATA_DIRS": "/snap/codium/1/usr/share:/usr/share", "XDG_DATA_DIRS_VSCODE_SNAP_ORIG": "/usr/share",
            "GTK_PATH": "/snap/codium/1/usr/lib/gtk-3.0", "PATH": "/usr/bin:/snap/bin", "LANG": "C.UTF-8",
        }
        unsnap(env)
        self.assertEqual(env, {"HOME": "/home/u", "XDG_DATA_DIRS": "/usr/share",
                               "PATH": "/usr/bin:/snap/bin", "LANG": "C.UTF-8"})

    def test_no_snap_no_change(self):
        env = {"HOME": "/home/u", "GTK_PATH": "/x"}
        self.assertEqual(unsnap(env), [])
        self.assertEqual(env, {"HOME": "/home/u", "GTK_PATH": "/x"})


class TestSource(TempDirTestCase):
    def test_parse(self):
        self.assertEqual(Source.parse("https://h/r.git#dev"), Source("https://h/r.git", "dev"))
        self.assertTrue(Source.parse("git@github.com:me/r.git").is_remote)
        local = Source.parse(".")
        self.assertFalse(local.is_remote)
        self.assertTrue(Path(local.location).is_absolute())

    def test_a_repository_cloned_while_empty_is_cloned_again(self):
        bare = self.tmp / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
        source = Source(f"file://{bare}")
        self.assertEqual([p.name for p in source.checkout(log=lambda _: None).iterdir()], [".git"])
        work = self.tmp / "work"
        subprocess.run(["git", "clone", "-q", str(bare), str(work)], check=True, capture_output=True)
        (work / "app.yaml").write_text("name: x\n")
        git = ["git", "-C", str(work), "-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run([*git, "add", "."], check=True)
        subprocess.run([*git, "commit", "-qm", "first"], check=True)
        subprocess.run([*git, "push", "-q", "origin", "HEAD:main"], check=True, capture_output=True)
        self.assertTrue((source.checkout(log=lambda _: None) / "app.yaml").is_file())


class TestRepositoryCatalog(unittest.TestCase):
    """The real apps/ folder: every app must load and be installable."""

    def test_every_app_loads(self):
        with offline_externals():                       # apps in their own repositories: not cloned here
            catalog = Catalog.load(Source(str(REPO)), log=lambda _: None)
        self.assertEqual(catalog.errors, [])
        folders = {p.parent.name for p in REPO.glob("apps/*/app.yaml")}
        self.assertEqual(set(catalog.apps), folders | external_ids())
        for app in catalog.apps.values():
            with self.subTest(app=app.id):
                self.assertTrue(app.package.startswith("automatall-"), app.package)
                self.assertTrue(app.command, "pyproject.toml declares no script")
                if app.id not in external_ids():          # their own repositories test their layout
                    self.assertTrue((app.path / "src" / app.id / "app.py").is_file())


class TestCatalog(TempDirTestCase):
    def test_external_app_from_git(self):
        external = write_app(self.tmp / "ext", "name: Ext\ndescription: from elsewhere\n", name="ext-tool")
        for cmd in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
            subprocess.run(["git", "-C", str(external), *cmd], check=True)
        root = self.tmp / "catalog"
        write_app(root / "apps" / "demo", "name: Demo\ncategory: tools\nsystem_dependencies: [gtk3]\n")
        (root / "catalog.yaml").write_text(f"external:\n  - id: ext\n    repo: file://{external}\n")

        catalog = Catalog.load(Source(str(root)), log=lambda _: None)
        self.assertEqual(catalog.errors, [])
        self.assertEqual(sorted(catalog.apps), ["demo", "ext"])
        self.assertEqual(catalog.apps["ext"].package, "ext-tool")
        self.assertTrue(catalog.apps["ext"].source.is_remote)
        self.assertIsNotNone(catalog.apps["ext"].revision())
        self.assertEqual([d.name for d in catalog.apps["demo"].system_dependencies], ["gtk3"])
        self.assertIs(catalog.get("demo"), catalog.get("Demo"))  # display name works too

    def test_broken_app_is_reported_not_fatal(self):
        root = self.tmp / "catalog"
        write_app(root / "apps" / "good", "name: Good\n")
        write_app(root / "apps" / "bad", "name: Bad\nsystem_dependencies: [no-such-preset]\n")
        catalog = Catalog.load(Source(str(root)), log=lambda _: None)
        self.assertEqual(list(catalog.apps), ["good"])
        self.assertEqual(len(catalog.errors), 1)
        self.assertIn("no-such-preset", catalog.errors[0])


class TestDesktopEntry(TempDirTestCase):
    def test_write_and_remove(self):
        if not desktop.supported():
            self.skipTest("desktop entries are Linux-only")
        path = desktop.write_entry("demo", "Demo App", "Does\nthings", Path("/opt/my apps/demo"),
                                   category="files", keywords=["a", "b"])
        text = path.read_text()
        self.assertIn('Exec="/opt/my apps/demo"', text)
        self.assertIn("Comment=Does things", text)
        self.assertIn("Categories=Utility;FileTools;", text)
        self.assertIn("Keywords=a;b;", text)
        desktop.remove_entry("demo")
        self.assertFalse(path.exists())

    def test_command_lines_and_unchanged_entries(self):
        if not desktop.supported():
            self.skipTest("desktop entries are Linux-only")
        with mock.patch.object(desktop, "_refresh_menu") as refresh:
            path = desktop.write_entry("demo", "Demo", "", ["/usr/bin/uv", "run", "/my code/main.py"])
            self.assertIn('Exec=/usr/bin/uv run "/my code/main.py"', path.read_text())
            desktop.write_entry("demo", "Demo", "", ["/usr/bin/uv", "run", "/my code/main.py"])
            self.assertEqual(refresh.call_count, 1)            # the same entry again: nothing written

    def test_the_launch_script_shows_why_an_app_failed(self):
        if not desktop.supported():
            self.skipTest("desktop entries are Linux-only")
        script = desktop.launch_script()
        fake_bin = self.tmp / "fake-bin"                      # a zenity that only writes down what it was asked
        fake_bin.mkdir()
        (fake_bin / "zenity").write_text('#!/bin/sh\necho "$@" > "$SHOWN"\n')
        (fake_bin / "zenity").chmod(0o755)
        env = dict(os.environ, PATH=f"{fake_bin}:/usr/bin:/bin", XDG_STATE_HOME=str(self.tmp / "state"),
                   SHOWN=str(self.tmp / "shown"))
        failing = subprocess.run([str(script), "demo", "Demo App", "sh", "-c", "echo No module named x >&2; exit 1"],
                                 env=env)
        self.assertEqual(failing.returncode, 1)
        log = self.tmp / "state" / "automatall" / "demo.log"
        self.assertEqual(log.read_text(), "No module named x\n")
        shown = (self.tmp / "shown").read_text()
        self.assertIn("Demo App stopped with an error", shown)
        self.assertIn(str(log), shown)
        (self.tmp / "shown").unlink()
        for fine in ("exit 0", "kill -TERM $$"):            # closed normally, or stopped with the session
            subprocess.run([str(script), "demo", "Demo App", "sh", "-c", fine], env=env)
        self.assertFalse((self.tmp / "shown").exists())


class TestManager(TempDirTestCase):
    def make_manager(self, uv_list: str) -> Manager:
        manager = Manager(Source(str(self.tmp)), log=lambda _: None)
        manager._uv_output = lambda *args: uv_list if args == ("tool", "list") else str(self.tmp / "bin")
        return manager

    def test_installed_tools_parsing(self):
        manager = self.make_manager("automatall-demo v1.2.0\n- demo\nruff v0.5.0 [required: ruff]\n- ruff\n")
        self.assertEqual(manager.installed_tools(), {"automatall-demo": "1.2.0", "ruff": "0.5.0"})

    def test_revision_of_uncommitted_files(self):
        """An app not committed yet (or with local changes) is not 'outdated' forever."""
        import subprocess
        from automatall.catalog import Catalog, Source
        root = Path(self.tmp) / "repo"
        app_dir = root / "apps" / "fresh"
        (app_dir / "src" / "fresh").mkdir(parents=True)
        (app_dir / "app.yaml").write_text("name: Fresh\n")
        (app_dir / "pyproject.toml").write_text('[project]\nname = "automatall-fresh"\nversion = "0.1"\n')
        (app_dir / "src" / "fresh" / "app.py").write_text("def main(): pass\n")
        (root / ".gitignore").write_text(".venv/\n")
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        app = Catalog.load(Source(str(root)), log=lambda _: None).apps["fresh"]
        first = app.revision()
        self.assertTrue(first.startswith("files:"))
        self.assertEqual(app.revision(), first)                       # stable
        (app_dir / ".venv").mkdir()
        (app_dir / ".venv" / "junk").write_text("x")
        self.assertEqual(app.revision(), first)                       # ignored files do not count
        (app_dir / "src" / "fresh" / "app.py").write_text("def main(): return 1\n")
        self.assertNotEqual(app.revision(), first)                    # a change does
        git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run(git + ["add", "-A"], check=True)
        subprocess.run(git + ["commit", "-qm", "add"], check=True)
        committed = app.revision()
        self.assertFalse(committed.startswith("files:"))              # committed: git's tree id
        tree = subprocess.run(git + ["rev-parse", "HEAD:apps/fresh"], capture_output=True, text=True).stdout.strip()
        self.assertEqual(committed, tree)

    def test_outdated_compares_version_and_revision(self):
        app = load_app(write_app(self.tmp / "apps" / "demo", "name: Demo\n", version="1.0.0"),
                       Source(str(self.tmp)), {})
        manager = self.make_manager("automatall-demo v1.0.0\n- demo\n")
        manager._catalog = Catalog(manager.source, self.tmp, {"demo": app}, [])
        manager._save_state({"demo": {"revision": "abc"}})

        with mock.patch.object(type(app), "revision", return_value="abc"):
            self.assertEqual(manager.outdated(), [])
        with mock.patch.object(type(app), "revision", return_value="def"):
            self.assertEqual([a.id for a in manager.outdated()], ["demo"])
        manager._save_state({"demo": {"revision": "abc", "editable": True}})
        with mock.patch.object(type(app), "revision", return_value="def"):
            self.assertEqual(manager.outdated(), [])  # editable installs track the working tree


class TestLauncherRepair(TempDirTestCase):
    """Menu entries and icons put back when the manager starts (new machine, cleared ~/.local/share)."""

    def setUp(self):
        super().setUp()
        if not desktop.supported():
            self.skipTest("desktop entries are Linux-only")
        patcher = mock.patch.object(desktop, "_refresh_menu")
        patcher.start()
        self.addCleanup(patcher.stop)
        folder = write_app(self.tmp / "apps" / "demo", "name: Demo\nicon: icon.svg\n")
        (folder / "icon.svg").write_text("<svg/>")
        self.app = load_app(folder, Source(str(self.tmp)), {})
        (self.tmp / "bin").mkdir()
        (self.tmp / "bin" / "demo").write_text("#!/bin/sh\n")
        self.manager = Manager(Source(str(self.tmp)), log=lambda _: None)
        self.manager._uv_output = lambda *args: str(self.tmp / "bin")
        self.manager._catalog = Catalog(self.manager.source, self.tmp, {"demo": self.app}, [])

    def repair(self, installed=True):
        return [a.id for a in self.manager.repair_launchers({"automatall-demo": "1.0.0"} if installed else {})]

    def test_missing_or_outdated_entries_are_put_back(self):
        entry = desktop.entry_path("demo")
        self.assertEqual(self.repair(), ["demo"])                       # a new machine
        self.assertIn(f"Exec={desktop.launch_script()} demo ", entry.read_text())     # started through the script
        self.assertIn(f" {self.tmp / 'bin' / 'demo'}\n", entry.read_text())
        icon = Path(next(l for l in entry.read_text().splitlines() if l.startswith("Icon=")).split("=", 1)[1])
        self.assertEqual(icon.read_text(), "<svg/>")
        self.assertEqual(self.repair(), [])                             # all there: nothing to do
        entry.unlink()
        self.assertEqual(self.repair(), ["demo"])
        icon.unlink()
        self.assertEqual(self.repair(), ["demo"])
        (self.app.path / "icon.svg").write_text("<svg>new</svg>")       # the catalog brought a new icon
        self.assertEqual(self.repair(), ["demo"])
        self.assertEqual(icon.read_text(), "<svg>new</svg>")

    def test_apps_not_installed_get_no_entry(self):
        self.assertEqual(self.repair(installed=False), [])
        (self.tmp / "bin" / "demo").unlink()                            # uv lists it, but its command is gone
        self.assertEqual(self.repair(), [])
        self.assertFalse(desktop.entry_path("demo").exists())


class TestSelfUpdate(TempDirTestCase):
    """The manager noticing a newer copy of itself in the catalog, and its menu entry."""

    def make_catalog(self, version: str = "0.2.0") -> Path:
        root = self.tmp / "catalog"
        (root / "automatall").mkdir(parents=True)
        (root / "pyproject.toml").write_text(f'[project]\nname = "automatall"\nversion = "{version}"\n')
        (root / "automatall" / "__init__.py").write_text("x = 1\n")
        (root / "automatall" / "icon.svg").write_text("<svg/>")
        return root

    def install_copy(self, root: Path) -> Path:
        installed = self.tmp / "venv" / "lib" / "python3.13" / "site-packages" / "automatall"
        shutil.copytree(root / "automatall", installed)
        (installed / "__pycache__").mkdir(exist_ok=True)
        (installed / "__pycache__" / "x.cpython-313.pyc").write_bytes(b"compiled")
        return installed

    def test_same_files_and_version_is_up_to_date(self):
        root = self.make_catalog()
        installed = self.install_copy(root)
        self.assertIsNone(selfupdate.check(Source(str(root)), root, installed, "0.2.0"))

    def test_changed_files_or_version_is_an_update(self):
        root = self.make_catalog()
        installed = self.install_copy(root)
        (root / "automatall" / "__init__.py").write_text("x = 2\n")
        mine = selfupdate.check(Source(str(root)), root, installed, "0.2.0")
        self.assertEqual(mine.change, "changed")
        self.assertEqual(selfupdate.check(Source(str(root)), root, installed, "0.1.0").change, "0.1.0 → 0.2.0")
        self.assertIsNone(selfupdate.check(Source(str(root)), root, installed, "0.10.0"))  # an older catalog

    def test_git_ignored_files_do_not_count(self):
        root = self.make_catalog()
        installed = self.install_copy(root)
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        (root / ".gitignore").write_text("scratch.txt\n")
        (root / "automatall" / "scratch.txt").write_text("not shipped")
        self.assertIsNone(selfupdate.check(Source(str(root)), root, installed, "0.2.0"))

    def test_no_update_from_a_checkout_or_a_catalog_without_the_manager(self):
        root = self.make_catalog()
        self.assertIsNone(selfupdate.check(Source(str(root)), root, root / "automatall", "0.1.0"))
        installed = self.install_copy(root)
        (root / "pyproject.toml").write_text('[project]\nname = "something-else"\nversion = "9"\n')
        self.assertIsNone(selfupdate.check(Source(str(root)), root, installed, "0.1.0"))

    def test_this_repository_matches_an_installed_copy_of_itself(self):
        installed = self.install_copy(REPO)
        import automatall
        self.assertIsNone(selfupdate.check(Source(str(REPO)), REPO, installed, automatall.__version__))
        self.assertIsNone(selfupdate.check(Source(str(REPO)), REPO))  # run from this checkout

    def test_install_spec(self):
        self.assertEqual(selfupdate.install_spec(Source("https://github.com/o/r.git", "dev")),
                         "git+https://github.com/o/r.git@dev")
        self.assertEqual(selfupdate.install_spec(Source("git@github.com:o/r.git")),
                         "git+ssh://git@github.com/o/r.git")
        self.assertEqual(selfupdate.install_spec(Source("/home/me/Automatall")), "/home/me/Automatall")
        self.assertEqual(selfupdate.update_command("uv", Source("/x")),
                         ["uv", "tool", "install", "--managed-python", "--reinstall", "/x"])

    def test_menu_entry_from_a_checkout(self):
        checkout = self.tmp / "Automatall"
        (checkout / "automatall").mkdir(parents=True)
        (checkout / "main.py").write_text("")
        venv_bin, tools_bin, uv_bin = checkout / ".venv" / "bin", self.tmp / "tools", self.tmp / "uv"
        for folder, name in ((venv_bin, "automatall-gui"), (uv_bin, "uv")):
            folder.mkdir(parents=True)
            (folder / name).write_text("#!/bin/sh\n")
            (folder / name).chmod(0o755)
        path = os.pathsep.join(map(str, (venv_bin, tools_bin, uv_bin)))
        with mock.patch.dict(os.environ, {"PATH": path}):
            # not installed: the checkout through uv (not its .venv, which `uv sync` may replace)
            self.assertEqual(selfupdate.manager_command(checkout / "automatall"),
                             [str(uv_bin / "uv"), "run", "--project", str(checkout), str(checkout / "main.py")])
            tools_bin.mkdir()
            (tools_bin / "automatall-gui").write_text("#!/bin/sh\n")
            (tools_bin / "automatall-gui").chmod(0o755)
            self.assertEqual(selfupdate.manager_command(checkout / "automatall"),   # installed: that copy
                             [str(tools_bin / "automatall-gui")])

    def test_menu_entry_is_added_once_and_stays_removed(self):
        if not desktop.supported():
            self.skipTest("desktop entries are Linux-only")
        with mock.patch.object(selfupdate, "installed_copy", return_value=True), \
                mock.patch.object(selfupdate.shutil, "which", return_value="/opt/bin/automatall-gui"), \
                mock.patch.object(desktop, "_refresh_menu"):
            entry = selfupdate.ensure_menu_entry()
            text = entry.read_text()
            self.assertIn("Exec=/opt/bin/automatall-gui", text)
            self.assertIn("StartupWMClass=Automatall", text)
            icon = Path(next(l for l in text.splitlines() if l.startswith("Icon=")).split("=", 1)[1])
            self.assertEqual(icon.read_bytes(), selfupdate.ICON.read_bytes())
            selfupdate.remove_menu_entry()
            self.assertIsNone(selfupdate.ensure_menu_entry())
            self.assertFalse(entry.exists())
            self.assertTrue(selfupdate.write_menu_entry().exists())  # `automatall menu-entry` adds it back


if __name__ == "__main__":
    unittest.main()
