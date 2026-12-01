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
import os
import pathlib
import re
import secrets
import sys
import time

import requests

DEFAULT_EMAIL = "admin@locallearn.local"
PIPE_ID = "pdf_study_pipe"
PIPE_NAME = "LocalLearn"
EXPECTED_MODES = {"ringkasan", "kuis"}

HERE = pathlib.Path(__file__).resolve().parent
SOURCE = HERE.parent / "functions" / "pdf_study_pipe.py"
def _native_path(value) -> pathlib.Path:
    """Turn an MSYS-style path (/c/Users/...) into a Windows one.

    Git-bash hands `/c/...` to native Python, which reads it as a path on the
    current drive, so the credential file lands somewhere unexpected.
    """
    text = str(value)
    if os.name == "nt" and re.match(r"^/[A-Za-z]/", text):
        text = text[1].upper() + ":" + text[2:]
    return pathlib.Path(text).expanduser()


CRED_FILE = _native_path(os.environ.get("LOCALLEARN_HOME") or pathlib.Path.home() / ".locallearn") / "admin-password.txt"


def _auth_disabled(base: str) -> bool:
    """True when the server runs in single-user mode (WEBUI_AUTH=false).

    The UI then opens straight into the chat. The API still wants a token, but
    sign-in accepts any credentials, so there is nothing for the user to type.
    """
    try:
        features = requests.get(f"{base}/api/config", timeout=30).json().get("features") or {}
        return features.get("auth") is False
    except Exception:
        return False


def _operator_password(explicit: str | None) -> tuple[str, bool]:
    """Pick an admin password and say whether we generated it.

    Order: --password, LOCALLEARN_ADMIN_PASSWORD, then a freshly generated
    secret stored next to the installation. Never a value published in the
    repository: a fixed default turns the first account into a public login.
    """
    if explicit:
        return explicit, False
    from_env = os.environ.get("LOCALLEARN_ADMIN_PASSWORD")
    if from_env:
        return from_env, False
    if CRED_FILE.exists():
        stored = CRED_FILE.read_text(encoding="utf-8").strip()
        if stored:
            return stored, False
    generated = secrets.token_urlsafe(18)
    CRED_FILE.parent.mkdir(parents=True, exist_ok=True)
    CRED_FILE.write_text(generated + "\n", encoding="utf-8")
    try:
        os.chmod(CRED_FILE, 0o600)
    except OSError:
        pass
    return generated, True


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
    """Sign in if the account exists; create it only when it does not.

    Sign-in first matters: creating accounts as a side effect of every run is
    what let a fixed test credential become an administrator.
    """
    r = requests.post(f"{base}/api/v1/auths/signin",
                      json={"email": email, "password": password}, timeout=60)
    if r.status_code == 200:
        return r.json()["token"]
    if password == "":
        # Single-user mode: the server answers any credentials with its default
        # account, including an empty password for a placeholder address.
        r = requests.post(f"{base}/api/v1/auths/signin",
                          json={"email": "user@localhost", "password": ""}, timeout=60)
        if r.status_code == 200:
            return r.json()["token"]

    if allow_signup:
        r = requests.post(f"{base}/api/v1/auths/signup",
                          json={"name": "LocalLearn", "email": email, "password": password},
                          timeout=60)
        if r.status_code == 200:
            return r.json()["token"]

    raise SystemExit(
        f"Tidak bisa masuk sebagai {email}. "
        "Kalau akun sudah ada dengan sandi lain, lewati langkah ini: buka "
        "http://localhost:8080, masuk sebagai admin, lalu impor "
        f"functions/{PIPE_ID}.py lewat Admin Panel > Functions."
    )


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
    ap.add_argument("--password", default=None,
                    help=("kosong = LOCALLEARN_ADMIN_PASSWORD, atau dibuat otomatis. "
                          "Nilai yang diberikan di sini terlihat di daftar proses; "
                          "pakai variabel lingkungan kalau mesin dipakai bersama"))
    ap.add_argument("--no-signup", action="store_true", help="jangan buat akun baru")
    ap.add_argument("--source", default=str(SOURCE))
    args = ap.parse_args()

    base = args.base or f"http://localhost:{args.port}"
    wait_for_server(base)
    no_login = _auth_disabled(base)
    password, generated = ("", False) if no_login else _operator_password(args.password)
    token = get_token(base, args.email, password, allow_signup=not args.no_signup)
    state = install(base, token, pathlib.Path(args.source))
    modes = verify(base, token)
    print(f"Pipe '{PIPE_ID}' aktif. Mode: {', '.join(modes)}")
    if no_login:
        print("Mode tanpa login: buka http://localhost:%d dan UI langsung masuk." % args.port)
    else:
        print(f"Akun admin: {args.email}")
        if generated:
            print(f"Sandi dibuat otomatis dan disimpan di: {CRED_FILE}")
            print("Baca file itu untuk masuk pertama kali, lalu ganti sandinya di Settings > Account.")
        else:
            print("Sandi: dari --password / LOCALLEARN_ADMIN_PASSWORD / file sandi.")
    print("Buka http://localhost:%d, unggah PDF, lalu pilih mode di pemilih model." % args.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
