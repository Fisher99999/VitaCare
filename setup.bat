@echo off
setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

title VitaCare Setup

echo ===============================================
echo  VitaCare Setup - Environment and Dependencies
echo ===============================================
echo.

REM Detect Python interpreter and ensure compatibility
echo [INFO] Detecting Python interpreter...
set "PYTHON_CMD="
set "PYTHON_ARGS="

where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    py -3 --version >nul 2>nul
    if %ERRORLEVEL% EQU 0 (
        set "PYTHON_CMD=py"
        set "PYTHON_ARGS=-3"
    )
)

if not defined PYTHON_CMD (
    where python3 >nul 2>nul
    if %ERRORLEVEL% EQU 0 (
        set "PYTHON_CMD=python3"
    )
)

if not defined PYTHON_CMD (
    where python >nul 2>nul
    if %ERRORLEVEL% EQU 0 (
        set "PYTHON_CMD=python"
    )
)

if not defined PYTHON_CMD (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.7 or higher and add it to your PATH.
    pause
    exit /b 1
)

if defined PYTHON_ARGS (
    set "PY_EXEC=%PYTHON_CMD% %PYTHON_ARGS%"
) else (
    set "PY_EXEC=%PYTHON_CMD%"
)

for /f "tokens=2 delims= " %%a in ('%PY_EXEC% --version 2^>^&1') do set "python_version=%%a"
if not defined python_version (
    echo [ERROR] Unable to determine Python version using %PY_EXEC%.
    pause
    exit /b 1
)

for /f "tokens=1,2 delims=." %%i in ("!python_version!") do (
    set "PYTHON_MAJOR=%%i"
    set "PYTHON_MINOR=%%j"
)

if not defined PYTHON_MAJOR (
    echo [ERROR] Unable to parse Python version "!python_version!".
    pause
    exit /b 1
)

if not defined PYTHON_MINOR set "PYTHON_MINOR=0"

if !PYTHON_MAJOR! LSS 3 (
    echo [ERROR] Python 3.7 or higher is required. Found version !python_version!
    pause
    exit /b 1
)

if !PYTHON_MAJOR! EQU 3 if !PYTHON_MINOR! LSS 7 (
    echo [ERROR] Python 3.7 or higher is required. Found version !python_version!
    pause
    exit /b 1
)

echo [INFO] Python !python_version! is installed and compatible via command: %PY_EXEC%

REM Create and activate virtual environment
if not exist .venv (
    echo [INFO] Creating virtual environment...
    call %PY_EXEC% -m venv .venv
    if %ERRORLEVEL% NEQ 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)

echo [INFO] Activating virtual environment...
call .venv\Scripts\activate.bat
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to activate virtual environment.
    pause
    exit /b 1
)

REM Install/upgrade pip and setuptools
echo [INFO] Updating pip and setuptools...
call %PY_EXEC% -m pip install --upgrade pip setuptools wheel
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to update pip and setuptools.
    pause
    exit /b 1
)

REM Install required packages
echo [INFO] Installing required packages...
call %PY_EXEC% -m pip install kivy[base] kivy-deps.angle kivy-deps.glew kivy-deps.sdl2 django djangorestframework django-cors-headers requests python-dotenv pillow psycopg2-binary
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to install required packages.
    pause
    exit /b 1
)

REM Check if requirements.txt exists and install dependencies
if exist requirements.txt (
    echo [INFO] Installing requirements from requirements.txt...
    call %PY_EXEC% -m pip install -r requirements.txt
    if %ERRORLEVEL% NEQ 0 (
        echo [WARNING] Some requirements failed to install. Continuing...
    )
)

REM Setup Django database
echo [INFO] Setting up Django database...
pushd vitacare

REM Create new migrations
echo [INFO] Creating new database migrations...
call %PY_EXEC% manage.py makemigrations --noinput
if %ERRORLEVEL% NEQ 0 (
    echo [WARNING] Some migrations might not have been created.
)

REM Apply migrations
echo [INFO] Applying database migrations...
call %PY_EXEC% manage.py migrate --noinput
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to apply database migrations.
    popd
    pause
    exit /b 1
)

echo [SUCCESS] Database setup completed successfully.
popd

echo.
echo ===============================================
echo [SUCCESS] Setup completed successfully!
echo.
echo To start the server, run: server_launch.bat
echo To start the Kivy app, run: kivy_launch.bat
echo ===============================================
echo.
pause
