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


def write_entry(entry_id: str, name: str, comment: str, executable: Path | list, *,
                icon: str = "application-x-executable", category: str = "",
                keywords: list[str] | None = None, wm_class: str | None = None) -> Path | None:
    """Write the launcher; a launcher that already says the same is left as it is.

    `executable` is a program, or a command line as a list.
    """
    if not supported():
        return None
    path = entry_path(entry_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    command = executable if isinstance(executable, list) else [executable]
    lines = [
        "[Desktop Entry]",
        "Type=Application",
        f"Name={_clean(name)}",
        f"Comment={_clean(comment)}",
        "Exec=" + " ".join(_exec_arg(Path(arg) if not isinstance(arg, Path) else arg) for arg in command),
        f"Icon={icon}",
        "Terminal=false",
        f"Categories={CATEGORIES.get(category, 'Utility;')}",
    ]
    if keywords:
        lines.append("Keywords=" + "".join(f"{_clean(k)};" for k in keywords))
    if wm_class:
        lines.append(f"StartupWMClass={wm_class}")
    lines.append(f"X-Automatall-Id={entry_id}")
    text = "\n".join(lines) + "\n"
    if _read(path) != text:
        path.write_text(text)
        _refresh_menu()
    return path


def _read(path: Path) -> str | None:
    try:
        return path.read_text()
    except (OSError, UnicodeDecodeError):
        return None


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
    if not target.is_file() or target.read_bytes() != icon_file.read_bytes():
        shutil.copyfile(icon_file, target)
    return str(target)


# Apps started from the menu have no terminal: an app that cannot start (a missing module, a broken
# dependency) would vanish without a word. This keeps what it printed and shows it when it failed.
LAUNCH_SCRIPT = r"""#!/bin/sh
# Written by Micro Apps: starts an app from the menu, and shows why when it fails.
# Usage: launch <app id> <app name> <program> [arguments...]
id="$1"; name="$2"; shift 2
logs="${XDG_STATE_HOME:-$HOME/.local/state}/automatall"
mkdir -p "$logs"
log="$logs/$id.log"
"$@" 2>"$log"
status=$?
# 1-127: the app failed; 128 and above: it was stopped by a signal (closing the session), not an error
if [ "$status" -gt 0 ] && [ "$status" -lt 128 ]; then
    if command -v zenity >/dev/null 2>&1; then
        zenity --text-info --title="$name stopped with an error" --filename="$log" \
               --width=800 --height=450 --font=monospace >/dev/null 2>&1
    elif command -v notify-send >/dev/null 2>&1; then
        notify-send "$name stopped with an error" "What it printed is in $log"
    fi
fi
exit "$status"
"""


def launch_script() -> Path:
    """The script the menu entries start apps with; written again when missing or outdated."""
    path = paths.data_dir() / "launch"
    path.parent.mkdir(parents=True, exist_ok=True)
    if _read(path) != LAUNCH_SCRIPT:
        path.write_text(LAUNCH_SCRIPT)
    if not path.stat().st_mode & 0o100:
        path.chmod(0o755)
    return path


def snapshot(entry_id: str) -> tuple:
    """The launcher and icon files of an entry as they are now, to tell whether a repair changed them."""
    icons = sorted((p.name, p.read_bytes()) for p in (paths.data_dir() / "icons").glob(f"{entry_id}.*"))
    return _read(entry_path(entry_id)), icons, _read(paths.data_dir() / "launch")


def _refresh_menu() -> None:
    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", str(paths.applications_dir())],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
