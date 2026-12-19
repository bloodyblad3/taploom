$ErrorActionPreference = "Stop"

function Invoke-Checked {
    param([string]$Description, [scriptblock]$Command)
    Write-Host "==> $Description"
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "$Description failed with exit code $LASTEXITCODE" }
}

function Invoke-App {
    param([string]$ExecutablePath, [string]$Arguments, [int]$TimeoutSeconds = 30)
    $startInfo = [System.Diagnostics.ProcessStartInfo]::new()
    $startInfo.FileName = $ExecutablePath
    $startInfo.Arguments = $Arguments
    $startInfo.UseShellExecute = $false
    $startInfo.CreateNoWindow = $true
    $process = [System.Diagnostics.Process]::new()
    $process.StartInfo = $startInfo
    if (-not $process.Start()) { throw "Could not start $ExecutablePath" }
    if (-not $process.WaitForExit($TimeoutSeconds * 1000)) {
        try { $process.Kill() } catch { }
        throw "$ExecutablePath $Arguments exceeded timeout $($TimeoutSeconds)s"
    }
    if ($process.ExitCode -ne 0) {
        throw "$ExecutablePath $Arguments exited with code $($process.ExitCode)"
    }
}

function Invoke-StartupMeasurement {
    param([string]$ExecutablePath)
    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    Invoke-App -ExecutablePath $ExecutablePath -Arguments "--startup-benchmark" -TimeoutSeconds 45
    $timer.Stop()
    return [math]::Round($timer.Elapsed.TotalMilliseconds, 2)
}

function Get-Median {
    param([double[]]$Values)
    $sorted = @($Values | Sort-Object)
    return $sorted[[int][math]::Floor($sorted.Count / 2)]
}

function Get-FolderBytes {
    param([string]$Folder)
    return [long](Get-ChildItem -Path $Folder -File -Recurse | Measure-Object -Property Length -Sum).Sum
}

function New-PortableZip {
    param([string]$SourceFolder, [string]$PackageFolder, [string]$ZipPath)
    if (Test-Path $PackageFolder) { Remove-Item $PackageFolder -Recurse -Force }
    New-Item -ItemType Directory -Path $PackageFolder -Force | Out-Null
    Get-ChildItem -Path $SourceFolder -Force | ForEach-Object {
        Copy-Item -Path $_.FullName -Destination $PackageFolder -Recurse -Force
    }
    Copy-Item "README.md" $PackageFolder
    Copy-Item "LICENSE" $PackageFolder
    Copy-Item "THIRD_PARTY_NOTICES.md" $PackageFolder
    Copy-Item "LICENSES" $PackageFolder -Recurse
    if (Test-Path $ZipPath) { Remove-Item $ZipPath -Force }
    Compress-Archive -Path (Join-Path $PackageFolder "*") -DestinationPath $ZipPath -CompressionLevel Optimal
    return [long](Get-Item $ZipPath).Length
}

$root = (Get-Location).Path
New-Item -ItemType Directory -Path "dist" -Force | Out-Null

Invoke-Checked "Install pinned build dependencies" { python -m pip install -r requirements-build.txt }
Invoke-Checked "Install Taploom package" { python -m pip install --no-deps . }
Invoke-Checked "Run Ruff" { python -m ruff check . }
Invoke-Checked "Run tests" { python -m pytest }
Invoke-Checked "Compile source and tests" { python -m compileall -q taploom tests }

$env:QT_QPA_PLATFORM = "offscreen"
$env:TAPLOOM_EXPERIMENT_MINIMAL_QT = "1"
$env:TAPLOOM_EXPERIMENT_MINIMAL_PLUGINS = "0"
$env:TAPLOOM_BUILD_MODE = "onedir"
$env:TAPLOOM_BUILD_VARIANT = "plugins-baseline-minimal-qt"
Invoke-Checked "Build minimal-Qt baseline folder" {
    python -m PyInstaller --clean --noconfirm --workpath build/plugins-baseline --distpath dist/plugins-baseline taploom.spec
}
$baselineFolder = Join-Path $root "dist/plugins-baseline/Taploom"
$baselineExe = Join-Path $baselineFolder "Taploom.exe"
if (-not (Test-Path $baselineExe)) { throw "Minimal-Qt baseline executable is missing" }
Invoke-App -ExecutablePath $baselineExe -Arguments "--smoke-test"
Invoke-App -ExecutablePath $baselineExe -Arguments "--native-ui-smoke-test"
$baselineZip = Join-Path $root "dist/Taploom-Windows-x64-Minimal-Qt-Baseline.zip"
$baselineZipBytes = New-PortableZip -SourceFolder $baselineFolder -PackageFolder (Join-Path $root "dist/package-plugins-baseline") -ZipPath $baselineZip

$env:TAPLOOM_EXPERIMENT_MINIMAL_PLUGINS = "1"
$env:TAPLOOM_BUILD_VARIANT = "plugins-pruned-onedir"
Invoke-Checked "Build plugin-pruned folder candidate" {
    python -m PyInstaller --clean --noconfirm --workpath build/plugins-pruned-onedir --distpath dist/plugins-pruned-onedir taploom.spec
}
$pluginsFolder = Join-Path $root "dist/plugins-pruned-onedir/Taploom"
$pluginsExe = Join-Path $pluginsFolder "Taploom.exe"
if (-not (Test-Path $pluginsExe)) { throw "Plugin-pruned folder executable is missing" }
Invoke-App -ExecutablePath $pluginsExe -Arguments "--smoke-test"
Invoke-App -ExecutablePath $pluginsExe -Arguments "--native-ui-smoke-test"
$pluginsZip = Join-Path $root "dist/Taploom-Windows-x64-Minimal-Qt-Plugins-Experiment.zip"
$pluginsZipBytes = New-PortableZip -SourceFolder $pluginsFolder -PackageFolder (Join-Path $root "dist/package-plugins-pruned") -ZipPath $pluginsZip

$env:TAPLOOM_BUILD_MODE = "onefile"
$env:TAPLOOM_BUILD_VARIANT = "plugins-pruned-onefile"
Invoke-Checked "Build plugin-pruned one-file candidate" {
    python -m PyInstaller --clean --noconfirm --workpath build/plugins-pruned-onefile --distpath dist/plugins-pruned-onefile taploom.spec
}
$pluginsOneFile = Join-Path $root "dist/plugins-pruned-onefile/Taploom.exe"
$pluginsOneFileArtifact = Join-Path $root "dist/Taploom-Minimal-Qt-Plugins-Experiment.exe"
if (-not (Test-Path $pluginsOneFile)) { throw "Plugin-pruned one-file executable is missing" }
Invoke-App -ExecutablePath $pluginsOneFile -Arguments "--smoke-test"
Invoke-App -ExecutablePath $pluginsOneFile -Arguments "--native-ui-smoke-test"
Copy-Item $pluginsOneFile $pluginsOneFileArtifact -Force

$upxStatus = "not attempted"
$upxVersion = "5.3.1"
$upxZip = Join-Path $root "build/upx-5.3.1-win64.zip"
$upxExtract = Join-Path $root "build/upx-5.3.1"
$upxUri = "https://github.com/upx/upx/releases/download/v5.3.1/upx-5.3.1-win64.zip"
$upxExpectedSha256 = "9ff51d1646153b33e8c595b02a4f042fe76be6e7f0abcb752918373ac1f9af04"
$upxFolder = Join-Path $root "dist/plugins-pruned-onedir-upx/Taploom"
$upxAppExe = Join-Path $upxFolder "Taploom.exe"
$upxPackage = Join-Path $root "dist/Taploom-Windows-x64-Minimal-Qt-Plugins-UPX-Experiment.zip"
$upxPackageBytes = $null
try {
    New-Item -ItemType Directory -Path (Split-Path $upxZip) -Force | Out-Null
    Invoke-WebRequest -Uri $upxUri -OutFile $upxZip
    $upxActualSha256 = (Get-FileHash -Path $upxZip -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($upxActualSha256 -ne $upxExpectedSha256) { throw "UPX archive SHA-256 mismatch: $upxActualSha256" }
    if (Test-Path $upxExtract) { Remove-Item $upxExtract -Recurse -Force }
    Expand-Archive -Path $upxZip -DestinationPath $upxExtract
    $upxExePath = (Get-ChildItem -Path $upxExtract -Filter "upx.exe" -Recurse | Select-Object -First 1).FullName
    if (-not $upxExePath) { throw "Pinned UPX archive did not contain upx.exe" }
    $upxDir = Split-Path $upxExePath
    $env:TAPLOOM_BUILD_MODE = "onedir"
    $env:TAPLOOM_BUILD_VARIANT = "plugins-pruned-onedir-upx"
    Invoke-Checked "Build plugin-pruned folder candidate with UPX" {
        python -m PyInstaller --clean --noconfirm --upx-dir $upxDir --workpath build/plugins-pruned-upx --distpath dist/plugins-pruned-onedir-upx taploom.spec
    }
    if (-not (Test-Path $upxAppExe)) { throw "UPX onedir executable is missing" }
    Invoke-App -ExecutablePath $upxAppExe -Arguments "--smoke-test"
    Invoke-App -ExecutablePath $upxAppExe -Arguments "--native-ui-smoke-test"
    $upxPackageBytes = New-PortableZip -SourceFolder $upxFolder -PackageFolder (Join-Path $root "dist/package-plugins-upx") -ZipPath $upxPackage
    $upxStatus = "built; archive checksum, offscreen smoke, and native Windows UI smoke passed"
}
catch {
    $upxStatus = "failed: $($_.Exception.Message)"
    Write-Warning "UPX folder experiment failed; uncompressed candidates remain valid. $upxStatus"
}

$candidates = @(
    [PSCustomObject]@{
        Mode = "Minimal Qt onedir baseline"
        Path = $baselineExe
        ExecutableBytes = (Get-Item $baselineExe).Length
        PackageBytes = $baselineZipBytes
        DirectoryBytes = Get-FolderBytes -Folder $baselineFolder
    },
    [PSCustomObject]@{
        Mode = "Minimal Qt + plugin-pruned onedir"
        Path = $pluginsExe
        ExecutableBytes = (Get-Item $pluginsExe).Length
        PackageBytes = $pluginsZipBytes
        DirectoryBytes = Get-FolderBytes -Folder $pluginsFolder
    },
    [PSCustomObject]@{
        Mode = "Minimal Qt + plugin-pruned onefile"
        Path = $pluginsOneFile
        ExecutableBytes = (Get-Item $pluginsOneFile).Length
        PackageBytes = (Get-Item $pluginsOneFile).Length
        DirectoryBytes = $null
    }
)
if (Test-Path $upxAppExe) {
    $candidates += [PSCustomObject]@{
        Mode = "Minimal Qt + plugin-pruned onedir + UPX"
        Path = $upxAppExe
        ExecutableBytes = (Get-Item $upxAppExe).Length
        PackageBytes = $upxPackageBytes
        DirectoryBytes = Get-FolderBytes -Folder $upxFolder
    }
}

foreach ($candidate in $candidates) {
    [void](Invoke-StartupMeasurement -ExecutablePath $candidate.Path)
}
$times = @{}
foreach ($candidate in $candidates) {
    $times[$candidate.Mode] = [System.Collections.Generic.List[double]]::new()
}
for ($trial = 1; $trial -le 5; $trial++) {
    foreach ($candidate in $candidates) {
        $elapsed = Invoke-StartupMeasurement -ExecutablePath $candidate.Path
        $times[$candidate.Mode].Add($elapsed)
        Write-Host ("{0} run {1}: {2} ms" -f $candidate.Mode, $trial, $elapsed)
    }
}

$results = @()
foreach ($candidate in $candidates) {
    $samples = @($times[$candidate.Mode].ToArray())
    $results += [PSCustomObject]@{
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
    Measurement = "Process start through MainWindow construction, show, Qt event processing, and close; one-file extraction included."
    Limitations = "Mouse, keyboard, and recording adapters are not started. The native UI smoke test uses the Windows qwindows plugin but does not measure physical desktop compositor latency."
    Results = $results
}
$reportPath = Join-Path $root "dist/minimal-plugin-results.json"
$report | ConvertTo-Json -Depth 6 | Set-Content -Path $reportPath -Encoding utf8

$checksumTargets = @(
    [PSCustomObject]@{ Path = $baselineZip; Label = "Taploom-Windows-x64-Minimal-Qt-Baseline.zip" },
    [PSCustomObject]@{ Path = $pluginsZip; Label = "Taploom-Windows-x64-Minimal-Qt-Plugins-Experiment.zip" },
    [PSCustomObject]@{ Path = $pluginsOneFileArtifact; Label = "Taploom-Minimal-Qt-Plugins-Experiment.exe" }
)
if (Test-Path $upxPackage) {
    $checksumTargets += [PSCustomObject]@{
        Path = $upxPackage
        Label = "Taploom-Windows-x64-Minimal-Qt-Plugins-UPX-Experiment.zip"
    }
}
$checksumLines = foreach ($target in $checksumTargets) {
    $hash = (Get-FileHash -Path $target.Path -Algorithm SHA256).Hash.ToLowerInvariant()
    "$hash  $($target.Label)"
}
$checksumLines | Set-Content -Path (Join-Path $root "dist/MINIMAL-PLUGIN-SHA256SUMS.txt") -Encoding ascii

Write-Host "Minimal plugin benchmark completed."
Write-Host "Baseline minimal-Qt ZIP bytes: $baselineZipBytes"
Write-Host "Plugin-pruned ZIP bytes: $pluginsZipBytes"
Write-Host "Plugin-pruned one-file EXE bytes: $((Get-Item $pluginsOneFileArtifact).Length)"
Write-Host "UPX status: $upxStatus"
