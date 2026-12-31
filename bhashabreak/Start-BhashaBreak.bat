@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if exist ".venv\Scripts\python.exe" goto deps
where py >nul 2>&1
if errorlevel 1 goto fallback
py -3.11 -m venv .venv
if not errorlevel 1 goto deps
:fallback
python -m venv .venv
if errorlevel 1 goto failed
:deps
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import fastapi,uvicorn,openai,groq,dotenv,httpx" >nul 2>&1
if not errorlevel 1 goto launch
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto failed
:launch
"%PY%" app\server.py
if not errorlevel 1 exit /b 0
:failed
echo Could not start BhashaBreak. Check Python installation and the message above.
pause
exit /b 1
