# Taploom — development checklist

## Milestone 1 — repository and architecture
- [x] Start a dedicated project instead of modifying unrelated script repositories.
- [x] Choose Python + PySide6 for a maintainable cross-platform desktop UI.
- [x] Separate core models/validation, execution, scenario persistence, system adapters, and UI.
- [x] Document platform constraints and permission requirements.

**Acceptance:** the core modules import without Qt or pynput; OS input is behind an injectable protocol.

## Milestone 2 — safe click MVP
- [x] Mouse button and single/double-click selection.
- [x] Validated interval and finite repeat settings with conservative defaults.
- [x] Configurable global start/stop and independent emergency-stop hotkeys.
- [x] Worker-thread execution with pause, cooperative stop, and safe shutdown.
- [x] Explicit confirmation before continuous mode; visible status pill while active.
- [x] Persist local preferences; never auto-start on application launch.

**Acceptance:** finite and continuous runs are testable with a fake input backend; stop exits without waiting for the next full interval.

## Milestone 3 — recorded sequences
- [x] Record mouse button and screen-coordinate actions explicitly initiated by the user.
- [x] Exclude clicks inside the Taploom control window from recording.
- [x] Replay sequences asynchronously; skip points outside the current screen layout.
- [x] Save, load, rename, and delete versioned JSON scenarios.
- [x] Use atomic file replacement and ignore corrupt scenario files in the list.

**Acceptance:** serialization and lifecycle are covered by unit tests; current screen geometry is periodically refreshed.

## Milestone 4 — quality and documentation
- [x] Unit tests for intervals, repeat counts, hotkey parsing, scenario serialization, recording, and runner stop/pause.
- [x] Russian and English UI strings plus adjustable interface zoom (80%–150%).
- [x] English and Russian README documentation.
- [x] CI matrix for Windows, macOS, and Ubuntu.
- [ ] Run GUI smoke tests on real Windows/macOS/Linux desktops.
- [ ] Verify global input permissions and multi-monitor playback on each supported OS.
- [ ] Produce signed release binaries and installation packages.

**Acceptance:** lint, unit tests, and bytecode compilation pass locally; remaining OS-level checks are clearly called out.

## Latest local validation (2026-12-18)
- `pytest`: 39 passed.
- `python -m compileall -q taploom tests`: passed.
- `python -m pip install -e . --no-deps --no-build-isolation`: passed.
- `python -m pip wheel . --no-deps --no-build-isolation`: passed.
- `git diff --check`: passed.
- Ruff is declared in the development extras and CI, but is not installed in this execution environment; network access prevented installing it here. The Python source was checked for lines over the configured 100-column limit.
- The actual PySide6 window, pynput hooks, and synthetic mouse input were not smoke-tested because PySide6 and pynput are absent in this environment and dependencies could not be downloaded.

## Known risks and limitations
- `pynput` global hooks and synthetic input can be restricted by Wayland compositors, macOS Accessibility permissions, Windows security boundaries, endpoint protection, or remote desktop policies. The README contains platform notes; actual machine-specific permission checks remain manual.
- A click sequence stores absolute desktop coordinates. If a monitor is removed, rearranged, or resized, points no longer on a current display are skipped rather than remapped. The user should re-record the sequence after changing display layouts. Mixed per-monitor DPI scaling can still differ between Qt logical coordinates and OS input coordinates and needs validation on real hardware.
- The recording listener captures supported mouse button presses globally, but does not infer operating-system double-click gestures; quick consecutive recorded clicks remain separate single-click actions with their recorded delays.
- There is no elevated-privilege mode, stealth behavior, network automation, anti-cheat bypass, CAPTCHA interaction, or service-rule evasion.
- Remote GitHub repository creation is complete; the repository is ready for CI verification and follow-up work.
