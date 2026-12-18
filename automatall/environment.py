"""Undo the environment a snap-packaged parent (e.g. VSCodium's terminal) leaks into us.

Snaps redirect HOME/XDG_DATA_HOME into ~/snap/<name>/ and point GTK, GIO and the
locale at the snap's own libraries. Inherited by the manager, that installs apps
where the desktop never looks and makes GTK apps crash with glibc symbol errors.
The manager itself is never a snap, so any SNAP variable is inherited noise.
"""
from __future__ import annotations

import os
from typing import MutableMapping

_ORIG_SUFFIX = "_VSCODE_SNAP_ORIG"
_KEEP = {"PATH"}


def unsnap(environ: MutableMapping[str, str] = os.environ) -> list[str]:
    """Remove snap-injected values from `environ`; returns the names changed."""
    if "SNAP" not in environ:
        return []
    snap_dirs = [environ[k] for k in ("SNAP", "SNAP_USER_DATA", "SNAP_USER_COMMON", "SNAP_DATA", "SNAP_COMMON")
                 if environ.get(k)]
    real_home = environ.get("SNAP_REAL_HOME")
    changed = []

    for name in list(environ):
        if name.endswith(_ORIG_SUFFIX) or name in _KEEP or name.startswith("SNAP"):
            continue
        value = environ[name]
        if not any(d in value for d in snap_dirs):
            continue
        original = environ.get(name + _ORIG_SUFFIX)
        if original:
            environ[name] = original
        elif name == "HOME" and real_home:
            environ[name] = real_home
        else:
            del environ[name]
        changed.append(name)

    for name in list(environ):
        if name.startswith("SNAP") or name.endswith(_ORIG_SUFFIX) or name.startswith("GIO_LAUNCHED_DESKTOP_FILE"):
            del environ[name]
            changed.append(name)
    return changed
