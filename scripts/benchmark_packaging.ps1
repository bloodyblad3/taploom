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

function Invoke-StartupMeasurement {
    param([Parameter(Mandatory = $true)][string]$ExecutablePath)

    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    $process = Start-Process -FilePath $ExecutablePath -ArgumentList "--startup-benchmark" -PassThru -Wait -WindowStyle Hidden
    $timer.Stop()
    if ($process.ExitCode -ne 0) {
        throw "Startup benchmark failed for $ExecutablePath (exit code $($process.ExitCode))"
    }
    return [math]::Round($timer.Elapsed.TotalMilliseconds, 2)
}

function Get-Median {
    param([double[]]$Values)
    $sorted = @($Values | Sort-Object)
    return $sorted[[int][math]::Floor($sorted.Count / 2)]
}

function Get-FolderBytes {
    param([Parameter(Mandatory = $true)][string]$Folder)
    return [long](Get-ChildItem -Path $Folder -File -Recurse | Measure-Object -Property Length -Sum).Sum
}

$root = (Get-Location).Path
New-Item -ItemType Directory -Path "dist" -Force | Out-Null

Invoke-Checked "Install pinned build dependencies" { python -m pip install -r requirements-build.txt }
Invoke-Checked "Install Taploom package" { python -m pip install --no-deps . }
Invoke-Checked "Run Ruff" { python -m ruff check . }
Invoke-Checked "Run tests" { python -m pytest }
Invoke-Checked "Compile source and tests" { python -m compileall -q taploom tests }

$env:QT_QPA_PLATFORM = "offscreen"
$env:TAPLOOM_EXPERIMENT_MINIMAL_QT = "0"
$env:TAPLOOM_BUILD_VARIANT = "onefile-full"
$env:TAPLOOM_BUILD_MODE = "onefile"
Invoke-Checked "Build one-file benchmark candidate" { python -m PyInstaller --clean --noconfirm --workpath build/benchmark-onefile --distpath dist/benchmark-onefile taploom.spec }
$oneFileExe = Join-Path $root "dist/benchmark-onefile/Taploom.exe"
if (-not (Test-Path $oneFileExe)) { throw "Expected one-file executable was not created: $oneFileExe" }
& $oneFileExe --smoke-test
if ($LASTEXITCODE -ne 0) { throw "One-file frozen smoke test failed with exit code $LASTEXITCODE" }

$env:TAPLOOM_BUILD_VARIANT = "onedir-full"
$env:TAPLOOM_BUILD_MODE = "onedir"
Invoke-Checked "Build one-folder fast-start candidate" { python -m PyInstaller --clean --noconfirm --workpath build/benchmark-onedir --distpath dist/benchmark-onedir taploom.spec }
$oneDirExe = Join-Path $root "dist/benchmark-onedir/Taploom/Taploom.exe"
$oneDirFolder = Join-Path $root "dist/benchmark-onedir/Taploom"
if (-not (Test-Path $oneDirExe)) { throw "Expected one-folder executable was not created: $oneDirExe" }
& $oneDirExe --smoke-test
if ($LASTEXITCODE -ne 0) { throw "One-folder frozen smoke test failed with exit code $LASTEXITCODE" }
& $oneDirExe --native-ui-smoke-test
if ($LASTEXITCODE -ne 0) { throw "One-folder native Windows UI smoke test failed with exit code $LASTEXITCODE" }

$fastPackageDir = Join-Path $root "dist/package-fast-start"
New-Item -ItemType Directory -Path $fastPackageDir -Force | Out-Null
Copy-Item $oneDirFolder $fastPackageDir -Recurse
Copy-Item (Join-Path $root "README.md") $fastPackageDir
Copy-Item (Join-Path $root "LICENSE") $fastPackageDir
Copy-Item (Join-Path $root "THIRD_PARTY_NOTICES.md") $fastPackageDir
Copy-Item (Join-Path $root "LICENSES") $fastPackageDir -Recurse
$fastZip = Join-Path $root "dist/Taploom-Windows-x64-Fast-Start.zip"
if (Test-Path $fastZip) { Remove-Item $fastZip -Force }
Compress-Archive -Path (Join-Path $fastPackageDir "*") -DestinationPath $fastZip -CompressionLevel Optimal

$env:TAPLOOM_EXPERIMENT_MINIMAL_QT = "1"
$env:TAPLOOM_BUILD_VARIANT = "onedir-minimal-qt"
Invoke-Checked "Build minimal-Qt one-folder candidate (experimental)" { python -m PyInstaller --clean --noconfirm --workpath build/benchmark-minimal-qt --distpath dist/benchmark-minimal-qt taploom.spec }
Remove-Item Env:TAPLOOM_EXPERIMENT_MINIMAL_QT -ErrorAction SilentlyContinue
$minimalQtExe = Join-Path $root "dist/benchmark-minimal-qt/Taploom/Taploom.exe"
$minimalQtFolder = Join-Path $root "dist/benchmark-minimal-qt/Taploom"
if (-not (Test-Path $minimalQtExe)) { throw "Expected minimal-Qt executable was not created: $minimalQtExe" }
& $minimalQtExe --smoke-test
if ($LASTEXITCODE -ne 0) { throw "Minimal-Qt frozen smoke test failed with exit code $LASTEXITCODE" }
& $minimalQtExe --native-ui-smoke-test
if ($LASTEXITCODE -ne 0) { throw "Minimal-Qt native Windows UI smoke test failed with exit code $LASTEXITCODE" }

$minimalPackageDir = Join-Path $root "dist/package-minimal-qt"
New-Item -ItemType Directory -Path $minimalPackageDir -Force | Out-Null
Copy-Item $minimalQtFolder $minimalPackageDir -Recurse
Copy-Item (Join-Path $root "README.md") $minimalPackageDir
Copy-Item (Join-Path $root "LICENSE") $minimalPackageDir
Copy-Item (Join-Path $root "THIRD_PARTY_NOTICES.md") $minimalPackageDir
Copy-Item (Join-Path $root "LICENSES") $minimalPackageDir -Recurse
$minimalZip = Join-Path $root "dist/Taploom-Windows-x64-Minimal-Qt-Experiment.zip"
if (Test-Path $minimalZip) { Remove-Item $minimalZip -Force }
Compress-Archive -Path (Join-Path $minimalPackageDir "*") -DestinationPath $minimalZip -CompressionLevel Optimal

$env:TAPLOOM_BUILD_MODE = "onefile"
$env:TAPLOOM_EXPERIMENT_MINIMAL_QT = "1"
$env:TAPLOOM_BUILD_VARIANT = "onefile-minimal-qt"
Invoke-Checked "Build minimal-Qt one-file candidate (experimental)" { python -m PyInstaller --clean --noconfirm --workpath build/benchmark-minimal-qt-onefile --distpath dist/benchmark-minimal-qt-onefile taploom.spec }
Remove-Item Env:TAPLOOM_EXPERIMENT_MINIMAL_QT -ErrorAction SilentlyContinue
$minimalQtOneFileExe = Join-Path $root "dist/benchmark-minimal-qt-onefile/Taploom.exe"
if (-not (Test-Path $minimalQtOneFileExe)) { throw "Expected minimal-Qt one-file executable was not created: $minimalQtOneFileExe" }
& $minimalQtOneFileExe --smoke-test
if ($LASTEXITCODE -ne 0) { throw "Minimal-Qt one-file frozen smoke test failed with exit code $LASTEXITCODE" }
& $minimalQtOneFileExe --native-ui-smoke-test
if ($LASTEXITCODE -ne 0) { throw "Minimal-Qt one-file native Windows UI smoke test failed with exit code $LASTEXITCODE" }

$minimalQtOneFileArtifact = Join-Path $root "dist/Taploom-Minimal-Qt-Experiment.exe"
Copy-Item $minimalQtOneFileExe $minimalQtOneFileArtifact -Force

$upxStatus = "not attempted"
$upxVersion = $null
$upxCandidate = Join-Path $root "dist/Taploom-UPX-Experiment.exe"
try {
    $upxVersion = "5.3.1"
    $upxUri = "https://github.com/upx/upx/releases/download/v5.3.1/upx-5.3.1-win64.zip"
    $upxExpectedSha256 = "9ff51d1646153b33e8c595b02a4f042fe76be6e7f0abcb752918373ac1f9af04"
    $upxZip = Join-Path $root "build/upx-5.3.1-win64.zip"
    $upxExtract = Join-Path $root "build/upx-5.3.1"
    New-Item -ItemType Directory -Path (Split-Path $upxZip) -Force | Out-Null
    Invoke-WebRequest -Uri $upxUri -OutFile $upxZip
    $upxActualSha256 = (Get-FileHash -Path $upxZip -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($upxActualSha256 -ne $upxExpectedSha256) { throw "UPX archive SHA-256 mismatch: $upxActualSha256" }
    if (Test-Path $upxExtract) { Remove-Item $upxExtract -Recurse -Force }
    Expand-Archive -Path $upxZip -DestinationPath $upxExtract
    $upxExe = (Get-ChildItem -Path $upxExtract -Filter "upx.exe" -Recurse | Select-Object -First 1).FullName
    if (-not $upxExe) { throw "Pinned UPX archive did not contain upx.exe" }
    & $upxExe --version
    $env:TAPLOOM_BUILD_MODE = "onefile"
    $env:TAPLOOM_EXPERIMENT_MINIMAL_QT = "0"
    $env:TAPLOOM_BUILD_VARIANT = "onefile-upx"
    Invoke-Checked "Build UPX one-file experiment" { python -m PyInstaller --clean --noconfirm --workpath build/benchmark-upx --distpath dist/benchmark-upx --upx-dir (Split-Path $upxExe) taploom.spec }
    $upxBuiltExe = Join-Path $root "dist/benchmark-upx/Taploom.exe"
    if (-not (Test-Path $upxBuiltExe)) { throw "UPX build did not create Taploom.exe" }
    & $upxBuiltExe --smoke-test
    if ($LASTEXITCODE -ne 0) { throw "UPX frozen smoke test failed with exit code $LASTEXITCODE" }
    Copy-Item $upxBuiltExe $upxCandidate -Force
    $upxStatus = "built and frozen smoke test passed"
}
catch {
    $upxStatus = "failed: $($_.Exception.Message)"
    Write-Warning "UPX experiment failed; standard candidates remain valid. $upxStatus"
}

$benchmarkCandidates = @(
    [PSCustomObject]@{
        Mode = "PyInstaller onefile"
        Path = $oneFileExe
        ExecutableBytes = (Get-Item $oneFileExe).Length
        PackageBytes = (Get-Item $oneFileExe).Length
        DirectoryBytes = $null
    },
    [PSCustomObject]@{
        Mode = "PyInstaller onedir"
        Path = $oneDirExe
        ExecutableBytes = (Get-Item $oneDirExe).Length
        PackageBytes = (Get-Item $fastZip).Length
        DirectoryBytes = Get-FolderBytes -Folder $oneDirFolder
    },
    [PSCustomObject]@{
        Mode = "PyInstaller onedir minimal Qt"
        Path = $minimalQtExe
        ExecutableBytes = (Get-Item $minimalQtExe).Length
        PackageBytes = (Get-Item $minimalZip).Length
        DirectoryBytes = Get-FolderBytes -Folder $minimalQtFolder
    },
    [PSCustomObject]@{
        Mode = "PyInstaller onefile minimal Qt"
        Path = $minimalQtOneFileExe
        ExecutableBytes = (Get-Item $minimalQtOneFileExe).Length
        PackageBytes = (Get-Item $minimalQtOneFileExe).Length
        DirectoryBytes = $null
    }
)
if (Test-Path $upxCandidate) {
    $benchmarkCandidates += [PSCustomObject]@{
        Mode = "PyInstaller onefile + UPX"
        Path = $upxCandidate
        ExecutableBytes = (Get-Item $upxCandidate).Length
        PackageBytes = (Get-Item $upxCandidate).Length
        DirectoryBytes = $null
    }
}

foreach ($candidate in $benchmarkCandidates) {
    [void](Invoke-StartupMeasurement -ExecutablePath $candidate.Path)
}
$times = @{}
foreach ($candidate in $benchmarkCandidates) {
    $times[$candidate.Mode] = [System.Collections.Generic.List[double]]::new()
}
for ($trial = 1; $trial -le 5; $trial++) {
    foreach ($candidate in $benchmarkCandidates) {
        $elapsed = Invoke-StartupMeasurement -ExecutablePath $candidate.Path
        $times[$candidate.Mode].Add($elapsed)
        Write-Host ("{0} run {1}: {2} ms" -f $candidate.Mode, $trial, $elapsed)
    }
}

$measurements = @()
foreach ($candidate in $benchmarkCandidates) {
    $samples = @($times[$candidate.Mode].ToArray())
    $measurements += [PSCustomObject]@{
        Mode = $candidate.Mode
        ExecutableBytes = $candidate.ExecutableBytes
        PackageBytes = $candidate.PackageBytes
        DirectoryBytes = $candidate.DirectoryBytes
        RunsMilliseconds = $samples
        MedianMilliseconds = Get-Median -Values $samples
        MinimumMilliseconds = ($samples | Measure-Object -Minimum).Minimum
    }
}

$report = [PSCustomObject]@{
    Python = (python --version 2>&1 | Out-String).Trim()
    UPXVersion = $upxVersion
    UPXStatus = $upxStatus
    TrialCount = 5
    Measurement = "Process start until actual MainWindow construction, show and Qt event processing complete; includes one-file extraction where applicable."
    Limitations = "The benchmark uses fake mouse and hotkey adapters. It does not install global OS hooks, perform physical clicks, or measure real desktop compositor latency."
    Results = $measurements
}
$reportPath = Join-Path $root "dist/performance-results.json"
$report | ConvertTo-Json -Depth 6 | Set-Content -Path $reportPath -Encoding utf8

$checksumTargets = @(
    [PSCustomObject]@{ Path = $fastZip; Label = "Taploom-Windows-x64-Fast-Start.zip" },
    [PSCustomObject]@{ Path = $minimalZip; Label = "Taploom-Windows-x64-Minimal-Qt-Experiment.zip" },
    [PSCustomObject]@{ Path = $oneFileExe; Label = "Taploom-Full-OneFile.exe" },
    [PSCustomObject]@{ Path = $minimalQtOneFileArtifact; Label = "Taploom-Minimal-Qt-Experiment.exe" }
)
if (Test-Path $upxCandidate) {
    $checksumTargets += [PSCustomObject]@{
        Path = $upxCandidate
        Label = "Taploom-UPX-Experiment.exe"
    }
}
$checksumLines = foreach ($target in $checksumTargets) {
    $hash = (Get-FileHash -Path $target.Path -Algorithm SHA256).Hash.ToLowerInvariant()
    "$hash  $($target.Label)"
}
$checksumLines | Set-Content -Path (Join-Path $root "dist/EXPERIMENT-SHA256SUMS.txt") -Encoding ascii

Write-Host "Packaging benchmark completed."
Write-Host "One-file EXE bytes: $((Get-Item $oneFileExe).Length)"
Write-Host "Fast-start ZIP bytes: $((Get-Item $fastZip).Length)"
Write-Host "Minimal-Qt ZIP bytes: $((Get-Item $minimalZip).Length)"
Write-Host "Minimal-Qt one-file EXE bytes: $((Get-Item $minimalQtOneFileExe).Length)"
Write-Host "UPX status: $upxStatus"
Write-Host "Results: $reportPath"
