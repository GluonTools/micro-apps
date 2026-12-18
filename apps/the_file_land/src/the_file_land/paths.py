"""Where The File Land keeps user files.

The package itself lives inside an installed environment that is replaced on every
update, so settings go to the XDG config dir and layouts/maps to the XDG data dir.
"""
import os
import shutil
from pathlib import Path

APP_ID = "the_file_land"
PACKAGE_DIR = Path(__file__).parent


def _xdg(var: str, fallback: str) -> Path:
    return Path(os.environ.get(var) or Path.home() / fallback)


CONFIG_DIR = _xdg("XDG_CONFIG_HOME", ".config") / "automatall" / APP_ID
DATA_DIR = _xdg("XDG_DATA_HOME", ".local/share") / "automatall" / APP_ID


def data_path(*parts: str) -> Path:
    """Path under the data dir; parent folders are created."""
    path = DATA_DIR.joinpath(*parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def settings_path(modality: str) -> Path:
    """User copy of a modality's settings.yaml, seeded from the packaged default."""
    path = CONFIG_DIR / f"{modality}.settings.yaml"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        default = PACKAGE_DIR / modality / "settings.yaml"
        if default.exists():
            shutil.copyfile(default, path)
    return path
