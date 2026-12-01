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

REM Session-signing key: generated once per installation and reused, never a
REM value published in the repository (a fixed key lets anyone who reads the
REM repo decrypt stored secrets such as MFA/OAuth/valve values).
if not exist "%LL_HOME%\secret.key" (
  powershell -NoProfile -Command "[Convert]::ToHexString((1..32 | ForEach-Object { Get-Random -Maximum 256 })).ToLower()" > "%LL_HOME%\secret.key"
)
set /p WEBUI_SECRET_KEY=<"%LL_HOME%\secret.key"

start "" "http://localhost:%PORT%"
"%VENV%\Scripts\open-webui.exe" serve --port %PORT%
endlocal
