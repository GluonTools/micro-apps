"""Install, update, remove and launch apps. Shared by the CLI and the GUI.

Each app is installed with `uv tool install` into an environment of its own,
so apps never share (or fight over) Python dependencies.
"""
from __future__ import annotations

import json
import shlex
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from . import desktop, paths, selfupdate
from .catalog import App, Catalog, Log, Source
from .sysdeps import SystemDependency, detect_package_manager, install_command


class ManagerError(RuntimeError):
    pass


@dataclass
class MissingDependencies:
    required: list[SystemDependency]
    optional: list[SystemDependency]
    command: list[str] | None          # installs every missing dep it can
    uncovered: list[SystemDependency]  # no package known for this system

    def __bool__(self) -> bool:
        return bool(self.required or self.optional)


class Manager:
    def __init__(self, source: Source, log: Log = print):
        self.source = source
        self.log = log
        self._catalog: Catalog | None = None

    # ----- catalog -----

    @property
    def catalog(self) -> Catalog:
        if self._catalog is None:
            self._catalog = Catalog.load(self.source, log=self.log)
        return self._catalog

    def reload(self, refresh: bool = True) -> Catalog:
        self._catalog = Catalog.load(self.source, refresh=refresh, log=self.log)
        return self._catalog

    # ----- running commands -----

    def run(self, cmd: list[str]) -> int:
        """Run a command, streaming its output to the log."""
        self.log("$ " + shlex.join(cmd))
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL, text=True, bufsize=1)
        except FileNotFoundError:
            self.log(f"command not found: {cmd[0]}")
            return 127
        assert proc.stdout is not None
        for line in proc.stdout:
            self.log(line.rstrip("\n"))
        return proc.wait()

    def _uv(self) -> str:
        uv = shutil.which("uv")
        if not uv:
            raise ManagerError("uv is not on PATH; install it from https://docs.astral.sh/uv/")
        return uv

    def _uv_output(self, *args: str) -> str:
        result = subprocess.run([self._uv(), *args], capture_output=True, text=True)
        if result.returncode != 0:
            raise ManagerError(f"uv {' '.join(args)} failed:\n{result.stderr.strip()}")
        return result.stdout

    # ----- state -----

    def _load_state(self) -> dict:
        try:
            return json.loads(paths.state_file().read_text()).get("apps", {})
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _save_state(self, state: dict) -> None:
        path = paths.state_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"apps": state}, indent=2, sort_keys=True) + "\n")

    def installed_tools(self) -> dict[str, str]:
        """Package name -> version of everything `uv tool` has installed."""
        tools = {}
        for line in self._uv_output("tool", "list").splitlines():
            if line and not line.startswith(("-", " ")):
                name, _, rest = line.partition(" ")
                tools[name] = rest.split()[0].lstrip("v") if rest else "?"
        return tools

    def installed_version(self, app: App, tools: dict[str, str] | None = None) -> str | None:
        tools = self.installed_tools() if tools is None else tools
        return tools.get(app.package)

    def installed_record(self, app: App) -> dict | None:
        return self._load_state().get(app.id)

    def bin_dir(self) -> Path:
        return Path(self._uv_output("tool", "dir", "--bin").strip())

    # ----- system dependencies -----

    def missing_dependencies(self, app: App) -> MissingDependencies:
        missing = [d for d in app.system_dependencies if not d.is_satisfied()]
        required = [d for d in missing if not d.optional]
        optional = [d for d in missing if d.optional]
        command, uncovered = install_command(missing, detect_package_manager())
        return MissingDependencies(required, optional, command, uncovered)

    # ----- install / remove / update -----

    def install(self, app: App, *, editable: bool = False, reinstall: bool = False) -> None:
        if editable and app.source.is_remote:
            raise ManagerError(f"{app.id}: editable installs need a local catalog folder, not {app.source}")
        cmd = [self._uv(), "tool", "install"]
        if app.python:
            cmd += ["--python", app.python]
        if reinstall:
            cmd += ["--reinstall-package", app.package]
        if editable:
            cmd.append("--editable")
        cmd.append(str(app.path))
        if self.run(cmd) != 0:
            raise ManagerError(f"installing {app.id} failed (see the output above)")

        state = self._load_state()
        state[app.id] = {
            "package": app.package,
            "version": app.version,
            "command": app.command,
            "revision": app.revision(),
            "source": str(app.source),
            "editable": editable,
            "installed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        self._save_state(state)
        self._write_launcher(app)
        self.log(f"Installed {app.name} {app.version}")

    def _write_launcher(self, app: App, bin_dir: Path | None = None, quiet: bool = False) -> bool:
        """Write the app's menu entry and icon; True if they were missing or out of date."""
        if not (app.command and desktop.supported()):
            return False
        before = desktop.snapshot(app.id)
        icon = desktop.install_icon(app.id, app.icon_file, app.icon or "application-x-executable")
        program = (bin_dir or self.bin_dir()) / app.command
        entry = desktop.write_entry(app.id, app.name, app.description,
                                    [desktop.launch_script(), app.id, app.name, program],
                                    icon=icon, category=app.category, keywords=app.tags)
        changed = desktop.snapshot(app.id) != before
        if not quiet or changed:
            self.log(f"Added to the app menu: {entry}")
        return changed

    def repair_launchers(self, tools: dict[str, str] | None = None) -> list[App]:
        """Recreate the menu entries and icons of installed apps that are missing or out of date.

        On a new machine, after clearing ~/.local/share, or when an app's icon
        changed in the catalog: the manager puts them back when it starts.
        """
        if not desktop.supported():
            return []
        tools = self.installed_tools() if tools is None else tools
        installed = [a for a in self.catalog.apps.values() if a.command and a.package in tools]
        if not installed:
            return []
        bin_dir = self.bin_dir()
        return [app for app in installed
                if (bin_dir / app.command).exists() and self._write_launcher(app, bin_dir, quiet=True)]

    def remove(self, app: App) -> None:
        tools = self.installed_tools()
        if app.package in tools:
            if self.run([self._uv(), "tool", "uninstall", app.package]) != 0:
                raise ManagerError(f"removing {app.id} failed (see the output above)")
        else:
            self.log(f"{app.id} is not installed")
        desktop.remove_entry(app.id)
        state = self._load_state()
        if state.pop(app.id, None) is not None:
            self._save_state(state)

    def outdated(self) -> list[App]:
        """Installed apps whose catalog source changed since they were installed."""
        tools = self.installed_tools()
        state = self._load_state()
        result = []
        for app in self.catalog.apps.values():
            installed = tools.get(app.package)
            if installed is None:
                continue
            record = state.get(app.id, {})
            if record.get("editable"):
                continue  # runs straight from the working tree
            revision = app.revision()
            if installed != app.version or revision is None or revision != record.get("revision"):
                result.append(app)
        return result

    def update(self, apps: list[App] | None = None, *, force: bool = False) -> list[App]:
        """Fetch the catalog, then reinstall the given (default: all outdated) installed apps."""
        self.reload(refresh=True)
        if apps is None:
            tools = self.installed_tools()
            candidates = [a for a in self.catalog.apps.values() if a.package in tools] if force else self.outdated()
        else:
            apps = [self.catalog.get(a.id) for a in apps]  # same apps, from the refreshed catalog
            outdated = {a.id for a in self.outdated()}
            candidates = apps if force else [a for a in apps if a.id in outdated]
        for app in candidates:
            record = self.installed_record(app) or {}
            self.install(app, editable=bool(record.get("editable")), reinstall=True)
        return candidates

    # ----- the manager itself -----

    def self_update(self) -> "selfupdate.SelfUpdate | None":
        """A newer manager in the (already loaded) catalog than the one running, or None."""
        return selfupdate.check(self.source, self.catalog.root)

    def update_self(self) -> None:
        """Reinstall the manager from the catalog source; takes effect at its next start."""
        if self.run(selfupdate.update_command(self._uv(), self.source)) != 0:
            raise ManagerError("updating the manager failed (see the output above)")
        selfupdate.ensure_menu_entry()
        self.log("Updated the manager")

    # ----- launching -----

    def launch(self, app: App) -> None:
        if not app.command:
            raise ManagerError(f"{app.id} declares no command in its pyproject.toml")
        executable = self.bin_dir() / app.command
        if not executable.exists():
            raise ManagerError(f"{app.id} is not installed (no {executable})")
        subprocess.Popen([str(executable)], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.log(f"Started {app.name}")


def with_privileges(cmd: list[str], graphical: bool) -> list[str]:
    """In the GUI there is no terminal for sudo to ask in: use pkexec instead."""
    if graphical and cmd and cmd[0] == "sudo":
        if not shutil.which("pkexec"):
            raise ManagerError("pkexec is not available; run this in a terminal:\n  " + shlex.join(cmd))
        return ["pkexec", *cmd[1:]]
    return cmd
