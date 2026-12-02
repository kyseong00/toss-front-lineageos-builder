[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::InputEncoding = New-Object Text.UTF8Encoding($false)
[Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
$OutputEncoding = [Console]::OutputEncoding
$env:PYTHONUTF8 = '1'
$transcriptStarted = $false
$resultCode = 1

try {
    Set-Location -LiteralPath $PSScriptRoot
    Write-Host '=== 토스 프론트 1.5 / PLF02WH / 순정 799 빌더 ===' -ForegroundColor Cyan
    Write-Host 'super, boot, vbmeta, uboot 네 이미지를 만듭니다. 기기 플래싱은 직접 진행합니다.'
    if ($PSScriptRoot -match '[^\x00-\x7F]') {
        throw '이 폴더를 D:\toss-builder처럼 영문 경로로 옮긴 뒤 다시 실행하세요. 백업 폴더는 한글이어도 됩니다.'
    }
    if (-not [Environment]::Is64BitOperatingSystem) { throw '64비트 Windows가 필요합니다.' }
    Write-Host ''
    Write-Host '이번 단말에서 추출한 다음 여섯 파일을 같은 폴더에 넣어 주세요.'
    Write-Host 'super.img / boot.img / vbmeta.img / uboot.img / trust.img / bootchain.img'
    Write-Host '백업 폴더를 이 창에 끌어다 놓고 Enter를 누르세요. super.img 파일을 끌어다 놓아도 됩니다.'
    $sourceInput = Read-Host '백업 경로 (그냥 Enter: input\device799)'
    if ([string]::IsNullOrWhiteSpace($sourceInput)) {
        $sourceInput = Join-Path $PSScriptRoot 'input\device799'
    } else {
        $sourceInput = $sourceInput.Trim().Trim('"')
    }
    if (Test-Path -LiteralPath $sourceInput -PathType Leaf) {
        if ([IO.Path]::GetFileName($sourceInput) -ine 'super.img') { throw '백업 폴더 또는 그 안의 super.img를 지정하세요.' }
        $sourceInput = Split-Path -Parent (Resolve-Path -LiteralPath $sourceInput).Path
    }
    if (-not (Test-Path -LiteralPath $sourceInput -PathType Container)) { throw "백업 폴더를 찾을 수 없습니다: $sourceInput" }
    $backup = (Resolve-Path -LiteralPath $sourceInput).Path
    $missing = @('super.img','boot.img','vbmeta.img','uboot.img','trust.img','bootchain.img') |
        Where-Object { -not (Test-Path -LiteralPath (Join-Path $backup $_) -PathType Leaf) }
    if ($missing) { throw "필요한 백업이 없습니다: $($missing -join ', '). BACKUP.md의 백업 방법을 확인하세요." }
    $drive = New-Object IO.DriveInfo([IO.Path]::GetPathRoot($PSScriptRoot))
    if ($drive.AvailableFreeSpace -lt 25GB) { throw '빌드 드라이브에 25 GiB 이상의 여유 공간이 필요합니다.' }

    Write-Host ''
    Write-Host 'Google 앱 포함 이미지는 개인 사용용입니다. 생성 이미지를 공개 배포하지 마세요.'
    Write-Host '이용 조건: THIRD_PARTY_NOTICES.md'
    if ((Read-Host '개인 사용 조건에 동의하고 빌드할까요? (Y/N)') -notmatch '^(?i:y|yes)$') {
        Write-Host '빌드를 취소했습니다.'
        exit 0
    }
    $output = Join-Path $PSScriptRoot 'output\build799'
    if (Test-Path -LiteralPath $output) {
        $suffix = (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [Guid]::NewGuid().ToString('N').Substring(0, 6)
        $output = Join-Path $PSScriptRoot ('output\build799-' + $suffix)
    }
    New-Item -ItemType Directory -Force -Path (Join-Path $PSScriptRoot 'output') | Out-Null
    $log = Join-Path $PSScriptRoot ('output\build-' + [Guid]::NewGuid().ToString('N') + '.log')
    Start-Transcript -LiteralPath $log | Out-Null
    $transcriptStarted = $true
    Write-Host ''
    Write-Host '1/2: Python과 빌드 도구를 준비합니다. 첫 실행은 인터넷 연결이 필요합니다.' -ForegroundColor Cyan
    & (Join-Path $PSScriptRoot 'Setup-799.ps1')
    Write-Host '2/2: 백업 검사 및 이미지 빌드를 시작합니다.' -ForegroundColor Cyan
    & (Join-Path $PSScriptRoot 'Build-799.ps1') -BackupDirectory $backup -OutputDirectory $output `
        -DownloadInputs -AcceptOpenGAppsPersonalUse
    Write-Host ''
    Write-Host '빌드와 파일 검증이 완료되었습니다.' -ForegroundColor Green
    Write-Host "결과 폴더: $output"
    Write-Host "설치 안내: $(Join-Path $output 'FLASHING.md')"
    Write-Host "실행 로그: $log"
    $resultCode = 0
} catch {
    Write-Host ''
    Write-Host '빌드를 완료하지 못했습니다.' -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    Write-Host '오류를 해결한 뒤 Build.bat을 다시 실행하세요. 기존 결과는 덮어쓰지 않습니다.'
} finally {
    if ($transcriptStarted) { Stop-Transcript | Out-Null }
}
exit $resultCode
