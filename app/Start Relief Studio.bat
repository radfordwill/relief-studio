@echo off
setlocal
cd /d "%~dp0"
if exist .venv\Scripts\python.exe goto run
py -3 -m venv .venv
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failed
:run
.venv\Scripts\python.exe app.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo Setup or startup failed. Install Python 3.11 or newer from python.org with Tcl/Tk and the Python launcher enabled. See README.md.
pause
