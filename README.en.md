# Taploom

**A transparent desktop tool for repeatable mouse actions.** Taploom is designed for accessibility routines, personal productivity, and testing applications you are authorized to control. It is an original product with its own name, interface, and implementation.

[Русская документация](README.md)

## Features

- Global start/stop hotkey plus a separate emergency-stop hotkey.
- Left, right, and middle mouse buttons; single and double clicks.
- Configurable interval and finite repeat count. Continuous mode is off by default and requires explicit confirmation.
- Record mouse-button presses and absolute screen coordinates, then replay asynchronously.
- Save, load, rename, and delete user scenarios.
- Clear run state; a separate always-on-top status pill is visible during automation.
- Russian (default) and English UI, adjustable 80%–150% scale, and keyboard navigation.
- Click settings are locked during a run so the active operation remains predictable.
- Recording is capped at 10,000 actions to prevent an accidentally unbounded recording.

## Requirements and technology

Taploom uses **Python 3.10+**, **PySide6** for the desktop UI, and **pynput** for system input and global hotkeys. This is a maintainable cross-platform foundation. The `core`, `system`, and `ui` layers are separated so the main automation logic can be tested without a desktop session or real clicks.

## Install and run

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m taploom
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m taploom
```

On Linux, an **X11** session is recommended. Global keyboard/mouse hooks and synthetic input may be restricted under Wayland, depending on the compositor.

## Quick start

1. Launch Taploom manually. Automation never starts when the application opens.
2. Choose the mouse button, click type, interval, and repeat count.
3. Start using the button or `Ctrl+Alt+Space`.
4. Stop with the button, the same toggle shortcut, or the emergency shortcut `Ctrl+Alt+Esc`.
5. To record a sequence, select **Record clicks**, perform the actions, and finish recording. Clicks on the Taploom control window itself are excluded.
6. Save the sequence with a descriptive name. It can later be loaded, renamed, deleted, or played once.

Hotkeys can be edited in the UI. Use forms such as `ctrl+alt+space`, `ctrl+shift+f12`, or `alt+escape`. Start/stop and emergency-stop combinations must be different.

## Third-party components and licenses

The MIT license in `LICENSE` applies to Taploom's original code; it does not override third-party component licenses. The main components in the Windows build and their license references are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The LGPLv3/GPLv3 texts and Python license are included under `LICENSES/` and in the portable ZIP.

## Safety and privacy

- The default is a finite run of 10 clicks at 250 ms intervals.
- Continuous mode requires a separate confirmation each time.
- The “Taploom is running” indicator stays above other windows and does not intercept mouse clicks, including while paused.
- Scenario points are checked against the current screen geometry during playback. Points no longer on an attached screen are skipped; coordinates are never silently remapped.
- Closing the application stops listeners, recording, and the automation worker.
- No stealth mode, automation masking, anti-cheat/CAPTCHA/access-control bypass, or network interaction is implemented.
- Logs contain only technical error categories; coordinates and scenario contents are never logged. Log size and file count are bounded.
- Settings and scenarios are stored in standard per-user OS directories, not next to the EXE.

### Data locations

- **Windows:** `%APPDATA%\Taploom\settings.json`; scenarios and logs are under `%LOCALAPPDATA%\Taploom\`.
- **macOS:** `~/Library/Application Support/Taploom/`.
- **Linux:** `$XDG_CONFIG_HOME/Taploom/` and `$XDG_DATA_HOME/Taploom/` (defaults: `~/.config/Taploom/` and `~/.local/share/Taploom/`).

### OS permissions

- **Windows:** some protected applications reject synthetic clicks. Do not run Taploom with higher privileges than the target application needs.
- **macOS:** first use may require Accessibility / Input Monitoring permissions under System Settings → Privacy & Security.
- **Linux:** global hooks and input generally need an X11 session. Wayland policies vary by compositor.

Use Taploom only with applications you are authorized to control. Check the pointer destination before starting automation.

## Development and checks

```bash
python -m pip install -e ".[dev]"
ruff check .
pytest
python -m compileall -q taploom tests
```

GUI smoke tests run Qt offscreen with fake system adapters. They verify window construction/shutdown, language, scale, and status without moving the real mouse.

## Windows EXE build

The Windows executable is built on a Windows runner with PyInstaller (PyInstaller is not a cross-compiler). The build uses pinned versions from `requirements-build.txt`, runs the checks, creates a one-file `dist/Taploom.exe`, and runs its `--smoke-test` without starting automation.

From PowerShell on Windows:

```powershell
.\scripts\build_windows.ps1
.\dist\Taploom.exe --smoke-test
```

Every update to `main` triggers a Windows EXE workflow artifact retained for 30 days. Tags matching `v*` publish the same verified EXE, portable ZIP, and SHA-256 file as GitHub Release assets. The current build is not signed with a publisher certificate, so Windows SmartScreen may warn that the publisher is unknown. Do not disable OS security protections to run an unsigned binary.

[Windows build workflow](.github/workflows/build-windows.yml) · [GitHub Actions](../../actions)

## Project layout

```text
taploom/
├── core/       # models, validation, runner, recorder, JSON scenarios
├── system/     # pynput input and hotkey adapters
└── ui/         # PySide6 window and translations

tests/          # tests without system input or a GUI
```

See [TODO.md](TODO.md) for completed work, remaining checks, and known risks. Russian documentation: [README.md](README.md).