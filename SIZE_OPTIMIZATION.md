# Taploom — executable size and startup optimization

Goal: make Taploom as small as practical and quick to open without removing mouse automation, global hotkeys, click recording, scenario management, translations, or Qt Widgets functionality. Every candidate must pass automated checks and a reproducible Windows build.

## Verified baseline and progress

| Build | EXE / archive size | Median startup |
|---|---:|---:|
| Previous verified EXE baseline | 50,345,988 bytes | not measured |
| Current standard one-file EXE | 33,872,839 bytes | — |
| One-file benchmark candidate | 33,871,535 bytes | 1,833.61 ms |
| One-folder portable ZIP | 34,909,055 bytes | 349.14 ms |
| One-file + UPX 5.3.1 | 30,381,557 bytes | 2,085.98 ms |

The pynput collection reduction cut the standard executable by 16,473,149 bytes (32.72%) compared with the previous baseline. The current standard one-file build passed the Windows frozen smoke test.

The one-folder ZIP is 1,037,520 bytes (about 3.06%) larger than the one-file benchmark candidate, but its measured median startup was 5.25 times faster (about 81% less elapsed time). The benchmark ran five trials per candidate after a warm-up on the same hosted Windows runner.

UPX reduced the one-file executable by 3,489,978 bytes (about 10.30%), but increased median startup by 252.37 ms (about 13.76%) compared with uncompressed one-file. Keep UPX disabled in the default build: its smaller file came with slower startup.

## Findings

- Runtime already uses PySide6-Essentials, avoiding Addons, PDF, and WebEngine.
- The spec excludes opengl32sw.dll, an unused software OpenGL renderer for this Qt Widgets application.
- Broad pynput collection was replaced by four explicit Windows backend modules.
- Source imports use QtCore, QtGui, and QtWidgets; no project source imports QtNetwork/QNetwork.
- The PyInstaller report contains 46 large Qt translation files listed in the top data entries, totaling at least about 6.8 MB of source files beyond the retained Russian translation. The app has its own English/Russian UI strings.
- The current analysis also shows QtNetwork, QtNetwork plugins, and OpenSSL DLLs coming into the collected bundle despite no direct QtNetwork use. Their exclusion is being tested as an isolated candidate only.
- Startup figures measure process start through actual MainWindow construction, show, Qt event processing, and close using fake OS adapters. They do not include real global hotkey registration, physical clicks, or Windows compositor latency. Treat them as controlled packaging comparisons, not guaranteed user-machine timings.
- UPX 5.3.1 was downloaded from its official Win64 release archive and checked against SHA-256 9ff51d1646153b33e8c595b02a4f042fe76be6e7f0abcb752918373ac1f9af04; its build and frozen smoke test passed.

## Checklist

- [x] Audit dependencies, PyInstaller spec, build script, workflow, and previous artifact.
- [x] Confirm PySide6-Essentials is already used.
- [x] Confirm unused software OpenGL renderer is excluded.
- [x] Narrow pynput collection to four Windows backend modules.
- [x] Add frozen-runtime import checks without starting OS hooks.
- [x] Simplify the build environment guard.
- [x] Run Ruff, pytest, compileall, Windows build, and frozen smoke test.
- [x] Measure exact one-file size against the previous baseline.
- [x] Compare one-file, one-folder, and UPX startup medians across five warm trials.
- [x] Verify the UPX archive checksum and frozen smoke test.
- [x] Generate a report of the largest binaries and data files.
- [ ] Test a minimal Qt build retaining Russian Qt translations while excluding unrelated translations and unused QtNetwork/TLS components.
- [ ] Compare minimal Qt candidate size and startup against the full one-folder package.
- [ ] Inspect possible environment-contaminated DLLs from MySQL/JDK before removing any further.
- [ ] Evaluate pyside6-deploy/Nuitka as a separate measured alternative.
- [ ] Review distribution and LGPL relinking requirements before choosing a release format.

## Measurement rules

- Startup benchmark is process-start to successful construction/show/event-processing of the actual MainWindow. It includes the PyInstaller bootloader, one-file extraction (when applicable), Python/PySide imports, and UI construction.
- The benchmark injects fake mouse and hotkey adapters and does not install global OS hooks or perform physical clicks.
- Run multiple trials on the same Windows runner and compare medians; never claim faster startup based on a single run.
- Record EXE bytes, raw folder bytes, and portable ZIP bytes separately.
- Keep the normal release build independent of experimental UPX and Qt exclusion outputs until the candidates are reviewed.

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
- Current standard one-file EXE: 33,872,839 bytes.
- Baseline portable ZIP: 50,031,677 bytes.
