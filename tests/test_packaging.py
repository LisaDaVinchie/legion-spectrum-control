"""Tests for the daemon's system files and their installer."""

import configparser
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from dbus_service.service import BUS_NAME, CONTROL_ACTION, INTERFACE
from desktop.spectrum_app import APP_ID

PACKAGING = Path(__file__).resolve().parent.parent / 'packaging'
BUS_POLICY = PACKAGING / 'dbus' / f'{BUS_NAME}.conf'
ACTIVATION = PACKAGING / 'dbus' / f'{BUS_NAME}.service'
POLKIT_ACTION = PACKAGING / 'polkit' / f'{BUS_NAME}.policy'
UNIT = PACKAGING / 'systemd' / 'legion-spectrum-daemon.service'
INSTALL = PACKAGING / 'install.sh'


def _ini(path):
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    parser.read(path, encoding='utf-8')
    return parser


def test_only_root_owns_the_name_and_callers_reach_only_known_interfaces():
    root = ET.parse(BUS_POLICY).getroot()
    owners = [(p.attrib, a.get('own')) for p in root.iter('policy')
              for a in p.iter('allow') if a.get('own')]
    assert owners == [({'user': 'root'}, BUS_NAME)]
    default = next(p for p in root.iter('policy') if p.get('context') == 'default')
    sends = [a.attrib for a in default.iter('allow')]
    assert all(a['send_destination'] == BUS_NAME for a in sends)
    assert {a['send_interface'] for a in sends} == {
        INTERFACE, 'org.freedesktop.DBus.Introspectable', 'org.freedesktop.DBus.Peer'}


def test_polkit_action_lets_only_the_active_session_skip_the_password():
    action = ET.parse(POLKIT_ACTION).getroot().find('action')
    assert action.get('id') == CONTROL_ACTION
    defaults = {d.tag: d.text for d in action.find('defaults')}
    assert defaults == {'allow_any': 'auth_admin', 'allow_inactive': 'auth_admin',
                        'allow_active': 'yes'}


def test_activation_file_starts_the_unit_that_owns_the_name():
    activation = _ini(ACTIVATION)['D-BUS Service']
    assert activation['Name'] == BUS_NAME
    assert activation['SystemdService'] == UNIT.name
    service = _ini(UNIT)['Service']
    assert (service['Type'], service['BusName']) == ('dbus', BUS_NAME)
    assert service['ExecStart'].endswith('/bin/spectrum-daemon')


def test_unit_keeps_dev_and_sys_reachable_without_capabilities():
    service = _ini(UNIT)['Service']
    assert service['CapabilityBoundingSet'] == ''
    for hiding in ('PrivateDevices', 'ProtectKernelTunables', 'DevicePolicy'):
        assert hiding not in service


@pytest.fixture(name="venv")
def fixture_venv(tmp_path):
    """A fake virtualenv with an executable bin/spectrum-daemon."""
    daemon = tmp_path / 'venv' / 'bin' / 'spectrum-daemon'
    daemon.parent.mkdir(parents=True)
    daemon.write_text('#!/bin/sh\n', encoding='utf-8')
    daemon.chmod(0o755)
    return daemon.parent.parent


def _install(destdir, venv, *args):
    if shutil.which('bash') is None:
        pytest.skip("bash is not installed")
    env = {**os.environ, 'DESTDIR': str(destdir), 'VENV': str(venv)}
    return subprocess.run(['bash', str(INSTALL), '--no-reload', *args], env=env,
                          capture_output=True, text=True, check=False)


def test_install_places_every_file_and_points_the_unit_at_the_venv(tmp_path, venv):
    dest = tmp_path / 'root'
    result = _install(dest, venv)
    assert result.returncode == 0, result.stderr
    installed = {
        dest / 'usr/share/dbus-1/system.d' / BUS_POLICY.name: BUS_POLICY,
        dest / 'usr/share/dbus-1/system-services' / ACTIVATION.name: ACTIVATION,
        dest / 'usr/share/polkit-1/actions' / POLKIT_ACTION.name: POLKIT_ACTION,
    }
    for target, source in installed.items():
        assert target.read_bytes() == source.read_bytes()
        assert target.stat().st_mode & 0o777 == 0o644
    unit = dest / 'etc/systemd/system' / UNIT.name
    assert _ini(unit)['Service']['ExecStart'] == f'{venv}/bin/spectrum-daemon'

    assert _install(dest, venv, '--uninstall').returncode == 0
    assert not unit.exists() and not any(t.exists() for t in installed)


def test_install_refuses_a_venv_without_the_daemon(tmp_path):
    result = _install(tmp_path / 'root', tmp_path / 'empty')
    assert result.returncode == 1 and 'spectrum-daemon' in result.stderr
    assert not (tmp_path / 'root').exists()


def test_install_rejects_unknown_options(tmp_path, venv):
    assert _install(tmp_path / 'root', venv, '--force').returncode == 2


# --- desktop launcher ---------------------------------------------------------

DESKTOP = PACKAGING / 'desktop'
LAUNCHER = DESKTOP / f'{APP_ID}.desktop'
ICON = DESKTOP / f'{APP_ID}.svg'
INSTALL_DESKTOP = PACKAGING / 'install-desktop.sh'


def test_launcher_names_the_icon_and_window_by_the_app_id():
    entry = _ini(LAUNCHER)['Desktop Entry']
    assert (entry['Type'], entry['Exec']) == ('Application', 'spectrum-desktop')
    assert entry['Icon'] == entry['StartupWMClass'] == APP_ID
    assert entry['Terminal'] == 'false'


def test_icon_is_a_square_svg():
    root = ET.parse(ICON).getroot()
    assert root.tag == '{http://www.w3.org/2000/svg}svg'
    assert root.get('width') == root.get('height')


def _install_desktop(data_home, venv, *args):
    if shutil.which('bash') is None:
        pytest.skip("bash is not installed")
    env = {**os.environ, 'XDG_DATA_HOME': str(data_home), 'VENV': str(venv)}
    return subprocess.run(['bash', str(INSTALL_DESKTOP), *args], env=env,
                          capture_output=True, text=True, check=False)


def test_install_desktop_for_the_user(tmp_path, venv):
    (venv / 'bin' / 'spectrum-desktop').write_text('#!/bin/sh\n', encoding='utf-8')
    (venv / 'bin' / 'spectrum-desktop').chmod(0o755)
    data = tmp_path / 'share'
    result = _install_desktop(data, venv)
    assert result.returncode == 0, result.stderr
    launcher = data / 'applications' / LAUNCHER.name
    icon = data / 'icons/hicolor/scalable/apps' / ICON.name
    assert _ini(launcher)['Desktop Entry']['Exec'] == f'{venv}/bin/spectrum-desktop'
    assert icon.read_bytes() == ICON.read_bytes()

    assert _install_desktop(data, venv, '--uninstall').returncode == 0
    assert not launcher.exists() and not icon.exists()


def test_install_desktop_refuses_a_venv_without_the_app(tmp_path, venv):
    result = _install_desktop(tmp_path / 'share', venv)
    assert result.returncode == 1 and 'spectrum-desktop' in result.stderr
