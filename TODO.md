# Taploom — engineering and release checklist

> Release goal: publish transparent, open source code on GitHub and produce a tested, ready-to-run Windows x64 `Taploom.exe`. Visual redesign is intentionally deferred until functional and release work is complete.

## 0. Baseline audit
- [x] Confirm current application architecture and dependency choices.
- [x] Confirm the application does not auto-start automation and has no network automation.
- [x] Confirm core click runner can be tested with a fake input backend.
- [x] Review scenario/config persistence, hotkey lifecycle, screen geometry, shutdown, accessibility, privacy, and packaging.
- [ ] Keep a local clone synchronized with the latest GitHub `main` before making release changes.

## 1. Core execution and safety
- [x] Validate click interval, button, click type, and repeat bounds.
- [x] Provide conservative finite defaults and explicit infinite-mode confirmation.
- [x] Run click loops outside the UI thread.
- [x] Support pause, cooperative stop, emergency stop, and shutdown.
- [x] Cap scenario actions per run and validate each action.
- [x] Make pause/resume/stop state transitions race-resistant and covered by deterministic tests.
- [x] Verify that a paused run remains visibly marked as active.
- [x] Check stop behavior at the start, between actions, during a wait, and while paused.
- [x] Ensure backend errors transition the UI to a recoverable error state without leaking exception contents.
- [x] Add a clear explanation when system input is unavailable; never silently start a no-op backend.

## 2. Global hotkeys and system adapters
- [x] Parse and validate user-facing and canonical pynput hotkey strings.
- [x] Make hotkey replacement transactional: invalid/new hotkey registration must not silently disable the previous working emergency stop.
- [x] Test adapter start/stop/reconfiguration and listener startup failures with fakes.
- [ ] Verify supported key names and modifier combinations against pynput on Windows.
- [x] Re-check display bounds immediately before every recorded click.
- [x] Test negative-origin monitors, unplugged monitors, and changed geometry with a fake screen layout.
- [ ] Document Wayland/X11, macOS Accessibility/Input Monitoring, Windows integrity-level, and remote-desktop constraints.

## 3. Scenarios and local data
- [x] Version scenario JSON and validate action models.
- [x] Save atomically and skip corrupt scenarios in the scenario list.
- [x] Support list/load/rename/delete.
- [x] Add tests for invalid JSON shapes, malformed action fields, duplicate names, write failures, and path safety.
- [x] Store configuration, scenarios, and logs in conventional OS-specific user directories.
- [x] Verify preferences survive restart and corrupt preferences fall back safely.
- [x] Confirm logs never include screen coordinates, scenario contents, or raw exception messages.

## 4. User experience and accessibility (functional first)
- [x] Show ready/running/paused/completed/error states and progress.
- [x] Provide keyboard focus navigation and translated controls.
- [x] Support Russian and English and configurable 80–150% UI scaling.
- [x] Add headless Qt smoke tests for window construction, language changes, scale selection, default-ready state, and orderly close.
- [x] Add accessible names for action controls and verify tab order/focus visibility.
- [x] Keep the always-on-top running indicator visible while paused; make sure it never intercepts clicks.
- [x] Prevent editing click settings while a run is active, or define and test explicit apply-on-next-run behavior.
- [x] Improve operational feedback for unavailable hotkeys/recorder/input and scenario playback skips.
- [ ] Run a keyboard-only manual accessibility pass on Windows.
- [ ] Only after all functional/release tasks: refine visual design, spacing, typography, iconography, and branding.

## 5. Packaging and Windows release
- [x] Pin build dependencies and document the supported Python/build environment.
- [x] Add a Windows x64 PyInstaller one-file build configuration.
- [x] Include the correct PySide6 Qt platform plugins and pynput Windows hooks in the executable.
- [x] Add a non-interactive `--smoke-test` mode to validate that the frozen EXE can import Qt, construct the main window, and shut down without starting automation.
- [x] Add a Windows GitHub Actions build workflow, separate from the cross-platform test matrix.
- [ ] Build the EXE on a Windows runner (PyInstaller is not a cross-compiler).
- [ ] Execute the generated EXE smoke test on the Windows runner.
- [ ] Publish `Taploom.exe`, a portable ZIP, and SHA-256 checksums as workflow artifacts.
- [ ] Publish the same files as GitHub Release assets on version tags.
- [ ] Download the artifact from GitHub Actions and verify archive structure, checksum, and executable metadata.
- [ ] Perform a real Windows desktop smoke test before calling the product release-ready.
- [ ] Document unsigned-build SmartScreen warnings and future code-signing requirement; never instruct users to bypass security controls.

## 6. CI, quality, and release hygiene
- [x] Add a cross-platform Python 3.10–3.12 test matrix.
- [x] Update GitHub Actions to current supported action majors and remove deprecated Node runtime warnings.
- [ ] Run Ruff, full pytest suite, and bytecode compilation across all CI matrix jobs.
- [x] Add GUI construction tests that use offscreen Qt and fake OS adapters.
- [ ] Add build and smoke-test jobs for Windows x64.
- [ ] Verify the repository contains source, tests, docs, license, and build scripts, but no generated EXE/build cache/secrets.
- [x] Verify README setup instructions on Windows PowerShell and that Release download instructions are clear.
- [ ] Verify GitHub default branch and all artifacts point to the tested commit.
- [ ] Tag a release only after Windows build artifact and smoke test pass.

## 7. Known risks / deferred work
- Absolute desktop coordinates can change meaning after monitor rearrangement or DPI changes. The current safe behavior skips points outside the current screen rectangles; per-monitor DPI scaling still requires real-device verification.
- Global input hooks and synthetic clicks are subject to operating-system permissions and security boundaries. Wayland in particular may restrict global hooks.
- A currently executing OS-level click cannot be interrupted in the middle of the OS call. Stop is cooperative and takes effect at the next safe boundary.
- A one-file PyInstaller EXE may trigger reputation/SmartScreen warnings because it is unsigned. Signing is a separate release engineering task requiring a certificate.
- The current environment is Linux without PySide6, pynput, PyInstaller, or outbound network access. Real Windows packaging must therefore be performed and validated on a GitHub-hosted Windows runner, not claimed as a local Windows build.
- Final visual redesign, app icon, signed installer, auto-updates, telemetry, cloud sync, and native OS-specific backends are out of scope for the first portable build.

## Validation log

### Existing GitHub CI baseline
- Commit `e55c0c4`: full 9-job matrix passed (Ubuntu, Windows, macOS × Python 3.10–3.12), each job ran Ruff, pytest (39 tests), and compileall.
- Commit `5a5a19e`: 8 of 9 jobs completed successfully; the final macOS 3.10 job was cancelled by the runner. The follow-up pass adds transactional hotkey tests and a Qt UI smoke suite.

### This release-hardening pass (local, before GitHub CI)
- `python -m pytest -ra`: 59 passed, 1 skipped. The skipped module is the Qt UI smoke suite because PySide6 is not installed in this Linux execution environment; the Windows build runner and cross-platform CI install it.
- `python -m compileall -q taploom tests`: passed.
- `git diff --check`: passed.
- The workflow is configured to run the real frozen Windows EXE with `--smoke-test`, package a portable ZIP, and publish SHA-256. This still needs a successful hosted Windows run before the executable can be called verified.
- Real mouse/keyboard hooks, accessibility permissions, mixed-DPI multi-monitor behavior, and a manual Windows desktop session remain hardware/OS checks.