# ES0-file-transfer 업무망 원클릭 PowerShell 설치 스크립트
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition

Set-Location $ScriptDir

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  ES0-file-transfer 업무망 원클릭 설치 스크립트" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan

$ExePath = Join-Path $ScriptDir "es0-file-transfer.exe"
if (-not (Test-Path $ExePath)) {
    Write-Host "[ERROR] es0-file-transfer.exe 를 찾을 수 없습니다." -ForegroundColor Red
    exit 1
}

# 사용자 PATH에 설치 폴더 등록 (다른 작업 디렉터리에서도 호출 가능하도록)
try {
    $UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($UserPath -notlike "*$ScriptDir*") {
        [Environment]::SetEnvironmentVariable("Path", "$ScriptDir;$UserPath", "User")
        Write-Host "[INFO] 사용자 환경변수 PATH에 실행 경로가 추가되었습니다: $ScriptDir" -ForegroundColor Green
    }
} catch {
    Write-Host "[WARN] 사용자 PATH 등록 건너뜀: $_" -ForegroundColor Yellow
}

Write-Host "`n[1/4] 바이너리 동작 확인..." -ForegroundColor Yellow
& $ExePath version

Write-Host "`n[2/4] 업무망(intranet) 프로필 config.ini 생성..." -ForegroundColor Yellow
& $ExePath setup config --profile intranet

Write-Host "`n[3/4] opencode 스킬 및 권한 설치..." -ForegroundColor Yellow
& $ExePath setup install --target opencode

Write-Host "`n[4/4] 시스템 자가진단 (doctor)..." -ForegroundColor Yellow
& $ExePath doctor

Write-Host "`n========================================================" -ForegroundColor Green
Write-Host "  설치가 완료되었습니다." -ForegroundColor Green
Write-Host "  `$env:LOCALAPPDATA\ES0\es0-file-transfer\config.ini 파일에" -ForegroundColor Green
Write-Host "  user_id 와 user_pw 를 확인/입력해 주십시오." -ForegroundColor Green
Write-Host "========================================================" -ForegroundColor Green
