@echo off
setlocal
cd /d "%~dp0..\backend"
if exist "..\.venv\Scripts\activate.bat" call "..\.venv\Scripts\activate.bat"
python -m uvicorn app.main:app --reload --port 8000
endlocal
