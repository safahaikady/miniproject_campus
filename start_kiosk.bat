@echo off
REM ==========================================================
REM  CampusVoice Kiosk - one-click launcher (Windows 10/11)
REM  Starts the Flask server and opens Chrome in kiosk mode.
REM  Press Alt+F4 to close the kiosk window.
REM ==========================================================
cd /d "%~dp0"
title CampusVoice Kiosk Server

if not exist venv\Scripts\python.exe (
  echo [setup] Creating virtual environment ...
  python -m venv venv
  call venv\Scripts\activate.bat
  pip install -r requirements.txt
) else (
  call venv\Scripts\activate.bat
)

REM optional: Sarvam AI cloud voice.  set your key below (leave empty for offline-only)
REM set SARVAM_API_KEY=your-key-here

start "CampusVoice Server" /min cmd /c "python app.py"
echo Waiting for the server ...
timeout /t 4 /nobreak >nul

set CHROME="C:\Program Files\Google\Chrome\Application\chrome.exe"
if not exist %CHROME% set CHROME="C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
if exist %CHROME% (
  start "" %CHROME% --kiosk --autoplay-policy=no-user-gesture-required --use-fake-ui-for-media-stream --disable-pinch --overscroll-history-navigation=0 --user-data-dir="%~dp0data\chrome_profile" http://localhost:5000
) else (
  start "" msedge --kiosk http://localhost:5000 --edge-kiosk-type=fullscreen --autoplay-policy=no-user-gesture-required
)
