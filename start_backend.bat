@echo off
setlocal

set "ROOT_DIR=%~dp0"
set "BACKEND_DIR=%ROOT_DIR%backend"
set "VENV_DIR=%BACKEND_DIR%\venv"
set "PYTHON_EXE=%VENV_DIR%\Scripts\python.exe"
set "PIP_EXE=%VENV_DIR%\Scripts\pip.exe"
set "REQUIREMENTS=%BACKEND_DIR%\requirements.txt"
set "RUN_FILE=%BACKEND_DIR%\run.py"
set "BOOTSTRAP_PY="

echo.
echo [1/7] Check backend directory...
if not exist "%BACKEND_DIR%" (
  echo [ERROR] backend directory not found: %BACKEND_DIR%
  pause
  exit /b 1
)

echo [2/7] Check run file...
if not exist "%RUN_FILE%" (
  echo [ERROR] run file not found: %RUN_FILE%
  pause
  exit /b 1
)

echo [3/7] Detect Python command...
where python >nul 2>nul
if not errorlevel 1 (
  set "BOOTSTRAP_PY=python"
) else (
  where py >nul 2>nul
  if not errorlevel 1 (
    set "BOOTSTRAP_PY=py"
  )
)

if "%BOOTSTRAP_PY%"=="" (
  echo [ERROR] Python not found in PATH. Install Python first.
  pause
  exit /b 1
)

echo [4/7] Enter backend directory...
cd /d "%BACKEND_DIR%"

echo [5/7] Check virtual environment...
if not exist "%PYTHON_EXE%" (
  echo Creating venv in "%VENV_DIR%" ...
  if /i "%BOOTSTRAP_PY%"=="py" (
    py -3 -m venv "%VENV_DIR%"
  ) else (
    python -m venv "%VENV_DIR%"
  )
  if errorlevel 1 (
    echo [ERROR] Failed to create venv.
    pause
    exit /b 1
  )
)

echo [6/7] Install dependencies...
if exist "%REQUIREMENTS%" (
  "%PYTHON_EXE%" -m pip install -r "%REQUIREMENTS%"
  if errorlevel 1 (
    echo [ERROR] Dependency installation failed.
    pause
    exit /b 1
  )
) else (
  echo [WARN] requirements.txt not found, skip install.
)

echo [7/7] Start backend service...
echo URL: http://127.0.0.1:5000/login
echo Press Ctrl+C to stop.
echo.
"%PYTHON_EXE%" "%RUN_FILE%"

echo.
echo Backend exited.
pause
endlocal
