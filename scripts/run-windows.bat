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
REM Satu pengguna: pendaftaran terbuka berarti siapa pun yang bisa menjangkau
REM port ini boleh membuat akun. Nyalakan hanya kalau memang mau multi-user.
set "ENABLE_SIGNUP=false"

REM Session-signing key: generated once per installation and reused, never a
REM value published in the repository (a fixed key lets anyone who reads the
REM repo decrypt stored secrets such as MFA/OAuth/valve values).
if not exist "%LL_HOME%" mkdir "%LL_HOME%"

REM Regenerate whenever the key is missing or too short: a failed generator
REM leaves a 0-byte file behind, and "if not exist" would then keep it forever.
set "KEY_SIZE=0"
if exist "%LL_HOME%\secret.key" for %%A in ("%LL_HOME%\secret.key") do set "KEY_SIZE=%%~zA"
if %KEY_SIZE% LSS 64 (
  REM RandomNumberGenerator exists on the PowerShell 5.1 that ships with
  REM Windows; Get-Random is not a cryptographic source and ToHexString needs PS 7.
  powershell -NoProfile -Command "$b=New-Object 'byte[]' 32; $r=[System.Security.Cryptography.RandomNumberGenerator]::Create(); $r.GetBytes($b); -join ($b | ForEach-Object { $_.ToString('x2') })" > "%LL_HOME%\secret.key"
)
set "WEBUI_SECRET_KEY="
set /p WEBUI_SECRET_KEY=<"%LL_HOME%\secret.key"
if not defined WEBUI_SECRET_KEY (
  echo ERROR: gagal membuat kunci sesi di "%LL_HOME%\secret.key". Hapus file itu lalu jalankan ulang.
  exit /b 1
)

REM Satu pengguna: pendaftaran terbuka berarti siapa pun yang bisa menjangkau
REM port ini boleh membuat akun. Nyalakan hanya kalau memang mau multi-user.
set "ENABLE_SIGNUP=false"

REM Session-signing key: generated once per installation and reused, never a
REM value published in the repository (a fixed key lets anyone who reads the
REM repo decrypt stored secrets such as MFA/OAuth/valve values).
if not exist "%LL_HOME%" mkdir "%LL_HOME%"
if not exist "%LL_HOME%\secret.key" (
  REM RandomNumberGenerator works on the PowerShell 5.1 that ships with Windows;
  REM Get-Random is not a cryptographic source and ToHexString needs PS 7.
  powershell -NoProfile -Command "$b=New-Object 'byte[]' 32; $r=[System.Security.Cryptography.RandomNumberGenerator]::Create(); $r.GetBytes($b); -join ($b | ForEach-Object { $_.ToString('x2') })" > "%LL_HOME%\secret.key"
)
set "WEBUI_SECRET_KEY="
set /p WEBUI_SECRET_KEY=<"%LL_HOME%\secret.key"
if not defined WEBUI_SECRET_KEY (
  echo ERROR: gagal membuat kunci sesi di "%LL_HOME%\secret.key". Hapus file itu lalu jalankan ulang.
  exit /b 1
)

start "" "http://localhost:%PORT%"
"%VENV%\Scripts\open-webui.exe" serve --port %PORT%
endlocal
