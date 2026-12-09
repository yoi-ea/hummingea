@echo off
setlocal
cd /d "%~dp0"

echo ================================================
echo   HummingEA - Single-PC Windows Launcher
echo ================================================

if not exist ".env" (
  if exist ".env.example" (
    copy /Y ".env.example" ".env" >nul
    echo Created .env from .env.example (safe paper mode).
  )
)

where uv >nul 2>&1
if %errorlevel%==0 (
  if not exist ".venv\Scripts\python.exe" (
    echo Creating Python 3.12 virtual environment with uv...
    uv venv --python 3.12 .venv
  )
  echo Installing / syncing HummingEA dependencies...
  uv pip install --python .venv\Scripts\python.exe -e .
) else (
  where py >nul 2>&1
  if %errorlevel%==0 (
    if not exist ".venv\Scripts\python.exe" (
      echo Creating Python 3.12 virtual environment...
      py -3.12 -m venv .venv
    )
  ) else (
    if not exist ".venv\Scripts\python.exe" (
      echo Creating Python virtual environment...
      python -m venv .venv
    )
  )
  echo Installing / syncing HummingEA dependencies...
  .venv\Scripts\python.exe -m pip install --upgrade pip
  .venv\Scripts\python.exe -m pip install -e .
)

echo.
echo Starting HummingEA Dashboard at http://127.0.0.1:8000 ...
start "" "http://127.0.0.1:8000"
.venv\Scripts\python.exe -m hummingea serve
pause
