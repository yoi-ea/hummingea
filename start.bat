@echo off
setlocal
cd /d "%~dp0"

echo ================================================
echo   HummingEA - Single-PC Windows Launcher
echo ================================================

if not exist ".env" if exist ".env.example" (
  copy /Y ".env.example" ".env" >nul
  echo Created .env from .env.example - safe paper mode.
)

where uv >nul 2>&1
if not errorlevel 1 goto :setup_uv

if exist ".venv\Scripts\python.exe" goto :install_pip

where py >nul 2>&1
if errorlevel 1 goto :try_python

echo Trying Python 3.12 via py launcher...
py -3.12 -m venv .venv >nul 2>&1
if not errorlevel 1 goto :install_pip

echo Creating virtual environment with default py launcher...
py -m venv .venv
if not errorlevel 1 goto :install_pip

:try_python
where python >nul 2>&1
if errorlevel 1 (
  echo ERROR: Python was not found on PATH. Install Python 3.12 from https://www.python.org/downloads/
  pause
  exit /b 1
)
echo Creating virtual environment with python...
python -m venv .venv
if errorlevel 1 goto :fail
goto :install_pip

:setup_uv
if not exist ".venv\Scripts\python.exe" (
  echo Creating Python 3.12 virtual environment with uv...
  uv venv --python 3.12 .venv
  if errorlevel 1 goto :fail
)
echo Installing HummingEA dependencies with uv...
uv pip install --python ".venv\Scripts\python.exe" -e .
if errorlevel 1 goto :fail
goto :launch

:install_pip
echo Installing HummingEA dependencies with pip...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pip install -e .
if errorlevel 1 goto :fail

:launch
echo.
echo Starting HummingEA Dashboard at http://127.0.0.1:8088 ...
start "" /b cmd /c "ping -n 3 127.0.0.1 >nul & start http://127.0.0.1:8088"
".venv\Scripts\python.exe" -m hummingea serve
goto :end

:fail
echo.
echo Setup failed. Please copy or screenshot the error above.
pause
exit /b 1

:end
pause
