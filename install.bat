@echo off
chcp 65001 >nul
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
if errorlevel 1 (
    echo.
    echo [ERROR] 설치 중 오류가 발생했습니다. 위 로그를 확인해 주십시오.
    pause
    exit /b 1
)
echo.
pause
