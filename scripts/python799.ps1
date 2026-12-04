# Shared interpreter resolution. Do not install into the system Python.
function Resolve-799Python([string]$Requested, [string]$Root) {
    if ($Requested) {
        $command = Get-Command $Requested -ErrorAction Stop
        return $command.Source
    }
    $venv = Join-Path $Root '.tools\python799\Scripts\python.exe'
    if (Test-Path -LiteralPath $venv -PathType Leaf) { return $venv }
    throw 'Run Setup-799.ps1 first, or provide -PythonExe with Python 3.11+ and cryptography installed.'
}

function Assert-799Python([string]$Exe) {
    & $Exe -c 'import sys, cryptography; assert sys.version_info >= (3,11), "Python 3.11+ required"'
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11+ with cryptography is required. Run Setup-799.ps1.' }
}
