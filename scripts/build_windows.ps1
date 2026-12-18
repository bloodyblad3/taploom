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

Invoke-Checked "Install pinned build dependencies" { python -m pip install -r requirements-build.txt }
Invoke-Checked "Install Taploom package" { python -m pip install --no-deps . }
Invoke-Checked "Run Ruff" { python -m ruff check . }
Invoke-Checked "Run tests" { python -m pytest }
Invoke-Checked "Compile source and tests" { python -m compileall -q taploom tests }

$buildArgs = @(
    "--clean",
    "--noconfirm",
    "--onefile",
    "--windowed",
    "--name", "Taploom",
    "--collect-submodules", "pynput",
    "--hidden-import", "pynput.keyboard._win32",
    "--hidden-import", "pynput.mouse._win32",
    "--hidden-import", "pynput._util.win32",
    "--add-data", "LICENSE;.",
    "--add-data", "README.md;.",
    "--version-file", "scripts/windows_version.txt",
    "taploom/__main__.py"
)

python -m PyInstaller @buildArgs
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed with exit code $LASTEXITCODE"
}

$exe = Join-Path (Get-Location) "dist/Taploom.exe"
if (-not (Test-Path $exe)) {
    throw "Expected executable was not created: $exe"
}

$env:QT_QPA_PLATFORM = "offscreen"
& $exe --smoke-test
if ($LASTEXITCODE -ne 0) {
    throw "Frozen executable smoke test failed with exit code $LASTEXITCODE"
}

$hash = (Get-FileHash -Path $exe -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  Taploom.exe" | Set-Content -Path "dist/SHA256SUMS.txt" -Encoding ascii

$zipPath = Join-Path (Get-Location) "dist/Taploom-Windows-x64.zip"
if (Test-Path $zipPath) {
    Remove-Item $zipPath -Force
}
Compress-Archive -Path @(
    $exe,
    (Join-Path (Get-Location) "README.md"),
    (Join-Path (Get-Location) "LICENSE"),
    (Join-Path (Get-Location) "dist/SHA256SUMS.txt")
) -DestinationPath $zipPath -CompressionLevel Optimal

Write-Host "Taploom Windows x64 build passed."
Write-Host "EXE: $exe"
Write-Host "SHA256: $hash"
