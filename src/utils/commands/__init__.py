"""The spectrum-ctl command language and the backend it runs on, shared by the
command line, the web UI and the desktop app."""

from utils.commands.dispatch import COMMANDS, run_command, run_words
from utils.commands.lighting import lighting_of
from utils.commands.selection import BACKENDS, create_backend, resolve_backend_kind

__all__ = ['COMMANDS', 'run_command', 'run_words', 'lighting_of',
           'BACKENDS', 'create_backend', 'resolve_backend_kind']
