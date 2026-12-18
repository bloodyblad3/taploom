# Taploom — executable size optimization checklist

Goal: reduce the Windows x64 distribution without removing required automation, hotkeys, recording, scenarios, translations, or Qt Widgets functionality. Keep only optimizations that pass tests and a measured Windows build.

## Findings

- Baseline EXE: 50,345,098 bytes (about 48 MiB).
- Runtime already uses PySide6-Essentials, avoiding Addons, PDF, and WebEngine.
- The spec already excludes opengl32sw.dll, an unused software OpenGL renderer for this Qt Widgets application.
- The spec broadly collected all pynput submodules even though the Windows backend modules are explicitly known. This pass narrows collection to those Windows modules and checks them in the frozen executable.
- The preceding build failed in its environment guard before PyInstaller ran, so it produced no artifact. The guard is simplified to check installed distribution names and actual imports.
- UPX is not installed by the current workflow. PyInstaller only applies UPX when it finds the executable; upx=True does not install it.

## Checklist

- [x] Audit runtime dependencies, PyInstaller spec, build script, workflow, and previous artifact size.
- [x] Confirm PySide6-Essentials is already used.
- [x] Confirm unused software OpenGL renderer is excluded.
- [x] Narrow pynput collection to four Windows backend modules.
- [x] Add frozen-runtime import checks without starting OS hooks.
- [x] Simplify the build environment guard.
- [ ] Run Ruff, pytest, and compileall in CI.
- [ ] Run Windows PyInstaller build and frozen smoke test.
- [ ] Compare exact EXE/ZIP size against the 50,345,098-byte baseline.
- [ ] Inspect largest remaining binaries and Qt plugins; remove only proven-unused components.
- [ ] Test UPX separately with a pinned version and verify logs, size, and runtime stability.
- [ ] Evaluate pyside6-deploy/Nuitka as a separate measured alternative.
- [ ] Review onedir packaging separately for LGPL relinking requirements.
- [ ] Update release documentation only after a successful measured build.

## Guardrails

- Do not remove Qt platform integration plugins needed for a Windows GUI.
- Do not remove pynput hooks or Qt libraries based on assumptions.
- Do not claim a size improvement before recording artifact bytes.
- Keep the previous verified artifact until the new build passes.
- No official release/tag until packaging and licensing checks are complete.

## Baseline

- EXE: 50,345,098 bytes.
- Portable ZIP: 50,031,133 bytes.
- Windows runner, Python 3.12, PyInstaller 6.22.3, PySide6-Essentials 6.12.1.
