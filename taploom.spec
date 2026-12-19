# -*- mode: python ; coding: utf-8 -*-
"""Taploom Windows build.

Set TAPLOOM_BUILD_MODE=onedir to create a standalone folder build for
startup benchmarking. The default remains the distributable one-file EXE.
"""

import os
from pathlib import Path

from PyInstaller.building.datastruct import TOC

build_mode = os.environ.get("TAPLOOM_BUILD_MODE", "onefile").casefold()
if build_mode not in {"onefile", "onedir"}:
    raise ValueError(f"Unsupported TAPLOOM_BUILD_MODE: {build_mode}")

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


def write_bundle_report() -> None:
    lines = [
        "Taploom PyInstaller bundle analysis",
        f"Build mode: {build_mode}",
        "",
    ]
    for title, entries in (("Largest collected binaries", a.binaries), ("Largest data files", a.datas)):
        rows = []
        for name, source, typecode in entries:
            source_path = Path(source)
            try:
                size = source_path.stat().st_size if source_path.is_file() else 0
            except OSError:
                size = 0
            rows.append((size, name, typecode, str(source_path)))
        lines.append(title)
        for size, name, typecode, source in sorted(rows, reverse=True)[:50]:
            lines.append(f"{size:>12} bytes  {typecode:<3}  {name}  <-  {source}")
        lines.append("")
    report_path = Path("build/bundle-analysis.txt")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")


write_bundle_report()
pyz = PYZ(a.pure)

exe_options = {
    "name": "Taploom",
    "debug": False,
    "bootloader_ignore_signals": False,
    "strip": False,
    "upx": True,
    "upx_exclude": [],
    "runtime_tmpdir": None,
    "console": False,
    "disable_windowed_traceback": False,
    "argv_emulation": False,
    "target_arch": None,
    "codesign_identity": None,
    "entitlements_file": None,
    "version": "scripts/windows_version.txt",
}

if build_mode == "onedir":
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, **exe_options)
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=True,
        upx_exclude=[],
        name="Taploom",
    )
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], **exe_options)
