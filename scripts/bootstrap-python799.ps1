# A project-local official CPython package. No installer or system PATH changes.
function Get-799BootstrapPython([string]$Root) {
    $base = Join-Path $Root '.tools\python-base-3.12.10'
    $python = Join-Path $base 'tools\python.exe'
    if (Test-Path -LiteralPath $python -PathType Leaf) { return $python }
    if (Test-Path -LiteralPath $base) { throw "Incomplete Python runtime: $base. Move it aside and retry." }
    $cache = Join-Path $Root '.tools\cache'
    New-Item -ItemType Directory -Force -Path $cache | Out-Null
    $archive = Join-Path $cache 'python-3.12.10.zip'
    $expected = '0EB85C2DFCCCCF1B17352DE4C397F69194035B7D37149EACC16F1147D93DE3B8'
    if (-not (Test-Path -LiteralPath $archive)) {
        Write-Host '[tools] Downloading project-local Python 3.12.10 (64-bit)'
        $download = Join-Path $cache ('python-' + [Guid]::NewGuid().ToString('N') + '.partial')
        $url = 'https://www.nuget.org/api/v2/package/python/3.12.10'
        $curl = Get-Command curl.exe -ErrorAction SilentlyContinue
        if ($curl) {
            & $curl.Source --fail --location --retry 3 --output $download $url
            if ($LASTEXITCODE -ne 0) { throw 'Python download failed. Check your Internet connection and retry.' }
        } else {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $download
        }
        if ((Get-FileHash -LiteralPath $download -Algorithm SHA256).Hash -ne $expected) { throw 'Python download hash mismatch.' }
        Move-Item -LiteralPath $download -Destination $archive
    }
    if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $expected) { throw "Python cache hash mismatch: $archive" }
    $staging = Join-Path $Root ('.tools\python-staging-' + [Guid]::NewGuid().ToString('N'))
    Expand-Archive -LiteralPath $archive -DestinationPath $staging
    if (-not (Test-Path -LiteralPath (Join-Path $staging 'tools\python.exe'))) { throw 'Python archive layout differs.' }
    Move-Item -LiteralPath $staging -Destination $base
    return $python
}
