@echo off
setlocal
cd /d "%~dp0"
echo FinSight AI setup - Python 3.12 and Node 24
where py >nul 2>nul || (echo Python launcher not found. Install Python 3.12. & pause & exit /b 1)
where npm >nul 2>nul || (echo Node.js/npm not found. Install Node.js 24. & pause & exit /b 1)
if not exist backend\.venv\Scripts\python.exe (
  py -3.12 -m venv backend\.venv || (echo Could not create virtual environment. & pause & exit /b 1)
)
if not exist .env copy .env.example .env >nul
if not exist frontend\.env.local copy frontend\.env.example frontend\.env.local >nul
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt || (echo Backend dependency installation failed. & pause & exit /b 1)
pushd backend
.venv\Scripts\python.exe -m pytest -q || (popd & echo Backend tests failed. & pause & exit /b 1)
popd
pushd frontend
call npm ci || (popd & echo Frontend dependency installation failed. & pause & exit /b 1)
call npm run build || (popd & echo Frontend build failed. & pause & exit /b 1)
call npm run lint || (popd & echo Frontend lint failed. & pause & exit /b 1)
popd
echo Setup complete. Run start.bat to open the application.
pause
