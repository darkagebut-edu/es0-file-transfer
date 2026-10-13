@echo off
chcp 65001 >nul
echo ========================================================
echo   ES0-file-transfer 업무망 원클릭 설치 스크립트
echo ========================================================
echo.

cd /d "%~dp0"

if not exist "es0-file-transfer.exe" (
    echo [ERROR] es0-file-transfer.exe 파일을 찾을 수 없습니다.
    pause
    exit /b 1
)

echo [PATH 등록 확인]
powershell -NoProfile -ExecutionPolicy Bypass -Command "$d = '%~dp0'.TrimEnd('\'); $p = [Environment]::GetEnvironmentVariable('Path', 'User'); if ($p -notlike ('*' + $d + '*')) { [Environment]::SetEnvironmentVariable('Path', $d + ';' + $p, 'User'); Write-Host '[INFO] 사용자 PATH에 실행 파일 폴더가 등록되었습니다.' -ForegroundColor Green }"
echo.

echo [1/4] 바이너리 동작 확인...
es0-file-transfer.exe version
if errorlevel 1 (
    echo [ERROR] 바이너리 실행에 실패했습니다.
    pause
    exit /b 1
)
echo.

echo [2/4] 업무망(intranet) 프로필 config.ini 생성...
es0-file-transfer.exe setup config --profile intranet
echo.

echo [3/4] opencode 스킬 및 권한 설치...
es0-file-transfer.exe setup install --target opencode
echo.

echo [4/4] 시스템 자가진단 (doctor)...
es0-file-transfer.exe doctor
echo.

echo ========================================================
echo   설치 단계가 완료되었습니다.
echo   %%LOCALAPPDATA%%\ES0\es0-file-transfer\config.ini 파일에
echo   user_id 와 user_pw 가 올바르게 기재되었는지 확인하십시오.
echo ========================================================
pause
