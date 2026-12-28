"""Tests for the wave built from color-change groups."""

from effects.waves import full_wave


def _colors_at(groups, step):
    """{keycode: its color} after step color changes."""
    return {code: colors[step % len(colors)]
            for _effect, _speed, colors, codes in groups for code in codes}


def test_blocks_share_a_color_and_repeat():
    groups = full_wave([1, 2, 3, 4, 5, 6, 7, 8], ["r", "o", "y"], width=2, speed=3)
    assert groups == [
        ("color-change", 3, ["r", "o", "y"], [1, 2, 7, 8]),
        ("color-change", 3, ["y", "r", "o"], [3, 4]),
        ("color-change", 3, ["o", "y", "r"], [5, 6]),
    ]


def test_colors_move_one_block_to_the_right_per_change():
    groups = full_wave(list(range(24)), ["r", "o", "y"], width=6, speed=2)
    for step in range(3):
        before, after = _colors_at(groups, step), _colors_at(groups, step + 1)
        assert all(after[code + 6] == before[code] for code in range(18))


def test_colors_without_leds_send_no_empty_group():
    assert len(full_wave([1, 2], ["r", "o", "y"], width=2, speed=2)) == 1
