"""Where the manager keeps its files (XDG base directories).

The folders are still called `automatall`, the project's name until December 2026: they hold
the settings and the list of installed apps, and Musiqiya and Sync Master use them too.
"""
import os
from pathlib import Path


def _xdg(var: str, fallback: str) -> Path:
    return Path(os.environ.get(var) or Path.home() / fallback)


def config_dir() -> Path:
    return _xdg("XDG_CONFIG_HOME", ".config") / "automatall"


def data_dir() -> Path:
    return _xdg("XDG_DATA_HOME", ".local/share") / "automatall"


def cache_dir() -> Path:
    return _xdg("XDG_CACHE_HOME", ".cache") / "automatall"


def applications_dir() -> Path:
    """Where per-user .desktop launchers go."""
    return _xdg("XDG_DATA_HOME", ".local/share") / "applications"


def state_file() -> Path:
    """Record of the apps this manager installed."""
    return data_dir() / "installed.json"


def config_file() -> Path:
    return config_dir() / "config.yaml"
