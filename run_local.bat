@echo off
setlocal
cd /d "%~dp0"
set "PY_CMD="
set "PYTHONUTF8=1"
set "PYTHONUNBUFFERED=1"

rem Use the project's Python 3.12 runtime.
py -3.12 --version >nul 2>&1
if not errorlevel 1 set "PY_CMD=py -3.12"

if not defined PY_CMD (
    python -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>&1
    if not errorlevel 1 set "PY_CMD=python"
)

if not defined PY_CMD (
    echo ERROR: Python 3.12 was not found.
    echo Install Python 3.12 from https://www.python.org/downloads/
    echo Enable the Python Launcher or add python.exe to PATH.
    pause
    exit /b 1
)

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>&1
    if errorlevel 1 (
        echo Existing virtual environment is not Python 3.12. Recreating it...
        rmdir /s /q ".venv"
    )
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating the local virtual environment...
    %PY_CMD% -m venv .venv
    if errorlevel 1 goto setup_failed
)

set "VENV_PYTHON=%CD%\.venv\Scripts\python.exe"

echo Installing or checking project dependencies...
"%VENV_PYTHON%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto setup_failed

if not exist ".env" (
    if not exist ".env.example" (
        echo ERROR: .env.example is missing.
        goto setup_failed
    )
    copy /Y ".env.example" ".env" >nul
    if errorlevel 1 goto setup_failed
    echo Created .env from .env.example.
    start "" notepad "%CD%\.env"
    echo Add your Discord bot token and Gemini API key, save the file, then return here.
    pause >nul
)

:check_required_keys
"%VENV_PYTHON%" -c "from dotenv import dotenv_values; import sys; values=dotenv_values('.env'); required=('DISCORD_TOKEN','GEMINI_API_KEY'); missing=[key for key in required if not values.get(key) or values[key].strip().lower().startswith(('your_', 'replace_me', 'placeholder_')) or values[key].strip().lower() in ('changeme', 'change_me', 'paste_key_here')]; print('Missing or placeholder values: ' + ', '.join(missing) if missing else 'Required local credentials are configured.'); sys.exit(1 if missing else 0)"
if errorlevel 1 (
    echo Please enter real DISCORD_TOKEN and GEMINI_API_KEY values in .env.
    start "" notepad "%CD%\.env"
    pause >nul
    goto check_required_keys
)

"%VENV_PYTHON%" -c "from dotenv import dotenv_values; values=dotenv_values('.env'); print('Groq fallback: enabled.' if values.get('GROQ_API_KEY') else 'Groq fallback: disabled (GROQ_API_KEY is optional).')"

echo.
echo Starting Leuce and Mintha Discord Bot...
echo Dashboard: http://127.0.0.1:10000/
echo Health:    http://127.0.0.1:10000/health
echo Press Ctrl+C to stop.
echo.
"%VENV_PYTHON%" main.py
set "BOT_EXIT_CODE=%ERRORLEVEL%"
echo.
echo Leuce and Mintha Discord Bot has stopped.
pause
exit /b %BOT_EXIT_CODE%

:setup_failed
echo.
echo ERROR: Local setup failed. Check the message above.
pause
exit /b 1
