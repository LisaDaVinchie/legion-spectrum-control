"""A wave of chosen colors that keeps every key lit.

The firmware's own waves cannot do this on a 24-zone keyboard: rainbow-wave
ignores the colors it is given, and color-wave lights only 2 or 3 zones at a
time. Here blocks of neighbouring LEDs run color-change with the same colors,
each block one color behind the block on its left, so the colors move right.
"""

WAVE_EFFECT = 'color-change'


def full_wave(codes: list[int], colors: list, width: int, speed: int) -> list[tuple]:
    """Effect groups, (effect name, speed, colors, keycodes), of the wave.

    codes: the LEDs from left to right. width: how many LEDs share a color.
    """
    count = len(colors)
    groups = []
    for lag in range(count):
        block = [code for i, code in enumerate(codes) if i // width % count == lag]
        if block:
            order = [colors[(step - lag) % count] for step in range(count)]
            groups.append((WAVE_EFFECT, speed, order, block))
    return groups
