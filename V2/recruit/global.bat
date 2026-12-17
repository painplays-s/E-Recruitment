@echo off
TITLE E-Recruitment App & Tailscale Funnel
COLOR 0A

echo ========================================================
echo   Starting E-Recruitment App & Tailscale Funnel
echo ========================================================
echo.

:: 1. Navigate to your project folder
cd /d "C:\Users\USER\Desktop\E-Recruitment\V2\recruit"

:: 2. Ensure Tailscale Funnel is running with the new machine name
echo [1/2] Updating Tailscale Funnel bindings...
tailscale funnel --bg 5000
echo.

:: 3. Activate virtual environment and start the Flask server
echo [2/2] Starting Flask server (myenv)...
echo.
echo   Public Applicants : https://cppipr.tail2bb046.ts.net/
echo   Public Admin      : https://cppipr.tail2bb046.ts.net/cppipr-cms
echo.
echo   (Close this window or press Ctrl+C to stop the Flask server)
echo ========================================================
echo.

call myenv\Scripts\activate.bat
python run.py

pause