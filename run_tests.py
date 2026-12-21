#!/usr/bin/env python3
"""Run every test suite, with GUI tests on private headless displays.

    uv run run_tests.py                  # unit + gui tests of the manager and every app
    uv run run_tests.py --integration    # also real installs into a throwaway sandbox (minutes)
    uv run run_tests.py manager pdf_compressor   # only these suites
    uv run run_tests.py --show           # GUI tests on your real display, to watch them
    uv run run_tests.py -v               # print every suite's output, not only failures'

Each suite runs in its own environment (the manager's, or the app's own via
`uv run --project apps/<id>`) with a private D-Bus session, and without your
DISPLAY/WAYLAND_DISPLAY unless --show is given, so nothing appears on screen.
See tests/headless.py for how each toolkit is kept off screen.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from automatall.environment import unsnap  # noqa: E402
from tests.headless import TIERS_VAR, displays, toolkit_env, toolkit_of  # noqa: E402


def suites(selected: list[str]) -> list[tuple[str, list[str], str | None]]:
    """(name, command, toolkit) for the manager and every app that has tests."""
    found = [("manager", ["uv", "run", "--quiet", "--managed-python", "python", "-m", "unittest",
                          "discover", "-s", "tests", "-t", "."], None)]
    for tests_dir in sorted(ROOT.glob("apps/*/tests")):
        app_dir = tests_dir.parent
        if not (app_dir / "app.yaml").exists():     # not an app (any more): leftovers git ignores
            continue
        meta = yaml.safe_load((app_dir / "app.yaml").read_text()) or {}
        deps = [d for d in meta.get("system_dependencies") or [] if isinstance(d, str)]
        found.append((app_dir.name, ["uv", "run", "--quiet", "--project", str(app_dir.relative_to(ROOT)),
                                     "python", "-m", "unittest", "discover", "-s",
                                     str(tests_dir.relative_to(ROOT))], toolkit_of(deps)))
    for tests_dir in sorted(ROOT.glob("apps/*/mobile/tests")):      # phone apps have their own environment
        mobile = tests_dir.parent
        if not (mobile.parent / "app.yaml").exists():
            continue
        found.append((f"{mobile.parent.name}-phone", ["uv", "run", "--quiet", "--project", str(mobile.relative_to(ROOT)),
                                                      "python", "-m", "unittest", "discover", "-s",
                                                      str(tests_dir.relative_to(ROOT))], None))
    if selected:
        unknown = set(selected) - {name for name, _, _ in found}
        if unknown:
            sys.exit(f"unknown suite(s): {', '.join(sorted(unknown))}")
        found = [s for s in found if s[0] in selected]
    return found


def summarize(output: str, returncode: int) -> tuple[str, bool]:
    ran = re.findall(r"^Ran (\d+) tests? in", output, re.M)
    skipped = sum(int(n) for n in re.findall(r"skipped=(\d+)", output))
    if returncode < 0 or returncode > 128:
        signal = -returncode if returncode < 0 else returncode - 128
        return f"CRASHED (signal {signal})", False
    if "NO TESTS RAN" in output:
        return "no tests", True
    if returncode != 0 or not ran:
        failures = re.findall(r"FAILED \(([^)]*)\)", output)
        return "FAILED" + (f" ({failures[-1]})" if failures else f" (exit {returncode})"), False
    note = f", {skipped} skipped" if skipped else ""
    return f"ok ({ran[-1]} tests{note})", True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("suites", nargs="*", help="manager and/or app ids (default: all)")
    parser.add_argument("--integration", action="store_true", help="also run the slow install tests")
    parser.add_argument("--no-gui", action="store_true", help="skip the GUI tests")
    parser.add_argument("--show", action="store_true", help="run GUI tests on your real display")
    parser.add_argument("-v", "--verbose", action="store_true", help="print every suite's output")
    args = parser.parse_args()

    unsnap()
    if not shutil.which("uv"):
        sys.exit("uv is not on PATH")
    tier_names = ["unit"] + ([] if args.no_gui else ["gui"]) + (["integration"] if args.integration else [])
    base_env = {**os.environ, TIERS_VAR: ",".join(tier_names), "PYTHONUNBUFFERED": "1"}
    bus = ["dbus-run-session", "--"] if shutil.which("dbus-run-session") else []

    with displays() if not args.show and "gui" in tier_names else _nothing() as (display_env, notes):
        base_env.update(display_env)
        if args.show:
            base_env["AUTOMATALL_TEST_SHOW"] = "1"
        print(f"Tiers: {', '.join(tier_names)}" + ("  (GUI on your display)" if args.show else ""))
        for note in notes:
            print(f"note: {note}")

        results = []
        for name, command, toolkit in suites(args.suites):
            print(f"\n== {name}", flush=True)
            started = time.monotonic()
            proc = subprocess.run(bus + command, cwd=ROOT, env=toolkit_env(toolkit, base_env),
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            status, ok = summarize(proc.stdout, proc.returncode)
            if args.verbose or not ok:
                print(proc.stdout.rstrip())
            print(f"   {status}  [{time.monotonic() - started:.0f}s]", flush=True)
            results.append((name, status, ok))

    width = max(len(n) for n, _, _ in results)
    print("\nSummary")
    for name, status, _ in results:
        print(f"  {name.ljust(width)}  {status}")
    return 0 if all(ok for _, _, ok in results) else 1


class _nothing:
    def __enter__(self):
        return {}, []

    def __exit__(self, *exc):
        return False


if __name__ == "__main__":
    sys.exit(main())
