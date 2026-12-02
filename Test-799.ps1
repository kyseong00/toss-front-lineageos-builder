[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$BackupDirectory,
    [string]$BundleDirectory,
    [string]$Report,
    [string]$PythonExe
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'scripts\python799.ps1')
$python = Resolve-799Python $PythonExe $PSScriptRoot
Assert-799Python $python
$arguments = @((Join-Path $PSScriptRoot 'scripts\compat799.py'), 'inspect', '--backup', (Resolve-Path -LiteralPath $BackupDirectory).Path)
if ($BundleDirectory) { $arguments += @('--bundle', (Resolve-Path -LiteralPath $BundleDirectory).Path) }
if ($Report) { $arguments += @('--report', [IO.Path]::GetFullPath($Report)) }
& $python @arguments
if ($LASTEXITCODE -ne 0) { throw '799 compatibility verification failed. Do not flash.' }
