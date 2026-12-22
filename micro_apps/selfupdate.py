"""The manager updating itself, and its own entry in the app menu.

The manager is installed like the apps (`uv tool install` of the catalog
repository), so it is outdated when the catalog's copy of the `micro_apps`
package differs from the copy that is running. Comparing the files themselves
works whichever way the manager was installed (git URL, local folder).
A manager run from the catalog checkout itself (`uv run`, editable installs)
is the catalog, so it is never outdated.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

from . import __version__, desktop, paths
from .catalog import Source, _files_hash, _git, _walk_files

PACKAGE = "micro-apps"      # the distribution, in pyproject.toml
MODULE = "micro_apps"       # its folder in the repository
PACKAGE_DIR = Path(__file__).resolve().parent
ICON = PACKAGE_DIR / "icon.svg"
ENTRY_ID = "manager"
WM_CLASS = "MicroApps"     # the Tk window's class, so the dock matches it to the menu entry
_ENTRY_MARKER = "menu-entry-created"


@dataclass
class SelfUpdate:
    installed: str      # version running now
    available: str      # version in the catalog
    source: Source

    @property
    def change(self) -> str:
        return f"{self.installed} → {self.available}" if self.installed != self.available else "changed"


def installed_copy(package_dir: Path = PACKAGE_DIR) -> bool:
    """True when running from an installed package, not from a source checkout."""
    return any(part in ("site-packages", "dist-packages") for part in package_dir.parts)


def _package_files(folder: Path) -> list[str]:
    try:
        listed = _git(folder, "ls-files", "--cached", "--others", "--exclude-standard", "-z", ".", strip=False)
        names = [n for n in listed.split("\0") if n]
    except (OSError, subprocess.CalledProcessError):
        names = _walk_files(folder)
    return sorted(n for n in names if (folder / n).is_file() and not n.endswith(".pyc"))


def files_hash(folder: Path) -> str:
    return _files_hash(folder, _package_files(folder))


def catalog_version(root: Path) -> str | None:
    """The manager's version in a catalog folder, or None if the catalog does not carry the manager."""
    try:
        project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    except (OSError, KeyError, tomllib.TOMLDecodeError):
        return None
    if project.get("name") != PACKAGE or not (root / MODULE / "__init__.py").is_file():
        return None
    return str(project.get("version", "?"))


def check(source: Source, root: Path, package_dir: Path = PACKAGE_DIR,
          installed_version: str = __version__) -> SelfUpdate | None:
    """An available update of the running manager from the catalog at `root`, or None."""
    if not installed_copy(package_dir):
        return None
    available = catalog_version(root)
    if available is None:
        return None
    if available != installed_version:
        newer = _version_key(available) > _version_key(installed_version)
        return SelfUpdate(installed_version, available, source) if newer else None  # never offer a downgrade
    if files_hash(root / MODULE) == _installed_hash(package_dir):
        return None
    return SelfUpdate(installed_version, available, source)


def _version_key(version: str) -> tuple:
    """Orders plain release numbers (1.2.10 > 1.2.9); anything else sorts as 0."""
    return tuple(int(part) if part.isdigit() else 0 for part in version.split("."))


def _installed_hash(package_dir: Path) -> str:
    # An installed package is not a git folder; walking it skips __pycache__.
    names = sorted(n for n in _walk_files(package_dir) if not n.endswith(".pyc"))
    return _files_hash(package_dir, names)


def install_spec(source: Source) -> str:
    """What to give `uv tool install` to install the manager from `source`."""
    if not source.is_remote:
        return source.location
    location = source.location
    if "://" not in location:                      # git@host:owner/repo.git
        user_host, _, path = location.partition(":")
        location = f"ssh://{user_host}/{path}"
    return f"git+{location}" + (f"@{source.ref}" if source.ref else "")


def update_command(uv: str, source: Source) -> list[str]:
    return [uv, "tool", "install", "--managed-python", "--reinstall", install_spec(source)]


# ----- the menu entry -----

def manager_command(package_dir: Path = PACKAGE_DIR) -> list[str] | None:
    """How the app menu starts the manager: the installed copy, else this checkout through uv."""
    checkout = None if installed_copy(package_dir) else package_dir.parent
    search = os.environ.get("PATH", "").split(os.pathsep)
    if checkout is not None:        # `uv run` puts the checkout's own .venv/bin first
        search = [d for d in search if d and not Path(d).resolve().is_relative_to(checkout.resolve())]
    executable = shutil.which("micro-apps-gui", path=os.pathsep.join(search))
    if executable:
        return [executable]
    uv = shutil.which("uv")
    if checkout is not None and uv and (checkout / "main.py").is_file():
        return [uv, "run", "--project", str(checkout), str(checkout / "main.py")]
    return None


def write_menu_entry() -> Path | None:
    command = manager_command()
    if not command or not desktop.supported():
        return None
    icon = desktop.install_icon(ENTRY_ID, ICON, "system-software-install")
    return desktop.write_entry(ENTRY_ID, "Micro Apps", "Install and launch your small apps",
                               command, icon=icon, category="tools",
                               keywords=["apps", "install", "update"], wm_class=WM_CLASS)


def remove_menu_entry() -> None:
    desktop.remove_entry(ENTRY_ID)
    _marker().parent.mkdir(parents=True, exist_ok=True)
    _marker().touch()  # removed on purpose: do not add it back


def ensure_menu_entry() -> Path | None:
    """Add the manager to the app menu the first time it runs (installed, or from a checkout with
    `uv run main.py`); refresh it afterwards (a new version may bring a new icon, the entry may be gone).
    Once removed with `micro-apps menu-entry --remove`, it stays removed."""
    if not desktop.supported():
        return None
    entry = desktop.entry_path(ENTRY_ID)
    if not entry.exists() and _marker().exists():
        return None
    try:
        path = write_menu_entry()
        if path:
            _marker().parent.mkdir(parents=True, exist_ok=True)
            _marker().touch()
        return path
    except OSError:
        return None


def _marker() -> Path:
    return paths.data_dir() / _ENTRY_MARKER


def restart_gui() -> None:
    """Start the (just updated) graphical manager in a new process."""
    executable = shutil.which("micro-apps-gui")
    cmd = [executable] if executable else [sys.executable, "-m", "micro_apps.gui"]
    subprocess.Popen(cmd, start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=os.environ.copy())
