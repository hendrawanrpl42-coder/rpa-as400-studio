@echo off
setlocal
title Build RPA AS/400 Studio v1.0 EXE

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

echo [1/3] Memasang/mengecek PyInstaller dan dependency...
python -m pip install -r "%SCRIPT_DIR%requirements.txt" pyinstaller

echo [2/3] Membangun versi Folder (--onedir, aman dari false positive EDR)...
pyinstaller --onedir --noconsole --clean --noconfirm --name RPA_Studio_App ^
  --paths "%APP_DIR%" ^
  --distpath "%SCRIPT_DIR%dist\onedir" ^
  --workpath "%SCRIPT_DIR%build_out\work_onedir" ^
  --specpath "%SCRIPT_DIR%build_out\spec_onedir" ^
  --hidden-import=studio_ui ^
  --hidden-import=rpa_table_core ^
  --hidden-import=rpa_integrations ^
  --hidden-import=rpa_engine_as400 ^
  --hidden-import=rpa_mail_owa ^
  --hidden-import=pyodbc ^
  --hidden-import=openpyxl ^
  --hidden-import=openpyxl.styles ^
  --hidden-import=openpyxl.utils ^
  --hidden-import=openpyxl.drawing.image ^
  --hidden-import=PIL ^
  --hidden-import=PIL.Image ^
  --hidden-import=PIL.ImageDraw ^
  --hidden-import=PIL.ImageFont ^
  "%APP_DIR%\rpa_studio.py"

echo [3/3] Membangun versi Standalone 1-EXE (--onefile)...
pyinstaller --onefile --noconsole --clean --noconfirm --name RPA_AS400_Studio_v1.0 ^
  --paths "%APP_DIR%" ^
  --distpath "%SCRIPT_DIR%dist\onefile" ^
  --workpath "%SCRIPT_DIR%build_out\work_onefile" ^
  --specpath "%SCRIPT_DIR%build_out\spec_onefile" ^
  --hidden-import=studio_ui ^
  --hidden-import=rpa_table_core ^
  --hidden-import=rpa_integrations ^
  --hidden-import=rpa_engine_as400 ^
  --hidden-import=rpa_mail_owa ^
  --hidden-import=pyodbc ^
  --hidden-import=openpyxl ^
  --hidden-import=openpyxl.styles ^
  --hidden-import=openpyxl.utils ^
  --hidden-import=openpyxl.drawing.image ^
  --hidden-import=PIL ^
  --hidden-import=PIL.Image ^
  --hidden-import=PIL.ImageDraw ^
  --hidden-import=PIL.ImageFont ^
  "%APP_DIR%\rpa_studio.py"

echo.
echo [SELESAI] Hasil build tersedia di:
echo   - dist\onedir\RPA_Studio_App\RPA_Studio_App.exe   (mode folder / anti-EDR)
echo   - dist\onefile\RPA_AS400_Studio_v1.0.exe          (mode 1 file EXE)
pause
