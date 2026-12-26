@echo off
setlocal
cd /d "%~dp0"
echo ==========================================
echo          PRAYER FOCUS - WINDOWS BUILD
echo ==========================================
where py >nul 2>nul
if errorlevel 1 (
  echo Python Launcher not found. Install Python 3.10+ from python.org.
  pause
  exit /b 1
)
py -3 -m pip install --upgrade pip
py -3 -m pip install pyinstaller
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "PrayerFocus" ^
  --add-data "quran_reflections_en.json;." ^
  prayer_focus.py
if errorlevel 1 (
  echo Build failed. Review the error above.
  pause
  exit /b 1
)
echo.
echo Build complete: dist\PrayerFocus.exe
pause
