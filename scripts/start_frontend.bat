@echo off
setlocal
cd /d "%~dp0..\frontend"
if exist "..\.venv\Scripts\activate.bat" call "..\.venv\Scripts\activate.bat"
python -m streamlit run app.py --server.port 8501
endlocal
