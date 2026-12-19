# Taploom — executable size and startup optimization

Goal: make Taploom as small as practical and quick to open without removing mouse automation, global hotkeys, click recording, scenario management, translations, or Qt Widgets functionality. Every candidate must pass automated checks and a reproducible Windows build.

## Verified baseline and progress

| Build | EXE size | Difference vs baseline |
|---|---:|---:|
| Previous verified build | 50,345,988 bytes | — |
| Current one-file build (3a46b4d) | 33,871,361 bytes | −16,474,627 bytes (−32.72%) |

Current EXE SHA-256: 01e257b67ae0a8c03e5f79861949b78095674ca3492f8677572b48c23a1c9cf9.

The reduction came from replacing broad collection of all pynput submodules with the four required Windows backend modules. The frozen smoke test verifies their imports without starting system-wide hooks.

## Findings

- Runtime already uses PySide6-Essentials, avoiding Addons, PDF, and WebEngine.
- The spec excludes opengl32sw.dll, an unused software OpenGL renderer for this Qt Widgets application.
- The one-file build is 32.72% smaller than the previous verified EXE.
- PyInstaller one-file mode extracts bundled support files into a temporary directory on each launch. Its documentation notes that this makes it slower to start than one-folder mode.
- The main window currently registers global hotkeys during construction. This is a candidate for a later, measured startup optimization; do not defer it until its effect on hotkey availability is tested.
- UPX is not installed by the standard build. Its effect on size and launch latency must be measured separately.

## Checklist

- [x] Audit dependencies, PyInstaller spec, build script, workflow, and prior artifact.
- [x] Confirm PySide6-Essentials is already used.
- [x] Confirm unused software OpenGL renderer is excluded.
- [x] Narrow pynput collection to four Windows backend modules.
- [x] Add frozen-runtime import checks without starting OS hooks.
- [x] Simplify the build environment guard.
- [x] Run CI, Ruff, pytest, compileall, Windows build, and frozen smoke test.
- [x] Measure exact new one-file size against the previous verified build.
- [x] Add a repeatable startup benchmark mode that constructs and shows the real Qt window with fake OS adapters.
- [ ] Compare one-file and one-folder package size and startup latency on the same Windows runner.
- [ ] Run a pinned, checksum-verified UPX build and measure its size and startup latency.
- [ ] Inspect the largest remaining binaries and collected data files.
- [ ] Evaluate only proven-safe exclusions for unused Qt components/plugins.
- [ ] Evaluate pyside6-deploy/Nuitka as a separate measured alternative.
- [ ] Review distribution and LGPL relinking requirements before choosing a release format.

## Measurement rules

- Startup benchmark is process-start to successful construction/show/event-processing of the actual MainWindow. It includes the PyInstaller bootloader, one-file extraction (when applicable), Python/PySide imports, and UI construction.
- The benchmark injects fake mouse/hotkey adapters and does not install global OS hooks or perform physical clicks. It is a controlled comparison of packaging/UI startup, not a full hardware integration test.
- Run multiple trials on the same Windows runner and compare medians; never claim faster startup based on a single run.
- Record EXE bytes and portable ZIP bytes separately. A compressed ZIP and an uncompressed onedir folder are not comparable to the single EXE by raw folder size.
- Keep the normal release build independent of experimental UPX/onedir outputs until the results are reviewed.

## Guardrails

- Do not remove Qt platform integration plugins needed for a Windows GUI.
- Do not remove pynput hooks or Qt libraries based on assumptions.
- Do not claim a size or speed improvement before recording artifact bytes and startup timings.
- Keep the previous verified artifact until a new candidate passes its tests.
- Never let an experimental UPX failure invalidate the normal release build.
- No official release/tag until packaging and licensing checks are complete.

## Environment

- Windows x64, Python 3.12.
- PyInstaller 6.22.3.
- PySide6-Essentials 6.12.1.
- Previous EXE: 50,345,988 bytes.
- Previous portable ZIP: 50,031,677 bytes.
