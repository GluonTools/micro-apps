"""The catalog: which apps exist and where their sources are.

A catalog source is a folder laid out like this repository: apps/<id>/ folders
(each with app.yaml and pyproject.toml) and an optional catalog.yaml listing
apps that live in other git repositories. The source is either a local folder
(a checkout you work in) or a git URL, cloned into the cache.
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import yaml

from . import paths
from .sysdeps import DependencyError, SystemDependency, load_presets, resolve

DEFAULT_CATALOG = "https://github.com/agussomacal/Automatall.git"

Log = Callable[[str], None]


class CatalogError(RuntimeError):
    pass


def _run_git(args: list[str], log: Log) -> None:
    log("$ git " + " ".join(args))
    result = subprocess.run(["git", *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise CatalogError(f"git {' '.join(args)} failed:\n{result.stderr.strip()}")


@dataclass(frozen=True)
class Source:
    """A local folder, or a git URL with an optional ref (branch, tag or commit)."""

    location: str
    ref: str | None = None

    @classmethod
    def parse(cls, text: str) -> "Source":
        """`/some/folder`, `https://host/repo.git` or `https://host/repo.git#branch`."""
        location, _, ref = text.partition("#")
        if not _looks_remote(location):
            location = str(Path(location).expanduser().resolve())
        return cls(location, ref or None)

    def __str__(self) -> str:
        return f"{self.location}#{self.ref}" if self.ref else self.location

    @property
    def is_remote(self) -> bool:
        return _looks_remote(self.location)

    def cache_path(self) -> Path:
        slug = re.sub(r"[^A-Za-z0-9]+", "-", self.location).strip("-")[-60:]
        digest = hashlib.sha1(str(self).encode()).hexdigest()[:8]
        return paths.cache_dir() / "sources" / f"{slug}-{digest}"

    def checkout(self, refresh: bool = False, log: Log = print) -> Path:
        """Local folder holding the source; remote ones are cloned or updated first."""
        if not self.is_remote:
            root = Path(self.location)
            if not root.is_dir():
                raise CatalogError(f"catalog folder not found: {root}")
            return root
        target = self.cache_path()
        if not (target / ".git").is_dir():
            target.parent.mkdir(parents=True, exist_ok=True)
            branch = ["--branch", self.ref] if self.ref else []
            _run_git(["clone", "--depth", "1", *branch, self.location, str(target)], log)
        elif refresh:
            _run_git(["-C", str(target), "fetch", "--depth", "1", "origin", self.ref or "HEAD"], log)
            _run_git(["-C", str(target), "reset", "--hard", "--quiet", "FETCH_HEAD"], log)
        return target


def _looks_remote(location: str) -> bool:
    return bool(re.match(r"^(https?|ssh|git|file)://", location)) or bool(re.match(r"^[\w.-]+@[\w.-]+:", location))


@dataclass
class App:
    id: str
    name: str
    description: str
    category: str
    tags: list[str]
    path: Path
    package: str
    version: str
    command: str | None
    source: Source
    system_dependencies: list[SystemDependency] = field(default_factory=list)
    python: str | None = None
    icon: str | None = None
    enabled: bool = True

    @property
    def icon_file(self) -> Path | None:
        """The icon as a file in the app folder, if `icon` names one."""
        if self.icon and (self.path / self.icon).is_file():
            return self.path / self.icon
        return None

    def revision(self) -> str | None:
        """Git tree id of the app folder: changes exactly when its committed files change."""
        try:
            top = subprocess.run(["git", "-C", str(self.path), "rev-parse", "--show-toplevel"],
                                 capture_output=True, text=True, check=True).stdout.strip()
            rel = os.path.relpath(self.path.resolve(), Path(top).resolve())
            spec = "HEAD:" if rel == "." else f"HEAD:{Path(rel).as_posix()}"
            return subprocess.run(["git", "-C", top, "rev-parse", spec],
                                  capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return None


def load_app(folder: Path, source: Source, presets: dict, app_id: str | None = None) -> App:
    meta_file, pyproject_file = folder / "app.yaml", folder / "pyproject.toml"
    if not meta_file.is_file():
        raise CatalogError(f"{folder}: no app.yaml")
    if not pyproject_file.is_file():
        raise CatalogError(f"{folder}: no pyproject.toml")
    meta = yaml.safe_load(meta_file.read_text()) or {}
    project = tomllib.loads(pyproject_file.read_text()).get("project", {})
    if "name" not in project:
        raise CatalogError(f"{pyproject_file}: no [project] name")
    scripts = {**project.get("gui-scripts", {}), **project.get("scripts", {})}
    try:
        deps = resolve(meta.get("system_dependencies") or [], presets)
    except DependencyError as e:
        raise CatalogError(f"{meta_file}: {e}") from None
    app_id = app_id or meta.get("id") or folder.resolve().name
    return App(
        id=app_id,
        name=str(meta.get("name") or app_id),
        description=str(meta.get("description") or project.get("description") or ""),
        category=str(meta.get("category") or "other"),
        tags=[str(t) for t in meta.get("tags") or []],
        path=folder.resolve(),
        package=project["name"],
        version=str(project.get("version", "?")),
        command=meta.get("command") or next(iter(scripts), None),
        source=source,
        system_dependencies=deps,
        python=str(meta["python"]) if meta.get("python") else None,
        icon=meta.get("icon"),
        enabled=bool(meta.get("enabled", True)),
    )


@dataclass
class Catalog:
    source: Source
    root: Path
    apps: dict[str, App]
    errors: list[str]

    @classmethod
    def load(cls, source: Source, refresh: bool = False, log: Log = print) -> "Catalog":
        root = source.checkout(refresh, log)
        presets = load_presets()
        apps: dict[str, App] = {}
        errors: list[str] = []

        def add(load: Callable[[], App]) -> None:
            try:
                app = load()
            except CatalogError as e:
                errors.append(str(e))
                return
            if app.id in apps:
                errors.append(f"duplicate app id {app.id!r} in {app.path}; keeping {apps[app.id].path}")
            elif app.enabled:
                apps[app.id] = app

        for meta_file in sorted(root.glob("apps/*/app.yaml")):
            add(lambda f=meta_file: load_app(f.parent, source, presets))

        catalog_file = root / "catalog.yaml"
        external = (yaml.safe_load(catalog_file.read_text()) or {}).get("external") if catalog_file.exists() else None
        for entry in external or []:
            def load_external(entry=entry) -> App:
                if not entry.get("repo") or not entry.get("id"):
                    raise CatalogError(f"catalog.yaml: external entries need `id` and `repo`: {entry}")
                ext = Source.parse(entry["repo"]) if not entry.get("ref") else Source(entry["repo"], entry["ref"])
                ext_root = ext.checkout(refresh, log)
                return load_app(ext_root / entry.get("path", "."), ext, presets, app_id=entry["id"])
            add(load_external)

        return cls(source, root, apps, errors)

    def get(self, app_id: str) -> App:
        if app_id in self.apps:
            return self.apps[app_id]
        # Be forgiving: accept the command name or the display name too.
        for app in self.apps.values():
            if app_id in (app.command, app.name, app.package):
                return app
        raise CatalogError(f"unknown app: {app_id} (see `automatall list`)")

    def categories(self) -> list[str]:
        return sorted({app.category for app in self.apps.values()})


def default_source() -> Source:
    """AUTOMATALL_CATALOG, else config.yaml's `catalog`, else this checkout, else GitHub."""
    if os.environ.get("AUTOMATALL_CATALOG"):
        return Source.parse(os.environ["AUTOMATALL_CATALOG"])
    config = paths.config_file()
    if config.exists():
        value = (yaml.safe_load(config.read_text()) or {}).get("catalog")
        if value:
            return Source.parse(str(value))
    checkout = Path(__file__).resolve().parent.parent
    if (checkout / "catalog.yaml").is_file() and (checkout / "apps").is_dir():
        return Source(str(checkout))
    return Source(DEFAULT_CATALOG)
