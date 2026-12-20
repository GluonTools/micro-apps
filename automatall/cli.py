"""Command line: `automatall list | info | check | install | remove | update | run | gui | menu-entry`."""
from __future__ import annotations

import argparse
import shlex
import shutil
import subprocess
import sys

from . import __version__, desktop, selfupdate
from .catalog import App, CatalogError, Source, default_source
from .environment import unsnap
from .manager import Manager, ManagerError


def _confirm(question: str, assume_yes: bool) -> bool:
    if assume_yes:
        return True
    if not sys.stdin.isatty():
        return False
    return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")


def _print_missing(app: App, manager: Manager) -> bool:
    """Report missing system deps; True when none of the required ones are missing."""
    missing = manager.missing_dependencies(app)
    if not missing:
        print(f"{app.id}: all system dependencies are present")
        return True
    print(f"{app.id}: missing system dependencies")
    for dep in missing.required + missing.optional:
        note = " (optional)" if dep.optional else ""
        print(f"  ✗ {dep.name}: {dep.description}{note}")
    if missing.uncovered:
        print("  No package is known for this system for: " + ", ".join(d.name for d in missing.uncovered))
    if missing.command:
        print("  Install with: " + shlex.join(missing.command))
    return not missing.required


def _ensure_system_deps(app: App, manager: Manager, assume_yes: bool) -> bool:
    missing = manager.missing_dependencies(app)
    if not missing:
        return True
    _print_missing(app, manager)
    if missing.command and _confirm("Run that command now?", assume_yes):
        # Not through Manager.run: sudo needs the terminal to ask for a password.
        subprocess.call(missing.command)
    still = manager.missing_dependencies(app).required
    if still:
        print(f"Not installing {app.id}: still missing " + ", ".join(d.name for d in still), file=sys.stderr)
        return False
    return True


def cmd_list(manager: Manager, args) -> int:
    catalog = manager.catalog
    tools = manager.installed_tools()
    outdated = {a.id for a in manager.outdated()} if tools else set()
    query = (args.query or "").lower()
    rows = []
    for app in sorted(catalog.apps.values(), key=lambda a: (a.category, a.name.lower())):
        installed = tools.get(app.package)
        if args.installed and not installed:
            continue
        if args.category and app.category != args.category:
            continue
        haystack = " ".join([app.id, app.name, app.description, *app.tags]).lower()
        if query and query not in haystack:
            continue
        status = "-" if not installed else f"v{installed}" + (" (update)" if app.id in outdated else "")
        rows.append((app.id, status, app.category, app.description))
    if not rows:
        print("No apps match.")
    else:
        widths = [max(len(r[i]) for r in rows) for i in range(3)]
        for row in rows:
            line = "  ".join(col.ljust(w) for col, w in zip(row, widths)) + "  " + row[3]
            print(line[: shutil.get_terminal_size().columns] if sys.stdout.isatty() else line)
    for error in catalog.errors:
        print(f"warning: {error}", file=sys.stderr)
    return 0


def cmd_info(manager: Manager, args) -> int:
    app = manager.catalog.get(args.app)
    record = manager.installed_record(app) or {}
    installed = manager.installed_version(app)
    print(f"{app.name} ({app.id})")
    print(f"  {app.description}")
    print(f"  category: {app.category}   tags: {', '.join(app.tags) or '-'}")
    print(f"  package:  {app.package} {app.version}   command: {app.command or '-'}")
    print(f"  source:   {app.path}")
    print(f"  installed: {('v' + installed) if installed else 'no'}" + ("  (editable)" if record.get("editable") else ""))
    if app.system_dependencies:
        print("  system dependencies:")
        for dep in app.system_dependencies:
            mark = "✓" if dep.is_satisfied() else "✗"
            print(f"    {mark} {dep.name}: {dep.description}" + (" (optional)" if dep.optional else ""))
    return 0


def cmd_check(manager: Manager, args) -> int:
    apps = [manager.catalog.get(a) for a in args.apps] or list(manager.catalog.apps.values())
    ok = [_print_missing(app, manager) for app in apps]
    return 0 if all(ok) else 1


def cmd_install(manager: Manager, args) -> int:
    apps = [manager.catalog.get(a) for a in args.apps]
    failed = []
    for app in apps:
        if not args.skip_system_deps and not _ensure_system_deps(app, manager, args.yes):
            failed.append(app.id)
            continue
        try:
            manager.install(app, editable=args.editable, reinstall=args.reinstall)
        except ManagerError as e:
            print(e, file=sys.stderr)
            failed.append(app.id)
    if failed:
        print("Failed: " + ", ".join(failed), file=sys.stderr)
    return 1 if failed else 0


def cmd_remove(manager: Manager, args) -> int:
    for app_id in args.apps:
        manager.remove(manager.catalog.get(app_id))
    return 0


def cmd_update(manager: Manager, args) -> int:
    if args.check:
        manager.reload(refresh=True)
        outdated = manager.outdated()
        tools = manager.installed_tools()
        for app in outdated:
            installed = manager.installed_version(app, tools)
            change = f"{installed} -> {app.version}" if installed != app.version else "changed since installed"
            print(f"{app.id}: update available ({change})")
        mine = manager.self_update()
        if mine:
            print(f"automatall (this manager): update available ({mine.change})")
        if not outdated and not mine:
            print("Everything is up to date.")
        return 0
    apps = [manager.catalog.get(a) for a in args.apps] if args.apps else None
    updated = [a.id for a in manager.update(apps, force=args.force)]
    if apps is None and manager.self_update():   # `automatall update` with no apps named: the manager too
        manager.update_self()
        updated.append("automatall (this manager)")
    print("Updated: " + ", ".join(updated) if updated else "Everything is up to date.")
    return 0


def cmd_run(manager: Manager, args) -> int:
    manager.launch(manager.catalog.get(args.app))
    return 0


def cmd_gui(manager: Manager, args) -> int:
    from .gui import run_gui
    return run_gui(manager.source)


def cmd_menu_entry(manager: Manager, args) -> int:
    if not desktop.supported():
        print("App-menu entries are only written on Linux.", file=sys.stderr)
        return 1
    if args.remove:
        selfupdate.remove_menu_entry()
        print("Removed the manager from the app menu; it will not be added back.")
        return 0
    entry = selfupdate.write_menu_entry()
    for app in manager.repair_launchers():
        print(f"Repaired the app-menu entry of {app.name}")
    if not entry:
        print("automatall-gui is not on PATH; install the manager with `uv tool install` first.", file=sys.stderr)
        return 1
    print(f"Added to the app menu: {entry}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="automatall", description="Install and launch small personal apps.")
    parser.add_argument("--version", action="version", version=f"automatall {__version__}")
    parser.add_argument("--catalog", metavar="SOURCE",
                        help="catalog folder or git URL (URL#branch); default: AUTOMATALL_CATALOG, "
                             "~/.config/automatall/config.yaml, this checkout, then GitHub")
    parser.add_argument("--refresh", action="store_true", help="fetch the latest catalog before acting")
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    p = sub.add_parser("list", help="list the apps in the catalog")
    p.add_argument("query", nargs="?", help="filter by text in id, name, description or tags")
    p.add_argument("--installed", action="store_true", help="only installed apps")
    p.add_argument("--category")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("info", help="show an app's details and system dependencies")
    p.add_argument("app")
    p.set_defaults(func=cmd_info)

    p = sub.add_parser("check", help="check system dependencies (all apps by default)")
    p.add_argument("apps", nargs="*")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("install", help="install apps")
    p.add_argument("apps", nargs="+")
    p.add_argument("-y", "--yes", action="store_true", help="install missing system packages without asking")
    p.add_argument("-e", "--editable", action="store_true", help="run from the catalog folder (local catalogs)")
    p.add_argument("--reinstall", action="store_true", help="rebuild even if already installed")
    p.add_argument("--skip-system-deps", action="store_true", help="do not check system dependencies")
    p.set_defaults(func=cmd_install)

    p = sub.add_parser("remove", help="uninstall apps")
    p.add_argument("apps", nargs="+")
    p.set_defaults(func=cmd_remove)

    p = sub.add_parser("update", help="fetch the catalog and reinstall apps that changed")
    p.add_argument("apps", nargs="*", help="only these apps (default: all installed)")
    p.add_argument("--force", action="store_true", help="reinstall even if unchanged")
    p.add_argument("--check", action="store_true", help="only report what would be updated")
    p.set_defaults(func=cmd_update)

    p = sub.add_parser("run", help="launch an installed app")
    p.add_argument("app")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("gui", help="open the graphical manager")
    p.set_defaults(func=cmd_gui)

    p = sub.add_parser("menu-entry", help="add the graphical manager to the system app menu, and put back missing "
                                          "entries of installed apps (done for you when the manager starts)")
    p.add_argument("--remove", action="store_true", help="take it out of the menu, for good")
    p.set_defaults(func=cmd_menu_entry)
    return parser


def main(argv: list[str] | None = None) -> int:
    unsnap()
    args = build_parser().parse_args(argv)
    if args.command != "menu-entry":
        selfupdate.ensure_menu_entry()
    source = Source.parse(args.catalog) if args.catalog else default_source()
    manager = Manager(source)
    try:
        if args.refresh:
            manager.reload(refresh=True)
        return args.func(manager, args)
    except (CatalogError, ManagerError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
