[CmdletBinding()]
param([string]$PythonExe)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'scripts\python799.ps1')

$venv = Join-Path $PSScriptRoot '.tools\python799'
$python = Join-Path $venv 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    if (-not $PythonExe) {
        . (Join-Path $PSScriptRoot 'scripts\bootstrap-python799.ps1')
        $PythonExe = Get-799BootstrapPython $PSScriptRoot
    }
    & $PythonExe -c 'import sys; assert sys.version_info >= (3,11), "Python 3.11+ required"'
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 or newer is required.' }
    & $PythonExe -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'Unable to create the project Python environment.' }
}
$installed = & $python -c 'import importlib.metadata as m; print(m.version("cryptography") if any(d.metadata["Name"].lower() == "cryptography" for d in m.distributions()) else "missing")'
if ($LASTEXITCODE -ne 0 -or $installed -ne '50.0.2') {
    & $python -m pip install --disable-pip-version-check -r (Join-Path $PSScriptRoot 'requirements-799.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Unable to install Python dependencies.' }
}
Assert-799Python $python
& (Join-Path $PSScriptRoot 'Setup-Tools.ps1') -IncludeOpenSSL
& $python (Join-Path $PSScriptRoot 'scripts\fetch_799_tools.py') --tools (Join-Path $PSScriptRoot '.tools\compat799')
if ($LASTEXITCODE -ne 0) { throw '799 tool download/verification failed.' }
Write-Host '799 build tools are ready.' -ForegroundColor Green
