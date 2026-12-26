"""Tests for the desktop launcher, with pywebview replaced by a fake."""

import sys
import types
import urllib.error
import urllib.request

import pytest

from desktop import spectrum_app
from web.spectrum_web import HTML_PATH


class FakeWebview:
    """Records the window; start() loads the page as the real window would."""

    def __init__(self, fail=False):
        self.fail = fail
        self.window = None
        self.page = None
        self.debug = None

    def create_window(self, title, url, **options):
        self.window = (title, url, options)

    def start(self, debug=False):
        self.debug = debug
        with urllib.request.urlopen(self.window[1], timeout=5) as response:
            self.page = response.read()
        if self.fail:
            raise RuntimeError("GTK failed")


@pytest.fixture(name="closing_backend")
def fixture_closing_backend(backend):
    """The FakeBackend, counting close() calls."""
    backend.closed = 0

    def close():
        backend.closed += 1

    backend.close = close
    return backend


def _is_served(url):
    try:
        with urllib.request.urlopen(url, timeout=1):
            return True
    except (urllib.error.URLError, ConnectionError):
        return False


def test_window_shows_the_local_ui_then_everything_stops(closing_backend):
    webview = FakeWebview()
    spectrum_app.run(webview, closing_backend, debug=True)
    title, url, options = webview.window
    assert title == spectrum_app.TITLE
    assert url.startswith("http://127.0.0.1:") and not url.endswith(":0/")
    assert options["min_size"] == spectrum_app.MIN_WINDOW_SIZE
    assert webview.page == HTML_PATH.read_bytes()
    assert webview.debug is True
    assert closing_backend.closed == 1
    assert not _is_served(url)


def test_a_failing_window_still_stops_the_server(closing_backend):
    webview = FakeWebview(fail=True)
    with pytest.raises(RuntimeError):
        spectrum_app.run(webview, closing_backend)
    assert closing_backend.closed == 1
    assert not _is_served(webview.window[1])


def test_defaults():
    args = spectrum_app.parse_args([])
    assert (args.backend, args.debug) == ("auto", False)


def test_missing_pywebview_exits_with_the_install_hint(monkeypatch):
    monkeypatch.setitem(sys.modules, "webview", None)  # import fails
    with pytest.raises(SystemExit, match="libgirepository-2.0-dev"):
        spectrum_app.main([])


def test_main_wires_backend_and_window(monkeypatch, backend):
    fake = types.ModuleType("webview")
    monkeypatch.setitem(sys.modules, "webview", fake)
    monkeypatch.setattr(spectrum_app, "set_app_id", lambda: None)
    monkeypatch.setattr(spectrum_app.os, "geteuid", lambda: 1000)
    monkeypatch.setattr(spectrum_app, "create_backend",
                        lambda kind: backend if kind == "dbus" else None)
    seen = {}
    monkeypatch.setattr(spectrum_app, "run",
                        lambda webview, b, debug: seen.update(webview=webview, backend=b,
                                                              debug=debug))
    spectrum_app.main(["--debug"])
    assert seen == {"webview": fake, "backend": backend, "debug": True}


def test_set_app_id_names_the_process(monkeypatch):
    names = []
    glib = types.SimpleNamespace(set_prgname=names.append)
    monkeypatch.setitem(sys.modules, "gi", types.ModuleType("gi"))
    monkeypatch.setitem(sys.modules, "gi.repository", types.SimpleNamespace(GLib=glib))
    spectrum_app.set_app_id()
    assert names == [spectrum_app.APP_ID]


def test_set_app_id_without_pygobject_does_nothing(monkeypatch):
    monkeypatch.setitem(sys.modules, "gi", None)
    spectrum_app.set_app_id()
