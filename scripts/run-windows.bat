@echo off
REM Start LocalLearn: Ollama + Open WebUI in one command (FR-03).

setlocal
cd /d "%~dp0.."

set "LL_HOME=%USERPROFILE%\.locallearn"
set "VENV=%LL_HOME%\venv"
set "DATA=%LL_HOME%\data"
set "PORT=8080"

where ollama >nul 2>nul
if errorlevel 1 (
  echo ERROR: Ollama belum terpasang. Jalankan scripts\install-windows.bat dulu.
  exit /b 1
)

if not exist "%VENV%\Scripts\open-webui.exe" (
  echo ERROR: Open WebUI belum terpasang. Jalankan scripts\install-windows.bat dulu.
  exit /b 1
)

echo Memastikan Ollama berjalan...
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing -Uri 'http://localhost:11434/api/version' -TimeoutSec 3 | Out-Null } catch { Start-Process -NoNewWindow -FilePath 'ollama' -ArgumentList 'serve' }" >nul 2>nul
powershell -NoProfile -Command "Start-Sleep -Seconds 3" >nul

echo Membuka Open WebUI di http://localhost:%PORT%
echo (Tekan Ctrl+C untuk berhenti.)

REM Open WebUI imports a hardcoded /tmp path on Windows; point TMPDIR at a real
REM directory or the server dies on startup. See README > Troubleshooting.
set "TMPDIR=%TEMP%"
set "DATA_DIR=%DATA%"
set "BYPASS_EMBEDDING_AND_RETRIEVAL=true"
set "ENABLE_SIGNUP=true"
set "WEBUI_SECRET_KEY=locallearn"

start "" "http://localhost:%PORT%"
"%VENV%\Scripts\open-webui.exe" serve --port %PORT%
endlocal
