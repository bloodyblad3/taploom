# -*- mode: python ; coding: utf-8 -*-
"""Taploom Windows one-file build.

Taploom uses Qt Widgets with the raster paint engine. It does not use QOpenGLWidget,
Qt Quick, or another OpenGL API, so PyInstaller's optional software OpenGL renderer
is excluded to avoid shipping an unused 20 MiB DLL.
"""

from pathlib import Path

from PyInstaller.building.datastruct import TOC
from PyInstaller.utils.hooks import collect_submodules

a = Analysis(
    ["taploom/__main__.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("LICENSE", "."),
        ("README.md", "."),
        ("THIRD_PARTY_NOTICES.md", "."),
        ("LICENSES/LGPL-3.0.txt", "licenses"),
        ("LICENSES/GPL-3.0.txt", "licenses"),
        ("LICENSES/Python-3.12-LICENSE.txt", "licenses"),
    ],
    hiddenimports=[
        "pynput.keyboard._win32",
        "pynput.mouse._win32",
        "pynput._util.win32",
        "pynput._util.win32_vks",
        *collect_submodules("pynput"),
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

excluded_binaries = {"opengl32sw.dll"}
before_count = len(a.binaries)
a.binaries = TOC(
    entry
    for entry in a.binaries
    if Path(entry[0].replace("\\", "/")).name.casefold() not in excluded_binaries
)
removed = before_count - len(a.binaries)
print(f"Taploom: removed optional software OpenGL binaries: {removed}")

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Taploom",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version="scripts/windows_version.txt",
)
