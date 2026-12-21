"""Load the real catalog without the network.

Apps listed in catalog.yaml live in their own repositories; tests must not
clone them, so each gets a local stand-in (the Hello World app) under its id.
"""
from __future__ import annotations

import contextlib
from pathlib import Path
from typing import Iterator
from unittest import mock

import yaml

from automatall.catalog import Source

REPO = Path(__file__).resolve().parent.parent
STAND_IN = REPO / "apps" / "hello_world"


def external_ids() -> set[str]:
    catalog = yaml.safe_load((REPO / "catalog.yaml").read_text()) or {}
    return {entry["id"] for entry in catalog.get("external") or []}


@contextlib.contextmanager
def offline_externals() -> Iterator[None]:
    real = Source.checkout

    def checkout(self, refresh=False, log=print):
        return STAND_IN if self.is_remote else real(self, refresh, log)

    with mock.patch.object(Source, "checkout", checkout):
        yield
