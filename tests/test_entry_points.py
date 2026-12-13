"""Smoke tests: both scripts import as modules and expose main()."""

import importlib

import pytest


@pytest.mark.parametrize("module_name", ["cli.spectrum_ctl", "web.spectrum_web"])
def test_script_module_exposes_main(module_name):
    module = importlib.import_module(module_name)
    assert callable(module.main)


def test_web_html_path_does_not_depend_on_cwd():
    from web.spectrum_web import HTML_PATH  # pylint: disable=import-outside-toplevel
    assert HTML_PATH.is_file()
