@echo off
REM LocalLearn installer for Windows 10/11 (FR-02).
REM Installs Ollama, the Qwen3 4B model, and a pinned Open WebUI in its own venv.
REM No Docker, no admin rights beyond what Ollama's own installer asks for.

setlocal EnableDelayedExpansion
cd /d "%~dp0.."

set "LL_HOME=%USERPROFILE%\.locallearn"
set "VENV=%LL_HOME%\venv"
set "DATA=%LL_HOME%\data"
set "OWUI_VERSION=0.13.5"
set "MODEL=qwen3:4b-instruct-2507-q4_K_M"
set "PORT=8080"

echo ============================================
echo  LocalLearn installer
echo ============================================
echo.

REM --- 1. Prerequisites ---------------------------------------------------
where powershell >nul 2>nul
if errorlevel 1 (
  echo ERROR: PowerShell tidak ditemukan. Ini bukan Windows 10/11 yang lengkap.
  exit /b 1
)

echo [1/6] Memeriksa koneksi internet...
powershell -NoProfile -Command "try { (Invoke-WebRequest -UseBasicParsing -Uri 'https://pypi.org/simple/' -TimeoutSec 10).StatusCode | Out-Null; exit 0 } catch { exit 1 }"
if errorlevel 1 (
  echo.
  echo ERROR: Tidak ada koneksi internet.
  echo Instalasi butuh internet sekali saja, untuk mengunduh model dan paket.
  echo Setelah selesai, LocalLearn bisa dipakai 100%% offline.
  exit /b 1
)

echo [2/6] Memeriksa RAM...
for /f "usebackq delims=" %%M in (`powershell -NoProfile -Command "[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB,1)"`) do set "RAM_GB=%%M"
echo     RAM terdeteksi: !RAM_GB! GB
powershell -NoProfile -Command "if ([double]'!RAM_GB!' -lt 8) { Write-Host '    PERINGATAN: RAM di bawah 8 GB. Instalasi dilanjutkan, tapi model 4B mungkin lambat atau memakai swap.' -ForegroundColor Yellow; exit 0 }"

REM --- 2. Ollama ----------------------------------------------------------
echo [3/6] Memeriksa Ollama...
where ollama >nul 2>nul
if errorlevel 1 (
  echo     Ollama belum ada. Mengunduh installer resmi...
  powershell -NoProfile -Command "Invoke-WebRequest -UseBasicParsing -Uri 'https://ollama.com/download/OllamaSetup.exe' -OutFile \"$env:TEMP\OllamaSetup.exe\""
  if errorlevel 1 (
    echo ERROR: Gagal mengunduh Ollama. Cek koneksi lalu jalankan ulang skrip ini.
    exit /b 1
  )
  echo     Menjalankan installer Ollama (mungkin muncul dialog UAC)...
  "%TEMP%\OllamaSetup.exe" /SILENT
  if errorlevel 1 (
    echo ERROR: Instalasi Ollama gagal. Pasang manual dari https://ollama.com/download lalu jalankan ulang.
    exit /b 1
  )
  powershell -NoProfile -Command "Start-Sleep -Seconds 5" >nul
  where ollama >nul 2>nul
  if errorlevel 1 (
    echo ERROR: Ollama terpasang tetapi belum ada di PATH. Buka terminal baru lalu jalankan ulang skrip ini.
    exit /b 1
  )
)

echo [4/6] Memastikan server Ollama berjalan...
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing -Uri 'http://localhost:11434/api/version' -TimeoutSec 3 | Out-Null; exit 0 } catch { exit 1 }" >nul 2>nul
if errorlevel 1 (
  start "" /b ollama serve
  for /l %%i in (1,1,30) do (
    powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing -Uri 'http://localhost:11434/api/version' -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }" >nul 2>nul
    if not errorlevel 1 goto ollama_ready
    powershell -NoProfile -Command "Start-Sleep -Seconds 1" >nul
  )
  echo ERROR: Server Ollama tidak merespons di port 11434.
  exit /b 1
)
:ollama_ready

echo     Mengunduh model %MODEL% (~2.5 GB, sekali saja)...
ollama pull %MODEL%
if errorlevel 1 (
  echo ERROR: Gagal mengunduh model. Jalankan ulang skrip ini; unduhan dilanjutkan dari yang sudah ada.
  exit /b 1
)

REM --- 3. Python venv + Open WebUI ---------------------------------------
echo [5/6] Memasang Open WebUI %OWUI_VERSION% (CPU-only)...
where uv >nul 2>nul
if errorlevel 1 (
  echo     Memasang uv...
  powershell -NoProfile -Command "irm https://astral.sh/uv/install.ps1 | iex"
  set "PATH=%USERPROFILE%\.local\bin;%PATH%"
)
where uv >nul 2>nul
if errorlevel 1 (
  echo ERROR: uv tidak terpasang. Pasang manual dari https://docs.astral.sh/uv/ lalu jalankan ulang.
  exit /b 1
)

if not exist "%VENV%" (
  uv venv --python 3.12 "%VENV%"
  if errorlevel 1 (
    echo ERROR: Gagal membuat environment Python 3.12.
    exit /b 1
  )
)

REM PyTorch CPU build first, or pip pulls the CUDA wheels and blows the disk.
uv pip install --python "%VENV%\Scripts\python.exe" torch --index-url https://download.pytorch.org/whl/cpu
if errorlevel 1 (
  echo ERROR: Gagal memasang PyTorch CPU.
  exit /b 1
)

uv pip install --python "%VENV%\Scripts\python.exe" "open-webui==%OWUI_VERSION%" pymupdf pip
if errorlevel 1 (
  echo ERROR: Gagal memasang Open WebUI.
  exit /b 1
)

if not exist "%DATA%" mkdir "%DATA%"

REM --- 4. Install the Pipe ------------------------------------------------
echo [6/6] Memasang LocalLearn Pipe...
"%VENV%\Scripts\python.exe" "%~dp0..\scripts\install_pipe.py" --port %PORT%
if errorlevel 1 (
  echo ERROR: Gagal memasang Pipe ke Open WebUI.
  exit /b 1
)

echo.
echo ============================================
echo  Selesai.
echo  Jalankan: scripts\run-windows.bat
echo  Buka:     http://localhost:%PORT%
echo ============================================
endlocal
