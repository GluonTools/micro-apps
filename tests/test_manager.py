"""Tests for the automatall manager. Run: uv run python -m unittest discover -s tests"""
import os
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from automatall import desktop, sysdeps
from automatall.catalog import Catalog, Source, load_app
from automatall.environment import unsnap
from automatall.manager import Manager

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


class TestSource(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(Source.parse("https://h/r.git#dev"), Source("https://h/r.git", "dev"))
        self.assertTrue(Source.parse("git@github.com:me/r.git").is_remote)
        local = Source.parse(".")
        self.assertFalse(local.is_remote)
        self.assertTrue(Path(local.location).is_absolute())


class TestRepositoryCatalog(unittest.TestCase):
    """The real apps/ folder: every app must load and be installable."""

    def test_every_app_loads(self):
        catalog = Catalog.load(Source(str(REPO)), log=lambda _: None)
        self.assertEqual(catalog.errors, [])
        folders = {p.parent.name for p in REPO.glob("apps/*/app.yaml")}
        self.assertEqual(set(catalog.apps), folders)
        for app in catalog.apps.values():
            with self.subTest(app=app.id):
                self.assertTrue(app.package.startswith("automatall-"), app.package)
                self.assertTrue(app.command, "pyproject.toml declares no script")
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


class TestManager(TempDirTestCase):
    def make_manager(self, uv_list: str) -> Manager:
        manager = Manager(Source(str(self.tmp)), log=lambda _: None)
        manager._uv_output = lambda *args: uv_list if args == ("tool", "list") else str(self.tmp / "bin")
        return manager

    def test_installed_tools_parsing(self):
        manager = self.make_manager("automatall-demo v1.2.0\n- demo\nruff v0.5.0 [required: ruff]\n- ruff\n")
        self.assertEqual(manager.installed_tools(), {"automatall-demo": "1.2.0", "ruff": "0.5.0"})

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


if __name__ == "__main__":
    unittest.main()
