@echo off
cd /d "%~dp0"
if not exist backend\.venv\Scripts\python.exe (echo Run setup.bat first. & pause & exit /b 1)
if not exist frontend\node_modules (echo Run setup.bat first. & pause & exit /b 1)
start "FinSight AI Backend" cmd /k ""%~dp0start-backend.bat""
start "FinSight AI Frontend" cmd /k ""%~dp0start-frontend.bat""
timeout /t 5 /nobreak >nul
start "" http://localhost:5173
