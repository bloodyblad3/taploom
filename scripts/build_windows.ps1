$ErrorActionPreference = "Stop"

function Invoke-Checked {
    param(
        [Parameter(Mandatory = $true)][string]$Description,
        [Parameter(Mandatory = $true)][scriptblock]$Command
    )
    Write-Host "==> $Description"
    & $Command
    if ($LASTEXITCODE -ne 0) {
        throw "$Description failed with exit code $LASTEXITCODE"
    }
}

$root = (Get-Location).Path
Invoke-Checked "Install pinned build dependencies" { python -m pip install -r requirements-build.txt }
Invoke-Checked "Install Taploom package" { python -m pip install --no-deps . }
Invoke-Checked "Verify minimal Qt runtime and Windows pynput backends" { python -c "import importlib.metadata as m; names={d.metadata.get('Name', '').lower().replace('_', '-') for d in m.distributions()}; assert 'pyside6-essentials' in names, f'PySide6-Essentials missing: {names}'; extras={'pyside6-addons', 'pyside6-pdf', 'pyside6-webengine'}; assert not (names & extras), f'Unexpected full Qt components installed: {names & extras}'; from PySide6.QtCore import QTimer; from PySide6.QtGui import QGuiApplication; from PySide6.QtWidgets import QApplication; import pynput.keyboard._win32, pynput.mouse._win32, pynput._util.win32, pynput._util.win32_vks; print('Minimal Qt runtime and Windows pynput backends OK')" }
Invoke-Checked "Run Ruff" { python -m ruff check . }
Invoke-Checked "Run tests" { python -m pytest }
Invoke-Checked "Compile source and tests" { python -m compileall -q taploom tests }

Invoke-Checked "Build one-file executable with the size-optimized spec" { python -m PyInstaller --clean --noconfirm taploom.spec }
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed with exit code $LASTEXITCODE"
}

$exe = Join-Path $root "dist/Taploom.exe"
if (-not (Test-Path $exe)) {
    throw "Expected executable was not created: $exe"
}

$env:QT_QPA_PLATFORM = "offscreen"
& $exe --smoke-test
if ($LASTEXITCODE -ne 0) {
    throw "Frozen executable smoke test failed with exit code $LASTEXITCODE"
}

$packageDir = Join-Path $root "dist/package"
if (Test-Path $packageDir) {
    Remove-Item $packageDir -Recurse -Force
}
New-Item -ItemType Directory -Path $packageDir -Force | Out-Null
Copy-Item $exe $packageDir
Copy-Item (Join-Path $root "README.md") $packageDir
Copy-Item (Join-Path $root "LICENSE") $packageDir
Copy-Item (Join-Path $root "THIRD_PARTY_NOTICES.md") $packageDir
Copy-Item (Join-Path $root "LICENSES") $packageDir -Recurse

$exeHash = (Get-FileHash -Path $exe -Algorithm SHA256).Hash.ToLowerInvariant()
"$exeHash  Taploom.exe" | Set-Content -Path (Join-Path $packageDir "SHA256SUMS.txt") -Encoding ascii

$zipPath = Join-Path $root "dist/Taploom-Windows-x64.zip"
if (Test-Path $zipPath) {
    Remove-Item $zipPath -Force
}
Compress-Archive -Path (Join-Path $packageDir "*") -DestinationPath $zipPath -CompressionLevel Optimal

$zipHash = (Get-FileHash -Path $zipPath -Algorithm SHA256).Hash.ToLowerInvariant()
@(
    "$exeHash  Taploom.exe"
    "$zipHash  Taploom-Windows-x64.zip"
) | Set-Content -Path (Join-Path $root "dist/SHA256SUMS.txt") -Encoding ascii

Write-Host "Taploom Windows x64 build and frozen smoke test passed."
Write-Host "EXE: $exe"
Write-Host "EXE SHA256: $exeHash"
Write-Host "ZIP: $zipPath"
Write-Host "ZIP SHA256: $zipHash"
