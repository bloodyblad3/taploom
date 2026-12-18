# Taploom — engineering and release checklist

> Release goal: publish transparent, open source code on GitHub and produce a tested, ready-to-run Windows x64 `Taploom.exe`. Visual redesign is intentionally deferred until functional and release work is complete.

## 0. Baseline audit
- [x] Confirm current application architecture and dependency choices.
- [x] Confirm the application does not auto-start automation and has no network automation.
- [x] Confirm core click runner can be tested with a fake input backend.
- [x] Review scenario/config persistence, hotkey lifecycle, screen geometry, shutdown, accessibility, privacy, and packaging.
- [x] Read and reconcile against the current GitHub `main` head before each remote commit; local GUI testing remains unavailable in this environment.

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
- [x] Document Wayland/X11, macOS Accessibility/Input Monitoring, Windows integrity-level, and remote-desktop constraints.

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
- [x] Add accessible names for interactive controls and exercise focusable controls in the offscreen UI tests.
- [ ] Complete a manual keyboard-only tab-order and focus-visibility pass on Windows.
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
- [x] Build the EXE on a Windows x64 runner (PyInstaller is not a cross-compiler).
- [x] Execute the generated frozen EXE smoke test on the Windows runner.
- [x] Publish `Taploom.exe`, a portable ZIP, and SHA-256 checksums as workflow artifacts (30-day retention).
- [ ] Publish the same files as GitHub Release assets on version tags.
- [x] Download the artifact and verify both ZIP integrity checks, embedded SHA-256, and PE AMD64/PE32+ metadata.
- [ ] Perform a real Windows desktop smoke test before calling the product release-ready.
- [x] Document unsigned-build SmartScreen warnings and future code-signing requirement; never instruct users to bypass security controls.

## 6. CI, quality, and release hygiene
- [x] Add a cross-platform Python 3.10–3.12 test matrix.
- [x] Update GitHub Actions to current supported action majors and remove deprecated Node runtime warnings.
- [x] Run Ruff, pytest, and bytecode compilation successfully in all six automatic Windows/Ubuntu matrix jobs.
- [ ] Run the separate macOS Python 3.10–3.12 job through `workflow_dispatch`; it is intentionally manual because hosted macOS runners remain queued on regular pushes.
- [x] Add GUI construction tests that use offscreen Qt and fake OS adapters.
- [x] Add and pass the Windows x64 build and frozen smoke-test job.
- [x] Verify the repository contains source, tests, docs, license, and build scripts, but no generated EXE/build cache/secrets.
- [x] Verify README setup instructions on Windows PowerShell and that Release download instructions are clear.
- [x] Verify the Windows build artifact and current application code point to tested commit `f34cab3` (the later `TODO.md` update is documentation-only).
- [ ] Tag a GitHub Release after third-party license notices are packaged and all target-platform checks are complete.

## 7. Release prerequisites and deferred work
- [x] Add third-party notices plus LGPLv3/GPLv3 and Python license documents to the source repository, frozen EXE data, and portable ZIP.
- [ ] Review LGPLv3 distribution/relinking requirements for the one-file PyInstaller package; decide whether the public release should use an onedir bundle.
- [ ] Complete the packaging-format decision after the LGPL relinking review; the current one-file build is a tested preview, not a legal compliance determination.
- [ ] Sign the Windows executable with a publisher certificate when one is available.

## 8. Known risks / deferred work
- Absolute desktop coordinates can change meaning after monitor rearrangement or DPI changes. The current safe behavior skips points outside the current screen rectangles; per-monitor DPI scaling still requires real-device verification.
- Global input hooks and synthetic clicks are subject to operating-system permissions and security boundaries. Wayland in particular may restrict global hooks.
- A currently executing OS-level click cannot be interrupted in the middle of the OS call. Stop is cooperative and takes effect at the next safe boundary.
- A one-file PyInstaller EXE may trigger reputation/SmartScreen warnings because it is unsigned. Signing is a separate release engineering task requiring a certificate.
- The current GitHub Actions artifact is a tested build preview, not a version-tagged GitHub Release. Its artifact retention expires on 2027-01-17.
- The current environment is Linux without PySide6, pynput, PyInstaller, or outbound network access. Real Windows packaging must therefore be performed and validated on a GitHub-hosted Windows runner, not claimed as a local Windows build.
- Final visual redesign, app icon, signed installer, auto-updates, telemetry, cloud sync, and native OS-specific backends are out of scope for the first portable build.

## Validation log

### Existing GitHub CI baseline
- Commit `e55c0c4`: full 9-job matrix passed (Ubuntu, Windows, macOS × Python 3.10–3.12), each job ran Ruff, pytest (39 tests), and compileall.
- Commit `5a5a19e`: 8 of 9 jobs completed successfully; the final macOS 3.10 job was cancelled by the runner. The follow-up pass adds transactional hotkey tests and a Qt UI smoke suite.

### Release-hardening CI and Windows artifact (`f34cab3`, 2026-12-18)
- CI run `50370191355`: completed successfully; all six Windows/Ubuntu combinations (Python 3.10–3.12) passed Ruff, pytest, and compileall. The optional macOS job was skipped on push by design.
- Windows build run `50370191334`: successful. PyInstaller built the one-file EXE, the frozen EXE `--smoke-test` passed, and artifact `17258149941` was uploaded and downloaded.
- Downloaded artifact SHA-256: `d63f7d4811331fde5cf8c5f6494cf1cfd3d56cc2f16425e2f61a68cf03051966` (workflow artifact ZIP).
- EXE size: 50,345,988 bytes. SHA-256: `7c7a35730b1b836ac2731b05282bec28080032ce13ced414a27fa19016a6da3a`.
- Portable ZIP size: 50,031,677 bytes. SHA-256: `3aeaa40edf67dbe9d5f97d2caba1b0bc16794d9bb4ba359d4e81c389502953b0`.
- Both ZIP layers passed CRC checks. The portable ZIP includes EXE, README, MIT license, third-party notices, LGPLv3/GPLv3/Python license texts, and SHA-256. The executable is PE32+ AMD64. Artifact retention expires 2027-01-17.
- No real mouse/keyboard injection or physical desktop session was tested.
- Windows build run `50369304306`: successful. The pinned build ran Ruff, pytest, compileall, PyInstaller, and the frozen EXE `--smoke-test`; artifact `17259466263` was downloaded and inspected.
- CI run `50369304212`: all six automatic Windows/Ubuntu jobs passed; Ubuntu 3.12 reported `66 passed in 1.37s`, with Ruff and compileall successful. The three macOS jobs were queued, so the workflow now runs those only on manual `workflow_dispatch`.
- EXE size: 50,345,098 bytes. SHA-256: `d63b0b90c3fd33d5f52cfc3f0b4558802bf63344c715aad200d71ced6b51a0f2`.
- Portable ZIP size: 50,031,133 bytes. SHA-256: `8aa3a9dca83f35f0bdcf60f1fb89acc41f282587b8142fb77ab1cb68e0cbe328`.
- Both ZIP layers passed CRC checks. The portable ZIP contains README, MIT project license, third-party notices, LGPLv3/GPLv3/Python license texts, EXE, and its checksum. The EXE digest matched `SHA256SUMS.txt`; PE metadata is AMD64/PE32+.
- Artifact retention expires 2027-01-17. The repository `main` head at the time of this validation is `88b9a1695ba33b4e20a4adf75de4ea93dacb5618`.
- The Windows check is an offscreen/fake-adapter smoke test. No real mouse/keyboard injection or physical desktop session was tested.

### Release-hardening CI and Windows artifact (`5cf3eda`, 2026-12-18)
- CI run `50367360153`: all six completed Windows/Ubuntu jobs passed Ruff, pytest, and compileall. The three macOS jobs (Python 3.10–3.12) remained queued at the last check; the full nine-job matrix is not yet complete.
- Ubuntu 3.12 reported `66 passed in 1.08s`; the full Qt offscreen UI test module executed on CI.
- Windows build run `50367360583`: completed successfully. PyInstaller built `Taploom.exe`, ran `--smoke-test`, and uploaded artifact `17256858966`.
- Executable size: 50,325,695 bytes. SHA-256: `0e20f1406f105334f38f0a492576bd124b668d891d09aa2b80d7cb849783452f`.
- Downloaded archive and portable ZIP both passed ZIP CRC checks. Embedded EXE digest matched; PE machine is AMD64 (`0x8664`) with PE32+ optional header (`0x20b`).
- This is a Windows CI/offscreen smoke test. No real keyboard/mouse injection or physical desktop session was tested.

### This release-hardening pass (local, before GitHub CI)
- `python -m pytest -ra`: 59 passed, 1 skipped. The skipped module is the Qt UI smoke suite because PySide6 is not installed in this Linux execution environment; the Windows build runner and cross-platform CI install it.
- `python -m compileall -q taploom tests`: passed.
- `git diff --check`: passed.
- The workflow is configured to run the real frozen Windows EXE with `--smoke-test`, package a portable ZIP, and publish SHA-256. This still needs a successful hosted Windows run before the executable can be called verified.
- Real mouse/keyboard hooks, accessibility permissions, mixed-DPI multi-monitor behavior, and a manual Windows desktop session remain hardware/OS checks.
### Size optimization experiment — PySide6-Essentials
- Replaced the full `PySide6` meta-package with the official `PySide6-Essentials` distribution in runtime and Windows build requirements. The app imports only QtCore, QtGui, and QtWidgets.
- Added a build-time guard to assert the Addons, Pdf, and WebEngine distributions are absent and the required Qt modules import successfully.
- The next Windows artifact is the measured comparison; do not claim a size reduction until its exact EXE size and frozen smoke-test result are known.

### Additional size experiment
- [x] Replace full `PySide6` meta-package with `PySide6-Essentials` and verify only Core/Gui/Widgets are needed.
- [ ] Test a one-file spec that omits the optional `opengl32sw.dll` software OpenGL renderer; Taploom is a Qt Widgets-only app and does not use OpenGL/Qt Quick. Keep the renderer if native Windows checks fail or compatibility testing shows it is needed.
- [x] Fix the Qt dependency guard to normalize distribution names (`_` and `-`) before comparing PySide6 Essentials against Addons/PDF/WebEngine.
- [ ] Compare exact EXE and portable ZIP sizes, then keep only optimizations that pass the frozen smoke test and runtime checks.
