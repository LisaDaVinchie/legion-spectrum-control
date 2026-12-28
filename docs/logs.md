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
- Step 3, 24-zone model: `models/legion_5_15irx10.py` (renamed from
  `legion_5_15IRX10.py` for snake_case) describes the Legion 5 Gen 10
  15IRX10 (PID C195): 24 zones `0`..`23`, codes 0x0001-0x0014 and
  0x0016-0x0019 (confirmed on hardware), groups `arrows` (17-19) and `numpad`
  (21-23), laid out as vertical slices: zones 0-16 the main block, 17-19 the
  arrows in the bottom row, 20 between arrows and numpad, 21-23 the numpad.
  Only the arrow and numpad positions are certain. Registered in
  `models/registry.py`. Headless Firefox render with `LEGION_MODEL_PID=C195`:
  24 tiles, no perimeter/logo controls, only layout-independent presets.
- 24-zone visual, from other tools: Lenovo Legion Toolkit
  (`SpectrumKeyboard24ZoneControl.xaml`), legion-control-linux (048d:c195)
  and LOQ-24-zone-RGB-controller all treat the 24 zones as equal-width,
  full-height vertical strips, left to right. The C195 model is now a 24 x 1
  strip grid plus a new `Backdrop` (key outlines, not LEDs) reusing the Pro 7
  key geometry, which matches the LOQ controller's keyboard picture. The web
  UI draws the keys faintly, stretches the strips over them and tints each
  key with its strip's colour; zone numbers sit in a band above the keys.
  Open question: both tools use codes 0x0001-0x0018, while this model uses
  0x0001-0x0014 + 0x0016-0x0019; to be checked with `keys 0x0015:red` and
  `keys 0x0019:red` on the laptop. With equal strips the arrows fall under
  zones 16-18, one off from the `arrows` group (17-19), which fits either
  numbering being off by one.
- 24-zone keycodes settled on hardware: `keys 0x0015:red` lights a zone,
  `keys 0x0019:red` does not. The C195 model now uses 0x0001-0x0018 (zone n
  = code n + 1), as Lenovo Legion Toolkit and legion-control-linux do. Its
  key groups are now derived from the strip geometry (the strip under each
  key's centre, the rule the web UI tints with) instead of hand-written:
  `arrows` = zones 17-18 (0x0012-0x0013), `numpad` = zones 20-23
  (0x0015-0x0018). The old `numpad` group included the dead 0x0019.

## 2026-12-26

- Desktop app, step 1 of the D-Bus daemon plan (branch `dbus_daemon`):
  the web handler no longer touches hardware itself. New package
  `utils/backend/`: `SpectrumBackend` (abstract: `model`, `sensors`,
  `set_led`, `send_static_keys`, `send_effect_groups`, `run_command`) and
  `LocalBackend`, the in-process implementation (needs root). Sysfs LED and
  legion_hwmon reading moved to `utils/backend/sysfs.py`; `hid_preview.py`
  and `model_payload.py` moved from `web/` to `utils/backend/`, since the
  future daemon needs them too. `web.spectrum_web.make_handler(backend)`
  binds the handler to a backend; HTTP parsing is in small `parse_*`
  functions. No behaviour change, except that `/preview` now reads string
  keycodes as hex with or without `0x`, like `/effect-keys` already did (the
  page always sends `0x`). New tests drive the routes over a real socket
  with a fake backend; 85 tests pass.
- Step 2: `POST /api` no longer runs `spectrum-ctl` in a subprocess with
  the page's command string. `SpectrumBackend` lost `run_command` and gained
  typed methods (`device_status`, `apply_preset`, `apply_zone_effects`,
  `set_brightness` with a 0-9 check, `set_logo`), and
  `DeviceNotFoundError`. New `web/commands.py` maps the commands the page
  sends (`status`, `brightness N`, `logo on|off`, `multi ...`, the presets)
  onto them; any other command is rejected before touching the device, so
  the page is unchanged. `effects.commands.parse_zone_spec` is now the one
  `multi` spec parser for the CLI and the web; the presets return their
  message instead of printing it, and `effects.presets.PRESETS` names them.
  `LocalBackend` opens the device per call under the lock `hid_preview`
  already used (now `HID_LOCK`), so presets and live previews never
  interleave. Without root on the Legion 5: `model` and `sensors` work,
  `status` fails cleanly with `PermissionError` on `/dev/hidraw1`. 130 tests
  pass.
- Step 3: new package `dbus_service/`, the privileged D-Bus service
  (`spectrum-daemon`, extra `daemon` = dbus-fast). Bus name and interface
  `io.github.lisadavinchie.LegionSpectrum1`, object
  `/io/github/lisadavinchie/LegionSpectrum1`. Methods: `GetModel`,
  `GetSensors`, `GetStatus` (JSON strings, open to everyone); `SetLed`,
  `SetStaticKeys`, `SetEffectGroups`, `ApplyPreset`, `ApplyZoneEffects`,
  `SetBrightness`, `SetLogo` (polkit action
  `io.github.lisadavinchie.LegionSpectrum1.control`). Every argument is
  checked before the backend (known LEDs, effects, presets; speed, direction,
  brightness ranges; at most 512 keys, 32 groups, 8 zone specs). dbus-fast's
  `ServiceInterface` does not tell a method who called it, and polkit needs
  the caller's bus name, so the daemon dispatches its calls through
  `MessageBus.add_message_handler` (public API) with a table that also
  generates the introspection XML. Backend calls run in a worker thread;
  errors map to `InvalidArgs`, `AccessDenied`, `...Error.DeviceNotFound`,
  `...Error.UnknownModel`, `Failed` (never a traceback). An integration test
  starts a private `dbus-daemon` and drives the service through a real
  dbus-fast proxy (skips without `dbus-daemon`). dbus-fast 5 needs
  Python 3.11, so the project now requires 3.11 and CI tests 3.11 and 3.13.
  The daemon cannot run as a system service until step 4 installs its D-Bus
  policy and polkit action. 168 tests pass.
- Step 4: `packaging/` holds the daemon's system files and `install.sh`.
  D-Bus policy: only root owns the name; everyone may call its interface,
  `Introspectable` and `Peer`. Activation file: the first call starts
  `legion-spectrum-daemon.service`. polkit action `...control`: `yes` for
  the active local session, `auth_admin` otherwise. systemd unit:
  `Type=dbus`, no `[Install]` (started on demand), empty
  `CapabilityBoundingSet` (`/dev/hidraw*` is `root:root 0600` and the LED
  files are root's, so the owner needs no capabilities), `ProtectSystem=strict`,
  `PrivateNetwork`, `AF_UNIX` only, `@system-service` syscalls; no
  `PrivateDevices` or `ProtectKernelTunables`, which would hide `/dev` or
  freeze `/sys`. `install.sh` (`VENV`, `DESTDIR`, `--uninstall`,
  `--no-reload`) copies them and points `ExecStart` at the venv. Tests check
  the names against `dbus_service.service` and run the installer into a
  temporary `DESTDIR`. `systemd-analyze verify` accepts the unit. Not yet
  run as root on the laptop. 175 tests pass.
- Step 5: `dbus_service/client.py` adds `DBusBackend`, a `SpectrumBackend`
  that calls spectrum-daemon. The web server is synchronous and dbus-fast is
  asyncio, so the client runs its own loop in a thread (the `MessageBus` is
  built inside it: it binds to the running loop) and blocks on each call,
  up to 120 s to leave room for a polkit password dialog. Daemon errors map
  back to the backend contract: `InvalidArgs` -> `ValueError`,
  `AccessDenied` -> `PermissionError`, `DeviceNotFound`/`UnknownModel` ->
  the matching exceptions (new `UnknownModelError.from_message`), daemon not
  installed -> `OSError` naming `packaging/install.sh`. `spectrum-web` gains
  `--backend auto|local|dbus` (auto: local as root, dbus otherwise),
  `--host` and `--port`, and `make_server()` for the coming desktop app.
  `--host` now defaults to 127.0.0.1 instead of 0.0.0.0: over D-Bus the web
  server acts with the user's polkit rights, so listening on the network
  would hand them to anyone who can reach it (a warning is printed if so).
  Smoke test without root and without the daemon installed: `/api` answered
  `ok: false` with the installer hint, but `GET /model` and `GET /sys`
  crashed the request; both now answer 503 with `{error}`, which the page
  already shows. Tests drive the web handler -> `DBusBackend` -> private bus
  -> daemon service -> fake backend chain end to end. 202 tests pass.
- Step 6: desktop app. `desktop/spectrum_app.py` (`spectrum-desktop`)
  starts the web server on 127.0.0.1 on a free port in a thread and shows
  it in a pywebview window; closing it stops the server and calls the new
  `SpectrumBackend.close()` (no-op by default; `DBusBackend` disconnects).
  The backend is picked as for `spectrum-web`, so as a normal user it goes
  through spectrum-daemon. `GLib.set_prgname` gives the window the app id
  `io.github.lisadavinchie.LegionSpectrum`, which GNOME on Wayland matches
  to the launcher for the dock icon. Engine chosen: GTK WebKit (the system
  already has WebKit2GTK 4.1); Qt WebEngine would have added ~150-200 MB.
  pywebview's own `gtk` extra pins PyGObject 3.50.0 (girepository-1.0), so
  the project's `desktop` extra lists pywebview and a current PyGObject
  (3.58.2 built here after `apt install libgirepository-2.0-dev
  libcairo2-dev pkg-config`). `packaging/desktop/` holds the launcher and
  an original SVG icon (a keyboard with spectrum-lit keys);
  `packaging/install-desktop.sh` installs them per user (`VENV`,
  `XDG_DATA_HOME`, `--uninstall`). Tests replace pywebview with a fake that
  loads the page. A real launch ran 8 s without errors (window not checked
  by eye). 215 tests pass.
- Step 7a (refactor): the command table moved from `web/commands.py` to
  `utils/commands/dispatch.py`, and the backend choice
  (`resolve_backend_kind`, `create_backend`, `BACKENDS`) from
  `web/spectrum_web.py` to `utils/commands/selection.py`, since the CLI, the
  web UI and the desktop app all use them (a `utils/` subfolder: `utils/`
  already holds more than 5 files). No behaviour change.
- Step 7b: `spectrum-ctl` runs its lighting commands on a backend, so they
  need no sudo once spectrum-daemon is installed. `utils.commands` gained
  `preset` (new shared `effects.commands.parse_preset_args`) and `keys`
  (key names resolved with the model the backend reports), and `run_words`
  for pre-split arguments. `profile`, `default` and `info` use operations
  the daemon does not expose, so they still drive the device directly and
  say so when not root; `keymap` needs no device. An optional leading
  `--backend auto|local|dbus` mirrors the web and desktop apps. `main()`
  now returns the exit status (the console script passes it to
  `sys.exit`), and errors print `ERROR: <reason>` instead of a traceback.
  The old 190-line `main()` (41 branches) is gone; the module now scores
  10/10 in pylint. Pre-existing bug fixed: `preset color-pulse keyboard
  red,blue`, an example in the usage text, failed with "Unknown argument"
  because a comma list was parsed as one color; `R,G,B` still reads as one
  color. Smoke test without root and without the daemon: `status` and
  `keys` print the installer hint (exit 1), `profile` asks for root,
  `keymap` works. 244 tests pass.

## 2026-12-27

- Web page layout, seen broken in the desktop app at 1280 px: the keyboard
  had a fixed width, so the page scrolled sideways and the paint controls
  left their card. `fitKeyboard()` now zooms the keyboard down to its box
  (never up), and below 1500 px the controls go under it in columns.
  `select` is drawn with `appearance: none`, because WebKitGTK painted a
  light widget under the page's light text. Checked in WebKitGTK renders at
  900, 1280 and 1800 px (`C195`) and 1280 px (`C197`): no horizontal overflow.
- Debian/Ubuntu package (branch `deb_package`): `packaging/build_deb.py`
  builds `dist/legion-spectrum-control_<version>_all.deb` with `dpkg-deb`,
  no root needed. It holds the code, a launcher per console script, the
  D-Bus, polkit and systemd files and the desktop launcher. The code goes to
  `/usr/lib/legion-spectrum-control`, not `dist-packages`: names such as
  `utils` and `web` are too generic to share. The launchers use `python3 -I`,
  since the daemon runs as root.
- The package depends on Ubuntu 26.04's `python3-dbus-fast` 4.0.0 and
  `python3-webview` 6.1, older than the ranges of the `daemon` and `desktop`
  extras (5.2.0 and 6.2.1). The test suite passes against both sets, and the
  packaged daemon, client and window were run with Ubuntu's versions on a
  private bus. Not yet installed on a real system.
- The "spectrum-daemon is not available" hint now names the package first:
  running `packaging/install.sh` over an installed package would leave a unit
  in `/etc` that overrides the packaged one.
- Quick presets were lost after a while: moving the pointer over the drawn
  keyboard sent a live preview over them, and leaving it sent an empty state.
  Hover preview is now a checkbox, off by default, and the lighting applied
  last is sent again when the pointer leaves the keyboard. The web server is
  a `ThreadingHTTPServer`, since one idle connection blocked every request.
- 24-zone model (`C195`): the keys under the zones are now the laptop's own
  layout (ISO, Spanish labels) instead of the Legion Pro 7's, estimated from
  24 photos with one zone lit in each. The photos agree with 24 equal strips.
  `Backdrop` gained `unit` (cells per key pitch), as this layout does not
  fit quarter-key columns. A key shows the color of every zone crossing it,
  not only of the one under its centre. `arrows` is now zones 16-18: 17-18
  left out the left arrow.
- 24-zone drawing: flat stripes did not look like the keyboard. The photos
  show each zone shining from the front edge, fanning out and dimming
  towards the function row, around dark keycaps. `drawZones()` now computes
  that light (`GLOW` holds its shape, fitted by eye) on a coarse canvas and
  shows it in a rim around each key and in the legends. A numbered bar per
  zone gives its exact color. About 16 ms per redraw, one per frame at most.
- The drawing shows quick presets and other effects too, animated at 15 fps
  while it is visible (a still frame with reduced motion). `POST /api`
  answers with the effects the command set (`utils/commands/lighting.py`);
  the quick presets' zones moved into the table `effects.presets.PRESET_SPECS`,
  so the page has no copy of them. The looks are approximations: the firmware
  reports nothing back. Painting returns the drawing to the painted colors.
  The rims around the keys are now a fixed mask over a small light canvas,
  which cut a frame's script time from about 10 ms to 1.5 ms.
- Effects on the real 24-zone keyboard: Lava Keys lit one zone at a time
  because waves without `--dir` were sent with direction 0. `build_effect()`
  now sends "right" for them. The left and right values were swapped (4 moves
  left to right): checked on the laptop, and the same in Lenovo Legion Toolkit.
- Type Glow left the 24-zone keyboard black and Cyan Rain lit only its right
  side. Lenovo Legion Toolkit hides Type, Rain and Ripple on these keyboards,
  so `KeyboardModel.unsupported_effects` now lists them: the page does not
  offer them there, and `multi` and `preset` refuse them. Ripple itself was
  not tried. Imitating them by resending colors was rejected, since each
  write may wear the controller's flash.

## 2026-12-28

- Lava Keys, tried on the 24-zone keyboard: `color-wave` lights only 2 or 3
  zones at a time, one color per sweep (four colors work, six leave the
  keyboard black, five not tried), and `rainbow-wave` ignores the colors it
  is given. The new `lava` preset builds the wave from `color-change`
  instead (`effects/waves.py`): blocks of 6 zones, each one color behind the
  block on its left, which stay in step on the laptop and need one write.
  Colors have little green, since orange and yellow at full strength looked
  mostly yellow. Models say so with `narrow_color_wave`; the Pro 7 keeps
  `color-wave`. The drawing gets the keycodes of each block.
- `color-wave` on the 24-zone model: the drawing shows a band of 2 or 3 zones
  over dark keys, one color per sweep, as the keyboard does. `multi` and
  `preset` refuse more than four colors (`KeyboardModel.max_colors`), the
  most seen working, instead of leaving the keyboard black.
- Hovering a zone on the 24-zone drawing now previews the light it would give
  in the paint color, fan included (dark with the eraser), on top of the
  painted colors or the running effect. It never writes to the keyboard. The
  checkbox that lights the laptop is renamed from "Preview on hover" to
  "Preview on laptop".
- Hovering a zone no longer draws a blue rectangle around it: its light and its
  number, which turns white, show where the pointer is. Selected zones keep
  their outline.
