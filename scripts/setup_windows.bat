@echo off
setlocal
cd /d "%~dp0.."
py -3 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist config.yaml copy config.example.yaml config.yaml
echo Setup finished. Start with scripts\start_windows.bat
pause
