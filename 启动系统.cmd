@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=0"
set "PYTHONIOENCODING=utf-8"
set "HF_HUB_OFFLINE=1"
set "PY=..\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" -c "import urllib.request,json;assert json.load(urllib.request.urlopen('http://127.0.0.1:7866/meta',timeout=2))['version']=='Qwen3.5-4B'" >nul 2>&1
if not errorlevel 1 (
 if not defined DEMO_TEST start "" http://127.0.0.1:7866/
 exit /b
)
"%PY%" -c "import socket,sys;s=socket.socket();sys.exit(int(s.connect_ex(('127.0.0.1',7866))==0))"
if errorlevel 1 (
 echo Port 7866 is busy. Close the previous demo first.
 pause
 exit /b 1
)
if not defined DEMO_TEST set "OPEN_BROWSER=1"
echo Qwen3.5-4B is starting. Wait for the browser. Press Ctrl+C to stop.
"%PY%" -u app.py
if errorlevel 1 pause
