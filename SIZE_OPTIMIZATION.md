# Taploom — executable size and startup optimization

Goal: make Taploom as small as practical and quick to open without removing mouse automation, global hotkeys, click recording, scenario management, translations, or Qt Widgets functionality. Every candidate must pass automated checks and a reproducible Windows build.

## Verified baseline and progress

| Build | EXE / archive size | Median startup |
|---|---:|---:|
| Previous verified EXE baseline | 50,345,988 bytes | not measured |
| Current standard one-file EXE | 33,871,473 bytes | — |
| One-file full benchmark candidate | 33,872,166 bytes | 1,709.43 ms |
| One-folder full portable ZIP | 34,909,333 bytes | 234.60 ms |
| One-folder minimal-Qt ZIP | 28,659,238 bytes | 240.95 ms |
| One-file + UPX 5.3.1, earlier successful run | 30,381,557 bytes | 2,085.98 ms |

The pynput collection reduction cut the standard executable by 16,474,515 bytes (32.72%) compared with the previous baseline. The current standard one-file build passed the Windows frozen smoke test.

The full one-folder package starts about 7.29 times faster than the one-file package in the latest same-runner comparison. The minimal-Qt one-folder package is 6,250,095 bytes (17.91%) smaller than the full one-folder ZIP, while its measured median startup is only 6.35 ms (2.71%) slower. The five-sample timings overlap; there is no evidence of a meaningful startup regression from these exclusions.

The minimal-Qt build removed 104 collected files totaling 18,693,580 source bytes. It excludes unused QtNetwork/TLS binaries and non-Russian Qt translations. The three Russian Qt translation files are retained. Source inspection found no imports of QtNetwork or QNetwork.

UPX reduced the one-file executable by 3,489,978 bytes (about 10.30%) in an earlier successful one-file experiment, but increased median startup by 252.37 ms (about 13.76%) compared with that experiment's uncompressed one-file candidate. Keep UPX disabled in the default build. A later repeat run exposed a benchmark-script mode-reset bug, which is being corrected separately; it did not invalidate the earlier successful UPX measurement.

## Findings

- Runtime already uses PySide6-Essentials, avoiding Addons, PDF, and WebEngine.
- The spec excludes opengl32sw.dll, an unused software OpenGL renderer for this Qt Widgets application.
- Broad pynput collection was replaced by four explicit Windows backend modules.
- Source imports use QtCore, QtGui, and QtWidgets; no project source imports QtNetwork/QNetwork.
- The full collected package contained 99 Qt translation files (7,125,049 source bytes). The minimal profile keeps the Russian Qt resources and drops other locales.
- The full package also collected QtNetwork, its TLS plugins, and OpenSSL DLLs from the Windows build environment despite no direct QtNetwork use. The minimal candidate removes these; the offscreen frozen smoke test passed.
- Startup figures measure process start through actual MainWindow construction, show, Qt event processing, and close using fake OS adapters. They do not include real global hotkey registration, physical clicks, or Windows compositor latency. Treat them as controlled packaging comparisons, not guaranteed user-machine timings.
- UPX 5.3.1 was downloaded from its official Win64 release archive and checked against SHA-256 9ff51d1646153b33e8c595b02a4f042fe76be6e7f0abcb752918373ac1f9af04.

## Checklist

- [x] Audit dependencies, PyInstaller spec, build script, workflow, and previous artifact.
- [x] Confirm PySide6-Essentials is already used.
- [x] Confirm unused software OpenGL renderer is excluded.
- [x] Narrow pynput collection to four Windows backend modules.
- [x] Add frozen-runtime import checks without starting OS hooks.
- [x] Simplify the build environment guard.
- [x] Run Ruff, pytest, compileall, Windows build, and frozen smoke test.
- [x] Measure exact one-file size against the previous baseline.
- [x] Compare one-file and one-folder startup medians across five warm trials.
- [x] Verify the UPX archive checksum and a successful UPX frozen smoke test.
- [x] Generate a report of the largest binaries and data files.
- [x] Build the minimal-Qt one-folder candidate and pass its offscreen frozen smoke test.
- [x] Measure the minimal-Qt package size and startup against the full one-folder package.
- [ ] Run native Windows platform-plugin smoke tests on the full and minimal folder candidates.
- [ ] Build and compare the minimal-Qt one-file candidate.
- [ ] Repeat the UPX measurement after correcting the one-file mode reset.
- [ ] Inspect additional optional image/style/touch plugins before excluding any more Qt components.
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

- Windows x64, Python 3.12.10.
- PyInstaller 6.22.3.
- PySide6-Essentials 6.12.1.
- Previous EXE: 50,345,988 bytes.
- Current standard one-file EXE: 33,871,473 bytes.
- Baseline portable ZIP: 50,031,677 bytes.
