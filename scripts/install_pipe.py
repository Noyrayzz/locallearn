"""
Install the LocalLearn Pipe into a running Open WebUI and verify it loaded.

Used by both installers and by the release gate. Requires that Open WebUI is
already running and that the admin account exists — the installer creates it on
first run, or the user signs up in the browser and this reuses that session.

Usage:
  python install_pipe.py [--port 8080] [--email a@b.c] [--password ...]
                         [--signup] [--source path/to/pdf_study_pipe.py]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

import requests

DEFAULT_EMAIL = "admin@locallearn.local"
DEFAULT_PASSWORD = "locallearn"
PIPE_ID = "pdf_study_pipe"
PIPE_NAME = "LocalLearn"
EXPECTED_MODES = {"ringkasan", "kuis"}

HERE = pathlib.Path(__file__).resolve().parent
SOURCE = HERE.parent / "functions" / "pdf_study_pipe.py"


def wait_for_server(base: str, timeout: float = 180.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if requests.get(f"{base}/health", timeout=5).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(2)
    raise SystemExit(f"Open WebUI tidak merespons di {base} setelah {timeout:.0f}s.")


def get_token(base: str, email: str, password: str, allow_signup: bool) -> str:
    creds = {"name": "LocalLearn", "email": email, "password": password}
    if allow_signup:
        r = requests.post(f"{base}/api/v1/auths/signup", json=creds, timeout=60)
        if r.status_code == 200:
            return r.json()["token"]
    r = requests.post(f"{base}/api/v1/auths/signin",
                      json={"email": email, "password": password}, timeout=60)
    if r.status_code != 200:
        raise SystemExit(
            f"Tidak bisa masuk sebagai {email}. "
            "Kalau akun sudah ada dengan sandi lain, lewati langkah ini: buka "
            "http://localhost:8080, daftar sebagai admin, lalu impor "
            f"functions/{PIPE_ID}.py lewat Admin Panel > Functions."
        )
    return r.json()["token"]


def install(base: str, token: str, source: pathlib.Path) -> dict:
    if not source.exists():
        raise SystemExit(f"File Pipe tidak ditemukan: {source}")
    body = {
        "id": PIPE_ID,
        "name": PIPE_NAME,
        "content": source.read_text(encoding="utf-8"),
        "meta": {"description": "Asisten belajar PDF offline", "manifest": {}},
    }
    headers = {"Authorization": f"Bearer {token}"}

    r = requests.post(f"{base}/api/v1/functions/id/{PIPE_ID}/update",
                      headers=headers, json=body, timeout=180)
    if r.status_code != 200:
        r = requests.post(f"{base}/api/v1/functions/create",
                          headers=headers, json=body, timeout=180)
    if r.status_code != 200:
        raise SystemExit(f"Gagal memasang Pipe ({r.status_code}): {r.text[:300]}")

    state = requests.get(f"{base}/api/v1/functions/id/{PIPE_ID}",
                         headers=headers, timeout=60).json()
    if not state.get("is_active"):
        requests.post(f"{base}/api/v1/functions/id/{PIPE_ID}/toggle",
                      headers=headers, timeout=60)
        state = requests.get(f"{base}/api/v1/functions/id/{PIPE_ID}",
                             headers=headers, timeout=60).json()
    if not state.get("is_active"):
        raise SystemExit("Pipe terpasang tetapi tidak aktif. Aktifkan manual di Admin Panel > Functions.")
    return state


def verify(base: str, token: str) -> list[str]:
    headers = {"Authorization": f"Bearer {token}"}
    models = requests.get(f"{base}/api/models", headers=headers, timeout=60).json().get("data", [])
    modes = {
        m["id"].split(".", 1)[-1]
        for m in models
        if m["id"].startswith(f"{PIPE_ID}.")
    }
    missing = EXPECTED_MODES - modes
    if missing:
        raise SystemExit(
            f"Pipe terpasang tetapi mode {sorted(missing)} tidak muncul di pemilih model. "
            f"Yang terlihat: {sorted(modes)}"
        )
    return sorted(modes)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=None, help="default: http://localhost:<port>")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--email", default=DEFAULT_EMAIL)
    ap.add_argument("--password", default=DEFAULT_PASSWORD)
    ap.add_argument("--no-signup", action="store_true", help="jangan buat akun baru")
    ap.add_argument("--source", default=str(SOURCE))
    args = ap.parse_args()

    base = args.base or f"http://localhost:{args.port}"
    wait_for_server(base)
    token = get_token(base, args.email, args.password, allow_signup=not args.no_signup)
    state = install(base, token, pathlib.Path(args.source))
    modes = verify(base, token)
    print(f"Pipe '{PIPE_ID}' aktif. Mode: {', '.join(modes)}")
    print(f"Akun admin: {args.email} / {args.password}")
    print("Buka http://localhost:%d, unggah PDF, lalu pilih mode di pemilih model." % args.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
