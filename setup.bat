@echo off
setlocal
echo ============================================
echo  TalentOS AI - one-time setup
echo  (takes a few minutes, needs internet)
echo ============================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [!] Python is not installed.
    echo     Get it from https://www.python.org/downloads/ and IMPORTANT:
    echo     tick "Add Python to PATH" during install. Then run me again.
    pause
    exit /b 1
)
where node >nul 2>nul
if errorlevel 1 (
    echo [!] Node.js is not installed.
    echo     Get the LTS version from https://nodejs.org and run me again.
    pause
    exit /b 1
)

echo [1/3] Setting up the backend engine...
cd /d "%~dp0backend"
if not exist venv (
    python -m venv venv
)
call venv\Scripts\pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo [!] Backend setup failed - check your internet connection.
    pause
    exit /b 1
)

echo [2/3] Setting up the website...
cd /d "%~dp0frontend"
call npm install --silent
if errorlevel 1 (
    echo [!] Frontend setup failed - check your internet connection.
    pause
    exit /b 1
)

echo [3/3] Done!
echo.
echo ============================================
echo  Setup complete. To start the app:
echo    1. double-click start-backend.bat
echo    2. double-click start-frontend.bat
echo    3. open http://localhost:3000
echo    login: demo@talentos.ai / demo1234
echo ============================================
pause
