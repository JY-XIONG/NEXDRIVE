@echo off
setlocal
cd /d "%~dp0..\backend"
if exist "..\.venv\Scripts\activate.bat" call "..\.venv\Scripts\activate.bat"
python -m pytest
python -m ruff check .
python -m compileall -q app tests
endlocal
