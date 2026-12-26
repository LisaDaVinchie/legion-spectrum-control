"""Tests for the sysfs LED and legion_hwmon readers."""

import pytest

from utils.backend import sysfs


@pytest.fixture(name="leds")
def fixture_leds(monkeypatch, tmp_path):
    """Fake LED brightness files and platform profile; no hwmon by default."""
    paths = {}
    for name in sysfs.SYSFS_LEDS:
        path = tmp_path / f"{name}_brightness"
        path.write_text("0\n", encoding="utf-8")
        paths[name] = str(path)
    profile = tmp_path / "platform_profile"
    profile.write_text("balanced\n", encoding="utf-8")
    monkeypatch.setattr(sysfs, "SYSFS_LEDS", paths)
    monkeypatch.setattr(sysfs, "PLATFORM_PROFILE", str(profile))
    monkeypatch.setattr(sysfs, "HWMON_GLOB", str(tmp_path / "hwmon" / "hwmon*") + "/")
    return paths


def _make_hwmon(tmp_path, index, name, readings=None):
    directory = tmp_path / "hwmon" / f"hwmon{index}"
    directory.mkdir(parents=True)
    (directory / "name").write_text(f"{name}\n", encoding="utf-8")
    for file_name, value in (readings or {}).items():
        (directory / file_name).write_text(f"{value}\n", encoding="utf-8")
    return directory


def test_read_sysfs_missing_file_is_none(tmp_path):
    assert sysfs.read_sysfs(str(tmp_path / "absent")) is None


def test_write_sysfs_reports_failure(tmp_path):
    assert sysfs.write_sysfs(str(tmp_path / "file"), 3)
    assert (tmp_path / "file").read_text(encoding="utf-8") == "3"
    assert sysfs.write_sysfs(str(tmp_path / "no" / "dir"), 3) is False


def test_sensors_without_hwmon_have_leds_and_profile_only(leds):
    data = sysfs.read_sensors()
    assert data == {**{name: 0 for name in leds}, "profile": "balanced"}


def test_unreadable_led_reads_as_zero(leds):
    with open(leds["ylogo"], "w", encoding="utf-8") as f:
        f.write("garbage")
    assert sysfs.read_sensors()["ylogo"] == 0


def test_sensors_read_the_legion_hwmon(leds, tmp_path):  # pylint: disable=unused-argument
    _make_hwmon(tmp_path, 0, "acpitz", {"temp1_input": 99000})
    _make_hwmon(tmp_path, 1, "legion_hwmon",
                {"fan1_input": 2400, "fan2_input": 2500, "temp1_input": 54321})
    data = sysfs.read_sensors()
    assert (data["fan1"], data["fan2"], data["fan3"]) == (2400, 2500, None)
    assert (data["cpu_temp"], data["gpu_temp"]) == (54.3, None)


def test_find_legion_hwmon_without_one_is_none(leds, tmp_path):  # pylint: disable=unused-argument
    _make_hwmon(tmp_path, 0, "acpitz")
    assert sysfs.find_legion_hwmon() is None


def test_write_led_known_and_unknown(leds):
    assert sysfs.write_led("ioport", 1)
    with open(leds["ioport"], encoding="utf-8") as f:
        assert f.read() == "1"
    assert sysfs.write_led("bogus", 1) is False
