"""Hardware access behind the SpectrumBackend interface."""

from utils.backend.base import RGB, EffectGroup, SpectrumBackend
from utils.backend.local import LocalBackend

__all__ = ['RGB', 'EffectGroup', 'SpectrumBackend', 'LocalBackend']
