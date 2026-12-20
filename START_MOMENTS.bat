@echo off
cd /d "%~dp0"
echo Moments ^& More is starting.
echo Open http://127.0.0.1:8000 in your browser once the server is ready.
echo Keep this window open while using the app.
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 backend\server.py
) else (
  python backend\server.py
)
echo.
pause
