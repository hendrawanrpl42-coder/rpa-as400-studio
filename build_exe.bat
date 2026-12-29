@echo off
setlocal
title Build RPA AS/400 Studio EXE

set "SCRIPT_DIR=%~dp0"
set "APP_DIR=%SCRIPT_DIR%public\downloads\v22_31"

if not exist "%APP_DIR%\rpa_studio.py" (
    if exist "%SCRIPT_DIR%rpa_studio.py" (
        set "APP_DIR=%SCRIPT_DIR%"
    ) else (
        echo [ERROR] File rpa_studio.py tidak ditemukan.
        pause
        exit /b 1
    )
)

echo [1/3] Memasang/mengecek PyInstaller dan dependency...
python -m pip install -r "%SCRIPT_DIR%requirements.txt" pyinstaller

echo [2/3] Membangun versi Folder (--onedir, aman dari false positive EDR)...
pyinstaller --onedir --noconsole --clean --noconfirm --name RPA_Studio_App ^
  --paths "%APP_DIR%" ^
  --hidden-import=studio_ui ^
  --hidden-import=rpa_table_core ^
  --hidden-import=rpa_integrations ^
  --hidden-import=rpa_engine_as400 ^
  --hidden-import=rpa_mail_owa ^
  --hidden-import=pyodbc ^
  --hidden-import=openpyxl ^
  --hidden-import=PIL ^
  --collect-submodules=openpyxl ^
  "%APP_DIR%\rpa_studio.py"

echo [3/3] Membangun versi Standalone 1-EXE (--onefile)...
pyinstaller --onefile --noconsole --clean --noconfirm --name RPA_AS400_Studio ^
  --paths "%APP_DIR%" ^
  --hidden-import=studio_ui ^
  --hidden-import=rpa_table_core ^
  --hidden-import=rpa_integrations ^
  --hidden-import=rpa_engine_as400 ^
  --hidden-import=rpa_mail_owa ^
  --hidden-import=pyodbc ^
  --hidden-import=openpyxl ^
  --hidden-import=PIL ^
  --collect-submodules=openpyxl ^
  "%APP_DIR%\rpa_studio.py"

echo.
echo [SELESAI] Hasil build tersedia di:
echo   - dist\RPA_Studio_App\RPA_Studio_App.exe   (mode folder / anti-EDR)
echo   - dist\RPA_AS400_Studio.exe                (mode 1 file EXE)
pause
