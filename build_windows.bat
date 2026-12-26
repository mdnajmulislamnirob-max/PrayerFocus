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
py -3 -m pip install pyinstaller pillow pystray
if errorlevel 1 (
  echo Dependency installation failed.
  pause
  exit /b 1
)
py -3 tools\generate_icons.py
if errorlevel 1 (
  echo Icon generation failed.
  pause
  exit /b 1
)
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "PrayerFocus" --icon "assets\prayer_focus.ico" --collect-all pystray ^
  --add-data "quran_reflections_en.json;." ^
  --add-data "assets\prayer_focus_logo.png;." ^
  prayer_focus.py
if errorlevel 1 (
  echo Build failed. Review the error above.
  pause
  exit /b 1
)
echo.
echo Build complete: dist\PrayerFocus.exe
pause
