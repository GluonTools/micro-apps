"""System dependencies: what an app needs from the OS package manager.

Checked before installing an app, since a missing one usually shows up as an
obscure build error (PyGObject) or a crash at start-up (a missing typelib).
"""
from __future__ import annotations

import ctypes.util
import glob
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import yaml

PRESETS_FILE = Path(__file__).with_name("system_deps.yaml")

# Command prefix for each supported package manager, in detection order.
PACKAGE_MANAGERS: dict[str, list[str]] = {
    "apt": ["sudo", "apt-get", "install", "-y"],
    "dnf": ["sudo", "dnf", "install", "-y"],
    "pacman": ["sudo", "pacman", "-S", "--needed", "--noconfirm"],
    "brew": ["brew", "install"],
}
_MANAGER_BINARIES = {"apt": "apt-get", "dnf": "dnf", "pacman": "pacman", "brew": "brew"}

_TYPELIB_DIRS = [
    "/usr/lib/girepository-1.0",
    "/usr/lib/*/girepository-1.0",
    "/usr/lib64/girepository-1.0",
    "/usr/local/lib/girepository-1.0",
    "/usr/local/lib/*/girepository-1.0",
    "/opt/homebrew/lib/girepository-1.0",
]


class DependencyError(ValueError):
    """An app.yaml names an unknown preset or defines a dependency badly."""


@dataclass
class SystemDependency:
    name: str
    description: str = ""
    check: dict[str, str] = field(default_factory=dict)
    packages: dict[str, str] = field(default_factory=dict)
    optional: bool = False

    def is_satisfied(self) -> bool:
        return all(_CHECKS[kind](value) for kind, value in self.check.items())

    def package_for(self, manager: str | None) -> str | None:
        return self.packages.get(manager) if manager else None


def _has_binary(name: str) -> bool:
    return shutil.which(name) is not None


def _has_pkg_config(module: str) -> bool:
    if not shutil.which("pkg-config"):
        return False
    return subprocess.run(["pkg-config", "--exists", module]).returncode == 0


def _has_typelib(name: str) -> bool:
    filename = f"{name}.typelib"
    dirs = [d for d in os.environ.get("GI_TYPELIB_PATH", "").split(os.pathsep) if d]
    for pattern in _TYPELIB_DIRS:
        dirs.extend(glob.glob(pattern))
    return any((Path(d) / filename).exists() for d in dirs)


def _has_library(name: str) -> bool:
    return ctypes.util.find_library(name) is not None


_CHECKS = {
    "binary": _has_binary,
    "pkg_config": _has_pkg_config,
    "typelib": _has_typelib,
    "library": _has_library,
}


def load_presets(path: Path = PRESETS_FILE) -> dict:
    return yaml.safe_load(path.read_text()) or {}


def _from_dict(name: str, data: dict) -> SystemDependency:
    check = data.get("check") or {}
    unknown = set(check) - set(_CHECKS)
    if unknown:
        raise DependencyError(f"{name}: unknown check {', '.join(sorted(unknown))}")
    if not check:
        raise DependencyError(f"{name}: no check given")
    return SystemDependency(
        name=name,
        description=data.get("description", name),
        check={k: str(v) for k, v in check.items()},
        packages={k: str(v) for k, v in (data.get("packages") or {}).items()},
        optional=bool(data.get("optional", False)),
    )


def resolve(entries: list, presets: dict) -> list[SystemDependency]:
    """Expand preset names, preset groups and inline definitions, without duplicates."""
    resolved: dict[str, SystemDependency] = {}

    def add(entry, trail=()):
        if isinstance(entry, str):
            if entry in trail:
                raise DependencyError(f"preset cycle: {' -> '.join(trail + (entry,))}")
            if entry not in presets:
                raise DependencyError(f"unknown system dependency preset: {entry}")
            preset = presets[entry]
            if isinstance(preset, list):
                for item in preset:
                    add(item, trail + (entry,))
            else:
                resolved.setdefault(entry, _from_dict(entry, preset))
        elif isinstance(entry, dict) and "name" in entry:
            resolved.setdefault(entry["name"], _from_dict(entry["name"], entry))
        else:
            raise DependencyError(f"bad system dependency entry: {entry!r}")

    for entry in entries or []:
        add(entry)
    return list(resolved.values())


def detect_package_manager() -> str | None:
    for manager, binary in _MANAGER_BINARIES.items():
        if shutil.which(binary):
            return manager
    return None


def install_command(deps: list[SystemDependency], manager: str | None) -> tuple[list[str] | None, list[SystemDependency]]:
    """Command that installs `deps`, and the deps it cannot cover on this system."""
    if manager is None:
        return None, list(deps)
    packages, uncovered = [], []
    for dep in deps:
        package = dep.package_for(manager)
        if package:
            if package not in packages:
                packages.append(package)
        else:
            uncovered.append(dep)
    command = PACKAGE_MANAGERS[manager] + packages if packages else None
    return command, uncovered
