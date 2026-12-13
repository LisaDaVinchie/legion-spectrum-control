"""Tests for the hardware-independent parts of utils.hid_helpers."""

from utils.hid_helpers import (
    REPORT_SIZE, is_pid_supported, make_header, make_request, supported_pid_in,
)


def test_is_pid_supported_matches_known_pid_case_insensitively():
    assert is_pid_supported("HID_ID=0003:0000048D:0000c197")


def test_is_pid_supported_rejects_unknown_pid():
    assert not is_pid_supported("HID_ID=0003:0000048D:0000C999")


def test_make_header_layout():
    assert make_header(0xCD) == bytes([0x07, 0xCD, 0xC0, 0x03])


def test_make_request_is_padded_to_report_size():
    request = make_request(0xCE, bytes([5]))
    assert len(request) == REPORT_SIZE
    assert request[:5] == bytes([0x07, 0xCE, 0xC0, 0x03, 5])
    assert set(request[5:]) == {0}


def test_supported_pid_in_returns_the_pid():
    assert supported_pid_in("HID_ID=0003:0000048D:0000c195") == "C195"
    assert supported_pid_in("HID_ID=0003:0000048D:0000C999") is None
