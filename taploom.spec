# -*- mode: python ; coding: utf-8 -*-
"""Taploom Windows build.

Set TAPLOOM_BUILD_MODE=onedir to create a standalone folder build.
Set TAPLOOM_EXPERIMENT_MINIMAL_QT=1 to test a smaller Qt-only dependency set.
The default remains the normal one-file executable.
"""

import os
from pathlib import Path

from PyInstaller.building.datastruct import TOC

build_mode = os.environ.get("TAPLOOM_BUILD_MODE", "onefile").casefold()
if build_mode not in {"onefile", "onedir"}:
    raise ValueError(f"Unsupported TAPLOOM_BUILD_MODE: {build_mode}")

minimal_qt = os.environ.get("TAPLOOM_EXPERIMENT_MINIMAL_QT") == "1"
minimal_plugins = os.environ.get("TAPLOOM_EXPERIMENT_MINIMAL_PLUGINS") == "1"
build_variant = os.environ.get(
    "TAPLOOM_BUILD_VARIANT",
    f"{build_mode}-{'minimal-qt' if minimal_qt else 'full'}",
)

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

removed_items = []
if minimal_qt:
    optional_binary_names = {
        "qt6network.dll",
        "qtnetwork.pyd",
        "qopensslbackend.dll",
        "qschannelbackend.dll",
        "qcertonlybackend.dll",
        "qnetworklistmanager.dll",
        "libcrypto-3-x64.dll",
        "libssl-3-x64.dll",
    }

    kept_binaries = []
    for entry in a.binaries:
        name, source, _typecode = entry
        basename = Path(name.replace("\\", "/")).name.casefold()
        if basename in optional_binary_names:
            try:
                size = Path(source).stat().st_size
            except OSError:
                size = 0
            removed_items.append((name, size))
        else:
            kept_binaries.append(entry)
    a.binaries = TOC(kept_binaries)

    kept_data = []
    for entry in a.datas:
        name, source, _typecode = entry
        normalized_name = name.replace("\\", "/").casefold()
        basename = Path(normalized_name).name
        if normalized_name.startswith("pyside6/translations/") and basename.endswith(".qm"):
            if not basename.endswith("_ru.qm"):
                try:
                    size = Path(source).stat().st_size
                except OSError:
                    size = 0
                removed_items.append((name, size))
                continue
        kept_data.append(entry)
    a.datas = TOC(kept_data)

if removed_items:
    removed_bytes = sum(size for _name, size in removed_items)
    print(
        "Taploom experimental minimal Qt: removed "
        f"{len(removed_items)} files ({removed_bytes:,} source bytes)"
    )
    for name, size in sorted(removed_items, key=lambda item: item[1], reverse=True):
        print(f"  removed {size:>12,} bytes: {name}")
else:
    print("Taploom experimental minimal Qt: disabled; no optional Qt files removed")

if minimal_plugins:
    # These are not used by Taploom's current Qt Widgets UI.
    # Keep qwindows.dll for the real Windows desktop and qoffscreen.dll for smoke tests.
    optional_plugin_paths = {
        "pyside6/plugins/platforms/qdirect2d.dll",
        "pyside6/plugins/platforms/qminimal.dll",
        "pyside6/plugins/generic/qtuiotouchplugin.dll",
        "pyside6/plugins/iconengines/qsvgicon.dll",
        "pyside6/plugins/imageformats/qgif.dll",
        "pyside6/plugins/imageformats/qicns.dll",
        "pyside6/plugins/imageformats/qico.dll",
        "pyside6/plugins/imageformats/qjpeg.dll",
        "pyside6/plugins/imageformats/qsvg.dll",
        "pyside6/plugins/imageformats/qtga.dll",
        "pyside6/plugins/imageformats/qtiff.dll",
        "pyside6/plugins/imageformats/qwbmp.dll",
        "pyside6/plugins/imageformats/qwebp.dll",
        "pyside6/plugins/styles/qmodernwindowsstyle.dll",
        "pyside6/qt6svg.dll",
    }
    kept_binaries = []
    for entry in a.binaries:
        name, source, _typecode = entry
        normalized_name = name.replace("\\", "/").casefold()
        if normalized_name in optional_plugin_paths:
            try:
                size = Path(source).stat().st_size
            except OSError:
                size = 0
            removed_items.append((name, size))
        else:
            kept_binaries.append(entry)
    a.binaries = TOC(kept_binaries)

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
        f"Experimental minimal Qt: {minimal_qt}",
        f"Experimental minimal plugins: {minimal_plugins}",
        f"Build variant: {build_variant}",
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

    translations = []
    for name, source, _typecode in a.datas:
        normalized_name = name.replace("\\", "/").casefold()
        if normalized_name.startswith("pyside6/translations/") and normalized_name.endswith(".qm"):
            try:
                size = Path(source).stat().st_size
            except OSError:
                size = 0
            translations.append((size, name))
    lines.append("Qt translation payload")
    lines.append(f"Files: {len(translations)}")
    lines.append(f"Total source bytes: {sum(size for size, _name in translations)}")
    for size, name in sorted(translations, reverse=True):
        lines.append(f"{size:>12} bytes  {name}")

    report_path = Path("build") / f"bundle-analysis-{build_variant}.txt"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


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
