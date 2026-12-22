@echo off
cd /d "%~dp0"
start "EuroNest Live Scraper" cmd /c "py flatpulse-app\server.py"
timeout /t 2 >nul
start "" "http://127.0.0.1:8765/index.html"
