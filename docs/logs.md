# Change log

## 2026-12-13

- Added `pyproject.toml` (setuptools, `src/` layout, no runtime dependencies,
  `dev` extra with pytest and pylint, `spectrum-ctl` / `spectrum-web` console
  scripts, pytest configured with `testpaths = ["tests"]` and
  `pythonpath = ["src"]`).
- Moved the scripts into packages so they run as `python -m <package>.<script>`
  from `src/`: `spectrum-ctl.py` → `cli/spectrum_ctl.py`,
  `spectrum-web.py` → `web/spectrum_web.py`. Moved the shared
  `constants.py` into `utils/`.
- Web server: the HTML page path is now resolved from the module location
  instead of the current working directory, and `/api` calls the CLI with
  `sys.executable -m cli.spectrum_ctl`.
- Added the first pytest suite (`tests/`): HID request framing, PID matching,
  effect encoding, color parsing, model validation and registry, and
  import smoke tests for both entry points. 22 tests, no hardware needed.
- Fixed the CLI `keys` and `keymap` commands: `resolve_key` now takes the
  `KeyboardModel` and uses its `by_name` and `groups` (it was using
  `by_code` and the `zones` set). Keymap rendering moved to
  `utils.cli_helpers.format_keymap`, and `keymap` no longer opens the HID
  device, so it works without the laptop (e.g. with `LEGION_MODEL_PID`).
  6 new tests in `tests/test_cli_helpers.py`.
- Web server: the live-preview HID writes moved to `web/hid_preview.py` and
  now reuse `utils.hid_helpers`, `utils.protocol_operations` and
  `effects.builder` instead of an inline copy. Byte output unchanged
  (regression tests in `tests/test_hid_preview.py`), except a colorless
  `static` group now uses color mode 0x00, like the CLI.
- Added CI (`.github/workflows/ci.yml`): pylint `--errors-only` and pytest on
  Python 3.10 and 3.13.
- README restructured to the house style via `readme-writer`, with the
  generator annotations rewritten for this repository. Test badges from
  pytest-local-badge are left out until that tool is adopted.
- Not done: renaming the generic top-level packages (`utils`, `models`, ...)
  under one namespace package, because CLAUDE.md prescribes one package per
  stage under `src/` with shared code in `src/utils/`.

## 2026-12-13 — 24-zone keyboard support (branch `support_24_zone`)

- Step 1, model-driven backend: `detect_spectrum_device()` returns the
  hidraw path and the USB PID, and the CLI resolves the `KeyboardModel` from
  it (`LEGION_MODEL_PID` still overrides). Zone tables come from the new
  `KeyboardModel.zone_codes` (zones the model has, plus `all`), so
  `effects`, `utils` and `cli` no longer import the Pro 7 module. Presets
  skip zones the model lacks; `logo`, `info` and `status` skip the logo on
  models without one. `cmd_preset` takes speed/direction/clockwise as
  keywords.
- Step 2, web UI from the model: new `GET /model` (`web/model_payload.py`)
  returns the detected model's keys (with grid position and label), zones and
  groups. `index.html` no longer hardcodes the Pro 7: grid, perimeter strips,
  calibration list and key names come from `/model`; controls marked
  `data-requires-zone` hide when the model lacks the zone; zone chips are
  generated; `multi` commands drop absent zones; gaming and creative-app
  presets name keys instead of raw codes and hide unless the model has every
  key they use. `Key` gained an optional `label` (Pro 7 labels moved from the
  page into the model). Checked: the presets map to the same 280 Pro 7
  keycodes as before, and a headless Firefox render matches the old page.
