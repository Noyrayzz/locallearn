"""Pasang tema begitu server benar-benar siap.

Dipanggil oleh skrip `run` sebagai proses latar sebelum server dinyalakan:
Open WebUI menulis ulang beberapa berkas di `static/` saat start, jadi menyalin
tema sebelum server hidup bisa langsung tertimpa. Skrip ini menunggu
`/health` menjawab 200, baru menyalin, lalu selesai.

Aman dijalankan kapan saja: kalau server tidak pernah siap, skrip menyerah
tanpa menggagalkan peluncuran.
"""
from __future__ import annotations

import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install_theme  # noqa: E402

PORT = os.environ.get("PORT", "8080")
HEALTH = f"http://127.0.0.1:{PORT}/health"
DEADLINE = time.time() + 180


def ready() -> bool:
    try:
        with urllib.request.urlopen(HEALTH, timeout=3) as resp:
            return resp.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


def main() -> int:
    while time.time() < DEADLINE:
        if ready():
            time.sleep(2)  # beri waktu start-up menyelesaikan penulisan statis
            return install_theme.main()
        time.sleep(2)
    print("Server tidak siap dalam 180 detik; tema tidak dipasang.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
