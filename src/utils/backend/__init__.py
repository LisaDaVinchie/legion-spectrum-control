"""Hardware access behind the SpectrumBackend interface."""

from utils.backend.base import (
    MAX_BRIGHTNESS, RGB, DeviceNotFoundError, EffectGroup, SpectrumBackend, ZoneSpec,
)
from utils.backend.local import LocalBackend

__all__ = ['MAX_BRIGHTNESS', 'RGB', 'DeviceNotFoundError', 'EffectGroup',
           'SpectrumBackend', 'ZoneSpec', 'LocalBackend']
