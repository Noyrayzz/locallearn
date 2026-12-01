"""
Install the real LocalLearn Pipe into a running Open WebUI and check that
`pipes()` exposes both modes (PRD risk #3, FR-13).

This is also the seed of the smoke test FR-14 asks for: it fails loudly if the
Pipe does not load, if the modes are missing, or if the id/name contract breaks.

Run:  .venv/Scripts/python.exe spike/install_pipe.py
"""
from __future__ import annotations

import json
import os
import pathlib
import sys

import requests

BASE = "http://localhost:8080"
PIPE_ID = "pdf_study_pipe"
SRC = pathlib.Path(__file__).resolve().parent.parent / "functions" / "pdf_study_pipe.py"


def _operator_creds() -> dict:
    email = os.environ.get("LOCALLEARN_EMAIL")
    password = os.environ.get("LOCALLEARN_PASSWORD")
    if email and password:
        return {"email": email, "password": password}
    # Single-user mode (WEBUI_AUTH=false): the server answers any credentials
    # with its default account, so there is nothing for the operator to set.
    try:
        features = requests.get(f"{BASE}/api/config", timeout=30).json().get("features") or {}
        if features.get("auth") is False:
            return {"email": "user@localhost", "password": ""}
    except Exception:
        pass
    raise SystemExit(
        "Setel LOCALLEARN_EMAIL dan LOCALLEARN_PASSWORD ke akun yang sudah ada, "
        "atau jalankan server dengan WEBUI_AUTH=false."
    )


def token() -> str:
    r = requests.post(f"{BASE}/api/v1/auths/signin", json=_operator_creds(), timeout=60)
    r.raise_for_status()
    return r.json()["token"]


def main() -> int:
    tok = token()
    h = {"Authorization": f"Bearer {tok}"}
    content = SRC.read_text(encoding="utf-8")

    body = {
        "id": PIPE_ID,
        "name": "LocalLearn",
        "content": content,
        "meta": {"description": "Offline PDF study assistant", "manifest": {}},
    }

    r = requests.post(f"{BASE}/api/v1/functions/id/{PIPE_ID}/update", headers=h, json=body, timeout=180)
    if r.status_code != 200:
        r = requests.post(f"{BASE}/api/v1/functions/create", headers=h, json=body, timeout=180)
        if r.status_code != 200:
            print(f"FAIL create {r.status_code}: {r.text[:800]}")
            return 1
    print(f"installed pipe id={PIPE_ID}")

    state = requests.get(f"{BASE}/api/v1/functions/id/{PIPE_ID}", headers=h, timeout=60).json()
    if not state.get("is_active"):
        requests.post(f"{BASE}/api/v1/functions/id/{PIPE_ID}/toggle", headers=h, timeout=60)
    state = requests.get(f"{BASE}/api/v1/functions/id/{PIPE_ID}", headers=h, timeout=60).json()
    if not state.get("is_active"):
        print("FAIL pipe did not activate")
        return 1

    models = requests.get(f"{BASE}/api/models", headers=h, timeout=60).json().get("data", [])
    mine = [m for m in models if m["id"].startswith(f"{PIPE_ID}.")]
    print(f"modes exposed: {[m['id'] for m in mine]}")
    print("names       :", [m.get("name") for m in mine])

    ok = len(mine) == 2 and all(m["id"] in (f"{PIPE_ID}.ringkasan", f"{PIPE_ID}.kuis") for m in mine)
    print("PASS both modes appear as separate models" if ok else "FAIL expected exactly 2 modes")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
