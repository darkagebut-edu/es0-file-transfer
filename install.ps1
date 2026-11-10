# ES0-file-transfer 업무망 오프라인 개발환경 원클릭 설치 스크립트 (PowerShell)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $ScriptDir

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  ES0-file-transfer 업무망 오프라인 개발환경 통합 설치" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan

# 1. Python 3.12 실행 파일 탐색
$PyExe = $null
$Candidates = @(
    "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
    "C:\Python312\python.exe",
    "C:\Program Files\Python312\python.exe"
)
if ($env:APPDATA -and (Test-Path "$env:APPDATA\uv\python")) {
    $uvPythons = Get-ChildItem -Path "$env:APPDATA\uv\python" -Filter "cpython-3.12*" -Directory -ErrorAction SilentlyContinue
    foreach ($dir in $uvPythons) {
        $Candidates += (Join-Path $dir.FullName "python.exe")
    }
}
foreach ($c in $Candidates) {
    if (Test-Path $c) {
        $PyExe = $c
        break
    }
}
if (-not $PyExe) {
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        try {
            $detected = & py -3.12 -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $detected -and (Test-Path $detected.Trim())) {
                $PyExe = $detected.Trim()
            }
        } catch {}
    }
}
if (-not $PyExe) {
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd -and ($cmd.Source -notlike "*WindowsApps*")) {
        $PyExe = $cmd.Source
    }
}
if (-not $PyExe) {
    Write-Host "[ERROR] Python 3.12가 설치되어 있지 않거나 찾을 수 없습니다." -ForegroundColor Red
    Write-Host "Python 무설치 환경에서는 dist\es0-file-transfer.exe 단독 실행 파일을 바로 사용할 수 있습니다." -ForegroundColor Yellow
    exit 1
}
Write-Host "[1/6] Python 확인: $PyExe" -ForegroundColor Green

# 2. 가상환경(.venv) 생성
$VenvDir = Join-Path $ScriptDir ".venv"
$VenvPy = Join-Path $VenvDir "Scripts\python.exe"
$VenvPip = Join-Path $VenvDir "Scripts\pip.exe"
$VenvCli = Join-Path $VenvDir "Scripts\es0-file-transfer.exe"
$VenvPytest = Join-Path $VenvDir "Scripts\pytest.exe"

if (-not (Test-Path $VenvPy)) {
    Write-Host "`n[2/6] 가상환경(.venv) 생성 중..." -ForegroundColor Yellow
    & $PyExe -m venv $VenvDir
} else {
    Write-Host "`n[2/6] 기존 가상환경(.venv) 사용: $VenvDir" -ForegroundColor Green
}

# 3. 오프라인 휠(wheels/) 또는 온라인 패키지 및 Editable 소스(-e .) 일괄 설치
$WheelsDir = Join-Path $ScriptDir "wheels"
if (Test-Path $WheelsDir) {
    Write-Host "`n[3/6] 오프라인 의존성 휠(wheels/) 및 Editable(-e .) 소스 연결 중..." -ForegroundColor Yellow
    & $VenvPy -m pip install --no-index --find-links="$WheelsDir" -e . pytest pytest-cov ruff mypy types-pywin32 pyinstaller
} else {
    Write-Host "`n[3/6] wheels/ 폴더가 없어 온라인 PyPI를 통해 Editable(-e .) 소스 및 의존성 설치 중..." -ForegroundColor Yellow
    & $VenvPy -m pip install -e . pytest pytest-cov ruff mypy types-pywin32 pyinstaller
}
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] 패키지 설치 중 오류가 발생했습니다." -ForegroundColor Red
    exit $LASTEXITCODE
}

# 루트 폴더에도 편의용 래퍼(es0-file-transfer.cmd) 생성
$RootCmd = Join-Path $ScriptDir "es0-file-transfer.cmd"
Set-Content -Path $RootCmd -Value "@echo off`r`n`"%~dp0.venv\Scripts\es0-file-transfer.exe`" %*`r`n" -Encoding ASCII

# 4. 사용자 PATH 환경변수에 .venv\Scripts 최우선 등록 (기존 중복 경로 정리)
Write-Host "`n[4/6] 사용자 PATH 환경변수에 개발 환경 CLI 등록..." -ForegroundColor Yellow
$VenvScripts = Join-Path $VenvDir "Scripts"
try {
    $UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $Parts = @()
    if ($UserPath) {
        $Parts = $UserPath -split ";" | Where-Object {
            $_ -and ($_ -ne $VenvScripts) -and ($_ -ne $ScriptDir) -and ($_ -notlike "*\ES0\es0-file-transfer\bin*")
        }
    }
    $NewUserPath = (@($VenvScripts) + $Parts) -join ";"
    [Environment]::SetEnvironmentVariable("Path", $NewUserPath, "User")
    $env:Path = "$VenvScripts;$env:Path"
    Write-Host "[INFO] 사용자 PATH 최상단에 등록 완료: $VenvScripts" -ForegroundColor Green
} catch {
    Write-Host "[WARN] 사용자 PATH 자동 등록 실패: $_" -ForegroundColor Yellow
}

# 5. 업무망(intranet) 설정 및 opencode 스킬 등록
Write-Host "`n[5/6] 업무망(intranet) config.ini 설정 및 opencode 스킬 등록..." -ForegroundColor Yellow
& $VenvCli version
& $VenvCli setup config --profile intranet
& $VenvCli setup install --target opencode

# 6. 단위 테스트 및 자가진단 실행
Write-Host "`n[6/6] 오프라인 단위 테스트(pytest) 및 자가진단(doctor) 검증..." -ForegroundColor Yellow
& $VenvPytest -m "not live" -q
$ErrorActionPreference = "Continue"
& $VenvCli doctor

Write-Host "`n========================================================" -ForegroundColor Green
Write-Host "  업무망 개발 환경(Editable) 및 스킬 설치가 완료되었습니다!" -ForegroundColor Green
Write-Host "  - 소스 수정 위치 : $ScriptDir\src\es0_file_transfer" -ForegroundColor Cyan
Write-Host "    (src/ 내 파이썬 파일 수정 시 재빌드 없이 즉시 반영됨)" -ForegroundColor Cyan
Write-Host "  - 계정 설정 파일 : $env:LOCALAPPDATA\ES0\es0-file-transfer\config.ini" -ForegroundColor Yellow
Write-Host "========================================================" -ForegroundColor Green
