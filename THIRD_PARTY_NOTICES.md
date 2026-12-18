# Third-party notices

Taploom's original source code is licensed under the MIT License; see [LICENSE](LICENSE). That license does not replace or override the licenses of third-party components bundled with the Windows executable.

## Main components in the Windows build

| Component | Version used for the build | License information |
|---|---:|---|
| Python runtime | 3.12 | Python Software Foundation License Version 2; the CPython 3.12 license document is included as [LICENSES/Python-3.12-LICENSE.txt](LICENSES/Python-3.12-LICENSE.txt). |
| PySide6-Essentials / Shiboken6 and Qt for Python | 6.12.1 | Qt for Python Community Edition is offered under LGPLv3/GPLv3 terms, with a separate commercial license option. See [Qt for Python licensing](https://doc.qt.io/qtforpython-6/) and [PySide6 on PyPI](https://pypi.org/project/PySide6/). |
| pynput | 1.8.2 | GNU Lesser General Public License v3 (LGPLv3); see [pynput on PyPI](https://pypi.org/project/pynput/). |

The LGPLv3 additional-permissions text is included as [LICENSES/LGPL-3.0.txt](LICENSES/LGPL-3.0.txt), and the incorporated GNU GPLv3 text is included as [LICENSES/GPL-3.0.txt](LICENSES/GPL-3.0.txt). Both license texts and the Python license document are copied into the frozen EXE data and the Windows portable ZIP. The upstream project pages remain authoritative for the exact terms and notices of each dependency.

## Build tooling

PyInstaller 6.22.3 is used at build time. Its license is GPL-2.0-or-later with a Bootloader Exception; the exception permits distributing executables produced from application source under the application's chosen license, subject to the licenses of bundled dependencies. See the [official PyInstaller license explanation](https://pyinstaller.org/en/stable/license.html).

## Important

This file records the main components and license references for the current build; it is not a complete machine-generated SBOM or legal opinion. Before publishing a versioned binary release, verify the exact files included in the bundle and the LGPL requirements for the selected packaging mode, including the user's ability to replace or relink LGPL-covered libraries. Do not assume that Taploom's MIT license changes third-party license obligations.
