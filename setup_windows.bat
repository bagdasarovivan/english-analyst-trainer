@echo off
cd /d %~dp0

if not exist .venv (
    echo Creating virtual environment...
    python -m venv .venv
)

call .venv\Scripts\activate
pip install -r requirements.txt

echo Done. Now start GUI via start_gui_windows.vbs
pause
