#!/usr/bin/env python3
"""
Build the Debian/Ubuntu package: app, daemon, system files and launcher.
Run with: python3 packaging/build_deb.py [--output DIR]   (default: dist/)

Needs only python3 and dpkg-deb, and no root. The code goes to a private
directory rather than dist-packages, because its top-level package names
(utils, web, ...) are too generic to share with other programs.
"""

import argparse
import re
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGING = ROOT / 'packaging'
NAME = 'legion-spectrum-control'
LIB_DIR = f'/usr/lib/{NAME}'
BUS_NAME = 'io.github.lisadavinchie.LegionSpectrum1'
APP_ID = 'io.github.lisadavinchie.LegionSpectrum'
UNIT = 'legion-spectrum-daemon.service'
MAINTAINER_SCRIPTS = ('postinst', 'prerm', 'postrm')

# Files copied as they are: source under packaging/ -> installed directory.
DATA_FILES = {
    f'dbus/{BUS_NAME}.conf': 'usr/share/dbus-1/system.d',
    f'dbus/{BUS_NAME}.service': 'usr/share/dbus-1/system-services',
    f'polkit/{BUS_NAME}.policy': 'usr/share/polkit-1/actions',
    f'desktop/{APP_ID}.desktop': 'usr/share/applications',
    f'desktop/{APP_ID}.svg': 'usr/share/icons/hicolor/scalable/apps',
}

# -I: ignore PYTHON* variables, the user's site-packages and the current
# directory, since the daemon's launcher runs as root.
LAUNCHER = """#!/usr/bin/python3 -I
import sys
sys.path.insert(0, '{lib_dir}')
from {module} import {function}
sys.exit({function}())
"""


def write(path: Path, text: str, mode: int = 0o644) -> None:
    """Write a file with the given mode, creating its directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    path.chmod(mode)


def copy(source: Path, target: Path) -> None:
    """Copy a file as 0644, creating its directories."""
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    target.chmod(0o644)


def stage_code(stage: Path, scripts: dict[str, str]) -> None:
    """Install the packages of src/ and one launcher per console script."""
    for source in sorted((ROOT / 'src').rglob('*')):
        if source.suffix in ('.py', '.html'):
            copy(source, stage / LIB_DIR.lstrip('/') / source.relative_to(ROOT / 'src'))
    for command, entry_point in scripts.items():
        module, function = entry_point.split(':')
        write(stage / 'usr/bin' / command,
              LAUNCHER.format(lib_dir=LIB_DIR, module=module, function=function), 0o755)


def stage_system_files(stage: Path) -> None:
    """Install the D-Bus, polkit, systemd and desktop files."""
    for source, directory in DATA_FILES.items():
        copy(PACKAGING / source, stage / directory / Path(source).name)
    unit = (PACKAGING / 'systemd' / UNIT).read_text(encoding='utf-8')
    unit = re.sub(r'(?m)^ExecStart=.*$', 'ExecStart=/usr/bin/spectrum-daemon', unit)
    write(stage / 'usr/lib/systemd/system' / UNIT, unit)
    copy(ROOT / 'LICENSE', stage / 'usr/share/doc' / NAME / 'copyright')


def stage_control(stage: Path, version: str) -> None:
    """Write the package metadata and maintainer scripts."""
    control = (PACKAGING / 'debian/control.in').read_text(encoding='utf-8')
    write(stage / 'DEBIAN/control', control.replace('@VERSION@', version))
    for script in MAINTAINER_SCRIPTS:
        write(stage / 'DEBIAN' / script,
              (PACKAGING / 'debian' / script).read_text(encoding='utf-8'), 0o755)


def build(output: Path) -> Path:
    """Build the package into output and return its path."""
    project = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']
    output.mkdir(parents=True, exist_ok=True)
    package = output / f"{NAME}_{project['version']}_all.deb"
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / 'root'
        stage.mkdir(mode=0o755)
        stage_code(stage, project['scripts'])
        stage_system_files(stage)
        stage_control(stage, project['version'])
        for directory in stage.rglob('*'):
            if directory.is_dir():
                directory.chmod(0o755)  # whatever the builder's umask
        subprocess.run(['dpkg-deb', '--root-owner-group', '--build', str(stage), str(package)],
                       check=True, stdout=subprocess.DEVNULL)
    return package


def main(argv=None) -> None:
    """Command line: build the package and print how to install it."""
    parser = argparse.ArgumentParser(description="Build the Debian/Ubuntu package.")
    parser.add_argument('--output', type=Path, default=ROOT / 'dist',
                        help="directory for the .deb (default: dist/)")
    package = build(parser.parse_args(argv).output.resolve())
    print(f"Built {package}\nInstall it with: sudo apt install {package}")


if __name__ == '__main__':
    main()
