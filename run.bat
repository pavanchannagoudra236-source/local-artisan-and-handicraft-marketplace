@echo off
echo ========================================================
echo   CraftConnect - Local Artisan & Handicraft Marketplace
echo ========================================================
echo.
cd /d "%~dp0"

echo [1/2] Checking and installing dependencies...
python -m pip install -r requirements.txt

echo.
echo [2/2] Starting Flask server...
echo The website will be available at: http://127.0.0.1:5000
echo Press Ctrl+C to stop the server anytime.
echo.

python app.py
pause
