# ES0-file-transfer 통합 원클릭 설치 스크립트 (PowerShell — 개발환경 및 단독 실행 바이너리 폴백 지원)
param(
    [ValidateSet("", "internet", "intranet")]
    [string]$Profile = ""
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $ScriptDir

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  ES0-file-transfer 통합 환경 및 에이전트 스킬 자동 설치" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan

# 0. 압축 해제 파일의 Windows 보안 차단(Zone.Identifier / SmartScreen) 일괄 해제
try {
    Get-ChildItem -Path $ScriptDir -Recurse -ErrorAction SilentlyContinue | Unblock-File -ErrorAction SilentlyContinue
} catch {}

# 대상 프로필 결정 (명시 인자 > 기존 config.ini 설정값 보존 > wheels/ 유무 기반 자동 선택)
$TargetProfile = $Profile
$CfgPath = Join-Path $env:LOCALAPPDATA "ES0\es0-file-transfer\config.ini"
if (-not $TargetProfile -and (Test-Path $CfgPath)) {
    try {
        $cfgLines = Get-Content -Path $CfgPath -Encoding UTF8 -ErrorAction SilentlyContinue
        foreach ($line in $cfgLines) {
            if ($line -match "^\s*profile\s*=\s*(internet|intranet)\b") {
                $TargetProfile = $Matches[1]
                break
            }
        }
    } catch {}
}
if (-not $TargetProfile) {
    if (Test-Path (Join-Path $ScriptDir "wheels")) {
        $TargetProfile = "intranet"
    } else {
        $TargetProfile = "internet"
    }
}

# 1. Python 3.12 실행 파일 탐색
$PyExe = $null
$HasSourceProject = Test-Path (Join-Path $ScriptDir "pyproject.toml")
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

# Python 미설치 환경 또는 경량 단독 실행 패키지(standalone.zip)인 경우 dist\es0-file-transfer.exe로 즉시 폴백
if ((-not $PyExe) -or (-not $HasSourceProject)) {
    $StandaloneExe = $null
    foreach ($candExe in @(
        (Join-Path $ScriptDir "dist\es0-file-transfer.exe"),
        (Join-Path $ScriptDir "es0-file-transfer.exe")
    )) {
        if (Test-Path $candExe) {
            $StandaloneExe = $candExe
            break
        }
    }

    if (-not $StandaloneExe) {
        Write-Host "[ERROR] Python 3.12 및 단독 실행 바이너리(dist\es0-file-transfer.exe)를 찾을 수 없습니다." -ForegroundColor Red
        exit 1
    }

    Write-Host "[1/4] 단독 실행 바이너리 폴백 모드 활성화: $StandaloneExe" -ForegroundColor Green

    $RootCmd = Join-Path $ScriptDir "es0-file-transfer.cmd"
    if ($StandaloneExe -like "*\dist\es0-file-transfer.exe") {
        Set-Content -Path $RootCmd -Value "@echo off`r`n`"%~dp0dist\es0-file-transfer.exe`" %*`r`n" -Encoding ASCII
    }

    Write-Host "`n[2/4] 사용자 PATH 환경변수에 단독 실행 CLI 등록..." -ForegroundColor Yellow
    $BinDir = Split-Path -Parent $StandaloneExe
    try {
        $UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
        $Parts = @()
        if ($UserPath) {
            $Parts = $UserPath -split ";" | Where-Object {
                $_ -and ($_ -ne $BinDir) -and ($_ -ne $ScriptDir) -and ($_ -notlike "*\ES0\es0-file-transfer\bin*")
            }
        }
        $NewUserPath = (@($BinDir) + $Parts) -join ";"
        [Environment]::SetEnvironmentVariable("Path", $NewUserPath, "User")
        $env:Path = "$BinDir;$env:Path"
        Write-Host "[INFO] 사용자 PATH 최상단에 등록 완료: $BinDir" -ForegroundColor Green
    } catch {
        Write-Host "[WARN] 사용자 PATH 자동 등록 실패: $_" -ForegroundColor Yellow
    }

    Write-Host "`n[3/4] config.ini 설정($TargetProfile) 및 에이전트 스킬 등록(all)..." -ForegroundColor Yellow
    & $StandaloneExe version
    & $StandaloneExe setup config --auto-detect --profile $TargetProfile
    & $StandaloneExe setup install --target all

    Write-Host "`n[4/4] 시스템 자가진단(doctor) 검증..." -ForegroundColor Yellow
    $ErrorActionPreference = "Continue"
    & $StandaloneExe doctor

    Write-Host "`n========================================================" -ForegroundColor Green
    Write-Host "  단독 실행 바이너리(Standalone) 및 스킬 설치가 완료되었습니다!" -ForegroundColor Green
    Write-Host "  - 실행 파일 위치 : $StandaloneExe" -ForegroundColor Cyan
    Write-Host "  - 계정 설정 파일 : $CfgPath" -ForegroundColor Yellow
    Write-Host "========================================================" -ForegroundColor Green
    exit 0
}

Write-Host "[1/6] Python 확인: $PyExe" -ForegroundColor Green

# 2. 가상환경(.venv) 생성
$VenvDir = Join-Path $ScriptDir ".venv"
$VenvPy = Join-Path $VenvDir "Scripts\python.exe"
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

# 5. config.ini 설정 및 에이전트 스킬 등록
Write-Host "`n[5/6] config.ini 설정($TargetProfile) 및 에이전트 스킬 등록(all)..." -ForegroundColor Yellow
& $VenvCli version
& $VenvCli setup config --auto-detect --profile $TargetProfile
& $VenvCli setup install --target all

# 6. 단위 테스트 및 자가진단 실행
Write-Host "`n[6/6] 오프라인 단위 테스트(pytest) 및 자가진단(doctor) 검증..." -ForegroundColor Yellow
& $VenvPytest -m "not live" -q
$ErrorActionPreference = "Continue"
& $VenvCli doctor

Write-Host "`n========================================================" -ForegroundColor Green
Write-Host "  개발 환경(Editable) 및 스킬 설치가 완료되었습니다!" -ForegroundColor Green
Write-Host "  - 소스 수정 위치 : $ScriptDir\src\es0_file_transfer" -ForegroundColor Cyan
Write-Host "    (src/ 내 파이썬 파일 수정 시 재빌드 없이 즉시 반영됨)" -ForegroundColor Cyan
Write-Host "  - 계정 설정 파일 : $CfgPath" -ForegroundColor Yellow
Write-Host "========================================================" -ForegroundColor Green
exit 0
