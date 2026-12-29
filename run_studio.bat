@echo off
setlocal
title RPA AS/400 Studio v1.0 Launcher

set "SCRIPT_DIR=%~dp0"
set "APP_DIR=%SCRIPT_DIR%public\downloads\v1_0"

if not exist "%APP_DIR%\rpa_studio.py" (
    if exist "%SCRIPT_DIR%rpa_studio.py" (
        set "APP_DIR=%SCRIPT_DIR%"
    ) else (
        echo [ERROR] File rpa_studio.py tidak ditemukan.
        pause
        exit /b 1
    )
)

pushd "%APP_DIR%"
where python >nul 2>nul
if %errorlevel%==0 (
    python rpa_studio.py
) else (
    echo [ERROR] Python tidak ditemukan di PATH.
    echo Jalankan manual menggunakan Python Embedded:
    echo   "C:\path\to\python.exe" "%APP_DIR%\rpa_studio.py"
    pause
    exit /b 1
)
popd
