[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$BackupDirectory,
    [string]$OutputDirectory,
    [string]$ExistingSuper,
    [string]$PythonExe,
    [switch]$DownloadInputs,
    [switch]$AcceptOpenGAppsPersonalUse
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not $OutputDirectory) { $OutputDirectory = Join-Path $PSScriptRoot 'output\build799' }
. (Join-Path $PSScriptRoot 'scripts\python799.ps1')
$python = Resolve-799Python $PythonExe $PSScriptRoot
Assert-799Python $python
if (-not $AcceptOpenGAppsPersonalUse) { throw 'Read THIRD_PARTY_NOTICES.md, then add -AcceptOpenGAppsPersonalUse.' }
$backup = (Resolve-Path -LiteralPath $BackupDirectory).Path
$output = [IO.Path]::GetFullPath($OutputDirectory)
if ($PSScriptRoot -match '[^\x00-\x7F]') { throw 'Extract this project to an ASCII-only path, e.g. D:\toss-builder. Backup folders may use Korean names.' }
if (Test-Path -LiteralPath $output) { throw "Output already exists; choose a new directory: $output" }
$helper = Join-Path $PSScriptRoot 'scripts\compat799.py'
$checkReport = Join-Path $PSScriptRoot ('output\compatibility-' + [Guid]::NewGuid().ToString('N') + '.json')
& $python $helper inspect --backup $backup --report $checkReport
if ($LASTEXITCODE -ne 0) { throw 'Target backup compatibility check failed; no bundle created.' }
$checked = Get-Content -LiteralPath $checkReport -Raw -Encoding UTF8 | ConvertFrom-Json
$expectedStockSha = $checked.source_files.super.sha256
if ($ExistingSuper) {
    $super = (Resolve-Path -LiteralPath $ExistingSuper).Path
} else {
    $work = Join-Path $PSScriptRoot ('.work\build799-' + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $work | Out-Null
    $stock = Join-Path $work 'stock-super.img'
    Copy-Item -LiteralPath (Join-Path $backup 'super.img') -Destination $stock
    if ((Get-FileHash -LiteralPath $stock -Algorithm SHA256).Hash -ne $expectedStockSha) {
        throw 'Stock super changed during staging.'
    }
    $super = Join-Path $work 'super-lineage799.img'
    & (Join-Path $PSScriptRoot 'Build-PLF02WH.ps1') -StockSuper $stock `
        -OutputImage $super -DownloadInputs:$DownloadInputs -AcceptOpenGAppsPersonalUse
}
& $python $helper prepare --backup $backup --super $super --output $output
if ($LASTEXITCODE -ne 0) { throw 'Bundle preparation failed. Do not flash incomplete output.' }
Write-Host "Bundle verified: $output" -ForegroundColor Green
Write-Host 'Read FLASHING.md in that directory. Device flashing and userdata erase are manual.'
