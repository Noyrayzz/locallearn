#!/usr/bin/env bash
# Start LocalLearn: Ollama + Open WebUI in one command (FR-03).
set -euo pipefail

LL_HOME="${LOCALLEARN_HOME:-$HOME/.locallearn}"
VENV="$LL_HOME/venv"
DATA="$LL_HOME/data"
PORT="${PORT:-8080}"

command -v ollama >/dev/null 2>&1 \
  || { echo "ERROR: Ollama belum terpasang. Jalankan scripts/install-linux-mac.sh dulu."; exit 1; }
[ -x "$VENV/bin/open-webui" ] || [ -x "$VENV/Scripts/open-webui.exe" ] \
  || { echo "ERROR: Open WebUI belum terpasang. Jalankan scripts/install-linux-mac.sh dulu."; exit 1; }

if ! curl -fsS --max-time 3 http://localhost:11434/api/version >/dev/null 2>&1; then
  echo "Menjalankan Ollama..."
  (ollama serve >/dev/null 2>&1 &)
  for _ in $(seq 1 30); do
    curl -fsS --max-time 2 http://localhost:11434/api/version >/dev/null 2>&1 && break
    sleep 1
  done
fi

# Point a browser at it when the platform allows.
if command -v xdg-open >/dev/null 2>&1; then xdg-open "http://localhost:$PORT" >/dev/null 2>&1 || true
elif command -v open >/dev/null 2>&1; then open "http://localhost:$PORT" || true
fi

echo "Membuka Open WebUI di http://localhost:$PORT (Ctrl+C untuk berhenti)."

export DATA_DIR="$DATA"
export BYPASS_EMBEDDING_AND_RETRIEVAL=true
# Tanpa login: satu pengguna lokal, UI langsung masuk. API tetap butuh token,
# tapi signin menerima apa saja, jadi tidak ada sandi yang disimpan atau diketik.
export WEBUI_AUTH=false
export ENABLE_SIGNUP=false

# Session-signing key: generated once per installation, never a repository
# constant (a published key decrypts stored MFA/OAuth/valve secrets).
SECRET_FILE="$LL_HOME/secret.key"
if [ ! -s "$SECRET_FILE" ] || [ "$(wc -c < "$SECRET_FILE")" -lt 64 ]; then
  mkdir -p "$LL_HOME"
  (umask 077; python3 -c 'import secrets;print(secrets.token_hex(32))' > "$SECRET_FILE")
fi
WEBUI_SECRET_KEY="$(cat "$SECRET_FILE")"
if [ -z "$WEBUI_SECRET_KEY" ]; then
  echo "ERROR: kunci sesi kosong di $SECRET_FILE. Hapus file itu lalu jalankan ulang." >&2
  exit 1
fi
export WEBUI_SECRET_KEY

exec "$VENV/bin/open-webui" serve --host 127.0.0.1 --port "$PORT"
