"""Freedesktop launchers, so installed apps show up in the system app menu."""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from . import paths

# app.yaml category -> freedesktop main category
CATEGORIES = {
    "files": "Utility;FileTools;",
    "media": "Office;Graphics;",
    "game": "Game;",
    "science": "Science;Education;",
    "dev": "Development;",
    "tools": "Utility;",
}


def supported() -> bool:
    return sys.platform.startswith(("linux", "freebsd"))


def entry_path(entry_id: str) -> Path:
    return paths.applications_dir() / f"automatall-{entry_id}.desktop"


def _clean(text: str) -> str:
    return " ".join(str(text).split())


def _exec_arg(path: Path) -> str:
    text = str(path)
    if any(c in text for c in ' \t"\'\\$`'):
        text = '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("`", "\\`").replace("$", "\\$") + '"'
    return text


def write_entry(entry_id: str, name: str, comment: str, executable: Path, *,
                icon: str = "application-x-executable", category: str = "",
                keywords: list[str] | None = None, wm_class: str | None = None) -> Path | None:
    if not supported():
        return None
    path = entry_path(entry_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "[Desktop Entry]",
        "Type=Application",
        f"Name={_clean(name)}",
        f"Comment={_clean(comment)}",
        f"Exec={_exec_arg(executable)}",
        f"Icon={icon}",
        "Terminal=false",
        f"Categories={CATEGORIES.get(category, 'Utility;')}",
    ]
    if keywords:
        lines.append("Keywords=" + "".join(f"{_clean(k)};" for k in keywords))
    if wm_class:
        lines.append(f"StartupWMClass={wm_class}")
    lines.append(f"X-Automatall-Id={entry_id}")
    path.write_text("\n".join(lines) + "\n")
    _refresh_menu()
    return path


def remove_entry(entry_id: str) -> None:
    entry_path(entry_id).unlink(missing_ok=True)
    for icon in (paths.data_dir() / "icons").glob(f"{entry_id}.*"):
        icon.unlink()
    _refresh_menu()


def install_icon(entry_id: str, icon_file: Path | None, fallback: str) -> str:
    """Copy an app's icon file to a stable place; the app's own folder may be a cache."""
    if icon_file is None or not icon_file.is_file():
        return fallback
    target = paths.data_dir() / "icons" / f"{entry_id}{icon_file.suffix}"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(icon_file, target)
    return str(target)


def _refresh_menu() -> None:
    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", str(paths.applications_dir())],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
