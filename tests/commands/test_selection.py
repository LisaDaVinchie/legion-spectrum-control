"""Tests for the backend choice shared by the CLI, the web UI and the desktop app."""

import sys

import pytest

from utils.commands import selection


@pytest.mark.parametrize("choice, euid, kind", [
    ("auto", 0, "local"), ("auto", 1000, "dbus"), ("local", 1000, "local"), ("dbus", 0, "dbus"),
])
def test_resolve_backend_kind(choice, euid, kind):
    assert selection.resolve_backend_kind(choice, euid) == kind


def test_local_backend_without_root_exits_with_a_hint(monkeypatch):
    monkeypatch.setattr(selection.os, "geteuid", lambda: 1000)
    with pytest.raises(SystemExit, match="--backend dbus"):
        selection.create_backend("local")


def test_dbus_backend_without_the_extra_exits_with_a_hint(monkeypatch):
    monkeypatch.setitem(sys.modules, "dbus_service.client", None)  # import fails
    with pytest.raises(SystemExit, match=r"\.\[daemon\]"):
        selection.create_backend("dbus")
