@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo You-AI-Studio is not installed yet. Double-click INSTALL.bat first.
  pause
  exit /b 1
)
where ollama >nul 2>nul
if errorlevel 1 (
  echo Ollama was not found. Run INSTALL.bat again.
  pause
  exit /b 1
)
curl.exe -fsS http://127.0.0.1:11434/api/tags >nul 2>nul
if errorlevel 1 (
  echo Starting local Ollama service...
  start "" /min ollama serve
)
set OLLAMA_READY=0
for /L %%i in (1,1,30) do (
  curl.exe -fsS http://127.0.0.1:11434/api/tags >nul 2>nul
  if not errorlevel 1 (
    set OLLAMA_READY=1
    goto :ollama_ready
  )
  timeout /t 2 /nobreak >nul
)
:ollama_ready
if "%OLLAMA_READY%"=="0" (
  echo Ollama did not start. Restart Windows or run INSTALL.bat again.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
pause
