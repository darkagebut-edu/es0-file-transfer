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
