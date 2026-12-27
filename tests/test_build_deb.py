"""Tests for the Debian package, built for real and unpacked, never installed."""

import importlib.util
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from dbus_service.service import BUS_NAME
from desktop.spectrum_app import APP_ID

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / 'packaging' / 'build_deb.py'
PROJECT = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']


def _load_script():
    spec = importlib.util.spec_from_file_location('build_deb', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build_deb = _load_script()


@pytest.fixture(name="package", scope="module")
def fixture_package(tmp_path_factory):
    """(path of the .deb, directory it is unpacked in, control files included)."""
    if shutil.which('dpkg-deb') is None:
        pytest.skip("dpkg-deb is not installed")
    deb = build_deb.build(tmp_path_factory.mktemp('dist'))
    root = tmp_path_factory.mktemp('unpacked') / 'root'
    subprocess.run(['dpkg-deb', '--raw-extract', str(deb), str(root)], check=True)
    return deb, root


def test_metadata(package):
    deb, root = package
    assert deb.name == f"legion-spectrum-control_{PROJECT['version']}_all.deb"
    control = (root / 'DEBIAN/control').read_text(encoding='utf-8')
    assert f"\nVersion: {PROJECT['version']}\n" in control
    assert '@' not in control.replace('noreply@github.com', '')


def test_every_file_is_owned_by_root(package):
    listing = subprocess.run(['dpkg-deb', '--contents', str(package[0])], check=True,
                             capture_output=True, text=True).stdout.splitlines()
    assert listing and all(line.split()[1] == 'root/root' for line in listing)


def test_system_files_are_in_place(package):
    _, root = package
    for path in (f'usr/share/dbus-1/system.d/{BUS_NAME}.conf',
                 f'usr/share/dbus-1/system-services/{BUS_NAME}.service',
                 f'usr/share/polkit-1/actions/{BUS_NAME}.policy',
                 f'usr/share/applications/{APP_ID}.desktop',
                 f'usr/share/icons/hicolor/scalable/apps/{APP_ID}.svg'):
        assert (root / path).stat().st_mode & 0o777 == 0o644
    unit = (root / 'usr/lib/systemd/system' / build_deb.UNIT).read_text(encoding='utf-8')
    assert '\nExecStart=/usr/bin/spectrum-daemon\n' in unit


def test_all_of_src_is_packaged(package):
    lib = package[1] / build_deb.LIB_DIR.lstrip('/')
    source = {p.relative_to(ROOT / 'src') for p in (ROOT / 'src').rglob('*')
              if p.is_file() and '__pycache__' not in p.parts
              and not any(part.endswith('.egg-info') for part in p.parts)}
    assert {p.relative_to(lib) for p in lib.rglob('*') if p.is_file()} == source


def test_every_console_script_has_an_isolated_launcher(package):
    commands = package[1] / 'usr/bin'
    assert {p.name for p in commands.iterdir()} == set(PROJECT['scripts'])
    for launcher in commands.iterdir():
        assert launcher.stat().st_mode & 0o777 == 0o755
        assert launcher.read_text(encoding='utf-8').startswith('#!/usr/bin/python3 -I\n')


def test_the_packaged_cli_runs(package, tmp_path):
    _, root = package
    launcher = (root / 'usr/bin/spectrum-ctl').read_text(encoding='utf-8')
    lib = root / build_deb.LIB_DIR.lstrip('/')
    relocated = tmp_path / 'spectrum-ctl'
    relocated.write_text(launcher.replace(build_deb.LIB_DIR, str(lib)), encoding='utf-8')
    result = subprocess.run([sys.executable, '-I', '-B', str(relocated), 'keymap'],
                            env={**os.environ, 'LEGION_MODEL_PID': 'C195'},
                            capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert '15IRX10' in result.stdout


@pytest.mark.parametrize("script", build_deb.MAINTAINER_SCRIPTS)
def test_maintainer_scripts_parse(package, script):
    path = package[1] / 'DEBIAN' / script
    assert path.stat().st_mode & 0o777 == 0o755
    subprocess.run(['sh', '-n', str(path)], check=True)
