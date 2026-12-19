# Taploom — executable size and startup optimization

Goal: make Taploom as small as practical and quick to open without removing mouse automation, global hotkeys, click recording, scenario management, translations, or Qt Widgets functionality. Every candidate must pass automated checks and a reproducible Windows build.

## Verified baseline and progress

| Build | EXE / archive size | Median startup |
|---|---:|---:|
| Previous verified EXE baseline | 50,345,988 bytes | not measured |
| Current standard one-file EXE (release artifact) | 33,872,631 bytes | — |
| Full one-file benchmark candidate | 33,871,367 bytes | 2,300.00 ms |
| Minimal-Qt one-file candidate | 27,793,742 bytes | 1,868.97 ms |
| Full one-folder portable ZIP | 34,908,506 bytes | 386.13 ms |
| Minimal-Qt one-folder portable ZIP | 28,661,817 bytes | 403.86 ms |
| Full one-file + UPX 5.3.1 | 30,381,880 bytes | 3,317.08 ms |

The pynput collection reduction cut the standard executable by 16,473,357 bytes (32.72%) compared with the earlier verified baseline.

The minimal-Qt one-file candidate is 6,077,625 bytes (17.94%) smaller than the full one-file benchmark candidate. The minimal-Qt onedir ZIP is 6,246,689 bytes (17.90%) smaller than the full onedir ZIP.

The minimal-Qt onedir ZIP is only 868,075 bytes (3.12%) larger than the minimal-Qt one-file EXE, but its measured median startup is about 4.63 times faster (404 ms versus 1,869 ms). This is currently the best balance of download size and startup speed. After extraction, the onedir directory occupies about 68.8 MB.

The benchmark's latest five-run samples were noisy, with occasional outliers. Use the medians as controlled same-runner comparisons, not guarantees for every PC. The previous five-run benchmark also saw lower medians (about 241 ms for minimal onedir); absolute CI timing varies with runner load.

UPX succeeded when run in one-file mode, reducing the full EXE by about 10.3%, but increased the median startup to 3.32 seconds in the latest comparison. It is not enabled in the standard build.

## Findings

- Runtime already uses PySide6-Essentials, avoiding Addons, PDF, and WebEngine.
- The spec excludes opengl32sw.dll, an unused software OpenGL renderer for this Qt Widgets application.
- Broad pynput collection was replaced by four explicit Windows backend modules.
- Source imports use QtCore, QtGui, and QtWidgets; no project source imports QtNetwork/QNetwork.
- The PyInstaller report found 99 Qt translation files (7,125,049 source bytes). The minimal profile keeps the three Russian Qt resources and removes other locales.
- The minimal profile excludes QtNetwork, TLS plugins, and OpenSSL DLLs collected from the Windows build environment despite no direct QtNetwork use.
- The minimal profile removed 104 collected files (18,693,580 source bytes) and passed frozen smoke tests.
- Native qwindows UI smoke tests passed for full onedir, minimal-Qt onedir, and minimal-Qt one-file builds. These open and show the actual MainWindow on Windows using fake mouse/hotkey/recorder adapters; no system-wide hooks or physical clicks are started.
- UPX 5.3.1 was checksum-verified before its successful one-file experiment. It is slower on launch and remains disabled by default.
- A new controlled experiment now targets unused image-format, SVG, touch, alternate-platform, and unused-style plugins. It retains qwindows.dll and qoffscreen.dll and checks the real Windows platform plugin.

## Checklist

- [x] Audit dependencies, PyInstaller spec, build script, workflow, and previous artifact.
- [x] Confirm PySide6-Essentials is already used.
- [x] Exclude unused software OpenGL renderer.
- [x] Narrow pynput collection to four explicit Windows backend modules.
- [x] Add frozen-runtime import checks without starting OS hooks.
- [x] Run Ruff, pytest, compileall, Windows build, and frozen smoke test.
- [x] Measure one-file and one-folder candidates against the previous baseline.
- [x] Verify UPX archive checksum, build, and frozen smoke test; keep it out of default build.
- [x] Add native Windows UI smoke tests for full onedir, minimal onedir, and minimal one-file candidates.
- [x] Build and compare minimal-Qt one-folder and one-file candidates.
- [x] Fix benchmark artifact naming and retain per-profile bundle reports.
- [ ] Test removal of unused image-format, SVG, touch, alternate-platform, and unused-style plugins.
- [ ] Test UPX on the minimal one-folder candidate.
- [ ] Evaluate pyside6-deploy/Nuitka as a separate measured alternative.
- [ ] Review distribution and LGPL relinking requirements before publishing a new release format.

## Measurement rules

- Startup benchmark is process-start to successful construction/show/event-processing of the actual MainWindow. It includes the PyInstaller bootloader, one-file extraction (when applicable), Python/PySide imports, and UI construction.
- The benchmark injects fake mouse and hotkey adapters; it does not install global OS hooks or perform physical clicks.
- Native UI smoke tests use the real Windows qwindows platform plugin but still use fake system adapters.
- Run multiple trials on the same Windows runner and compare medians; runner load can produce outliers.
- Record EXE bytes, raw folder bytes, and portable ZIP bytes separately.
- Keep default release builds independent of experimental UPX and Qt exclusions until candidates pass their checks.

## Guardrails

- Always retain qwindows.dll for normal Windows GUI operation and qoffscreen.dll for the test smoke path.
- Do not remove pynput hooks or Qt libraries based on assumptions.
- Do not claim a size or speed improvement before recording exact artifact sizes and startup timings.
- Keep the previous verified artifact until a new candidate passes its tests.
- Never let an experimental UPX failure invalidate the normal release build.
- No official release/tag until packaging and licensing checks are complete.

## Environment

- Windows x64, Python 3.12.10.
- PyInstaller 6.22.3.
- PySide6-Essentials 6.12.1.
- Previous EXE: 50,345,988 bytes.
- Current standard one-file EXE: 33,872,631 bytes.
- Minimal Qt one-file experiment: 27,793,742 bytes.
- Minimal Qt onedir ZIP experiment: 28,661,817 bytes.
