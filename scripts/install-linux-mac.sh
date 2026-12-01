#!/usr/bin/env bash
# LocalLearn installer for Linux and macOS (FR-01).
# Ollama + Qwen3 4B + pinned Open WebUI in its own venv, CPU-only PyTorch.
set -euo pipefail

cd "$(dirname "$0")/.."

LL_HOME="${LOCALLEARN_HOME:-$HOME/.locallearn}"
VENV="$LL_HOME/venv"
DATA="$LL_HOME/data"
OWUI_VERSION="0.13.5"
MODEL="qwen3:4b-instruct-2507-q4_K_M"
PORT="${PORT:-8080}"

say() { printf '%s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

say "============================================"
say " LocalLearn installer"
say "============================================"

# --- 1. Prerequisites ------------------------------------------------------
case "$(uname -s)" in
  Linux)  say "OS: Linux";;
  Darwin) say "OS: macOS";;
  *) die "OS tidak didukung. LocalLearn diuji di Linux, macOS, dan Windows.";;
esac

say "[1/6] Memeriksa koneksi internet..."
if ! curl -fsS --max-time 10 https://pypi.org/simple/ >/dev/null; then
  say "ERROR: Tidak ada koneksi internet."
  say "Instalasi butuh internet sekali saja. Setelah selesai, LocalLearn 100% offline."
  exit 1
fi

say "[2/6] Memeriksa RAM..."
if command -v free >/dev/null 2>&1; then
  RAM_GB=$(awk '/MemTotal/ {printf "%.1f", $2/1048576}' /proc/meminfo)
elif command -v sysctl >/dev/null 2>&1; then
  RAM_GB=$(echo "$(sysctl -n hw.memsize) / 1073741824" | bc -l | xargs printf "%.1f")
else
  RAM_GB="unknown"
fi
say "    RAM terdeteksi: ${RAM_GB} GB"
if [ "$RAM_GB" != "unknown" ] && awk "BEGIN{exit !($RAM_GB < 8)}"; then
  say "    PERINGATAN: RAM di bawah 8 GB. Instalasi dilanjutkan, tapi model 4B bisa lambat."
fi

# --- 2. Ollama -------------------------------------------------------------
say "[3/6] Memeriksa Ollama..."
if ! command -v ollama >/dev/null 2>&1; then
  say "    Memasang Ollama..."
  if [ "$(uname -s)" = "Darwin" ]; then
    if command -v brew >/dev/null 2>&1; then
      brew install ollama || die "Gagal memasang Ollama lewat Homebrew."
    else
      die "Homebrew tidak ada. Pasang Ollama dari https://ollama.com/download lalu jalankan ulang."
    fi
  else
    curl -fsSL https://ollama.com/install.sh | sh || die "Gagal memasang Ollama."
  fi
  command -v ollama >/dev/null 2>&1 || die "Ollama terpasang tetapi tidak ada di PATH. Buka terminal baru."
fi

say "[4/6] Memastikan server Ollama berjalan..."
if ! curl -fsS --max-time 3 http://localhost:11434/api/version >/dev/null 2>&1; then
  (ollama serve >/dev/null 2>&1 &) || true
  for _ in $(seq 1 30); do
    curl -fsS --max-time 2 http://localhost:11434/api/version >/dev/null 2>&1 && break
    sleep 1
  done
  curl -fsS --max-time 2 http://localhost:11434/api/version >/dev/null 2>&1 \
    || die "Server Ollama tidak merespons di port 11434."
fi

say "    Mengunduh model $MODEL (~2.5 GB, sekali saja)..."
ollama pull "$MODEL" || die "Gagal mengunduh model. Jalankan ulang; unduhan dilanjutkan."

# --- 3. Python venv + Open WebUI ------------------------------------------
say "[5/6] Memasang Open WebUI $OWUI_VERSION (CPU-only)..."
if ! command -v uv >/dev/null 2>&1; then
  say "    Memasang uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi
command -v uv >/dev/null 2>&1 || die "uv tidak terpasang."

if [ ! -d "$VENV" ]; then
  uv venv --python 3.12 "$VENV" || die "Gagal membuat environment Python 3.12."
fi

PY="$VENV/bin/python"
[ -x "$PY" ] || PY="$VENV/Scripts/python.exe"

# CPU build first so pip does not resolve the CUDA wheels (Linux x86_64 only;
# macOS wheels are CPU by default).
uv pip install --python "$PY" torch --index-url https://download.pytorch.org/whl/cpu \
  || die "Gagal memasang PyTorch CPU."
uv pip install --python "$PY" "open-webui==$OWUI_VERSION" pymupdf pip \
  || die "Gagal memasang Open WebUI."

mkdir -p "$DATA"

# --- 4. Pipe + summary ----------------------------------------------------
say "[6/6] Memasang LocalLearn Pipe..."
say "    Open WebUI akan dijalankan sebentar di latar belakang untuk memasang Pipe."

(
  export DATA_DIR="$DATA"
  export BYPASS_EMBEDDING_AND_RETRIEVAL=true
  # Tanpa login: satu pengguna lokal, UI langsung masuk. API tetap butuh token,
# tapi signin menerima apa saja, jadi tidak ada sandi yang disimpan atau diketik.
export WEBUI_AUTH=false
export ENABLE_SIGNUP=false
  mkdir -p "$LL_HOME"
  SECRET_FILE="$LL_HOME/secret.key"
  if [ ! -s "$SECRET_FILE" ] || [ "$(wc -c < "$SECRET_FILE")" -lt 64 ]; then
    (umask 077; "$PY" -c 'import secrets; print(secrets.token_hex(32))' > "$SECRET_FILE")
  fi
  WEBUI_SECRET_KEY="$(cat "$SECRET_FILE")"
if [ -z "$WEBUI_SECRET_KEY" ]; then
  echo "ERROR: kunci sesi kosong di $SECRET_FILE. Hapus file itu lalu jalankan ulang." >&2
  exit 1
fi
export WEBUI_SECRET_KEY
  "$VENV/bin/open-webui" serve --host 127.0.0.1 --port "$PORT"
) >"$LL_HOME/open-webui-install.log" 2>&1 &
OWUI_PID=$!
trap 'kill $OWUI_PID 2>/dev/null || true' EXIT

"$PY" scripts/install_pipe.py --port "$PORT" || {
  say "ERROR: Gagal memasang Pipe. Log: $LL_HOME/open-webui-install.log"
  exit 1
}

kill $OWUI_PID 2>/dev/null || true
trap - EXIT

say ""
say "============================================"
say " Selesai."
say " Jalankan: scripts/run-linux-mac.sh"
say " Buka:     http://localhost:$PORT"
say "============================================"
