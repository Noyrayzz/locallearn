"""Set kartu saran di layar awal lewat API Open WebUI.

DEFAULT_PROMPT_SUGGESTIONS di environment hanya dipakai saat config pertama
dibuat; pada instalasi yang sudah berjalan nilainya tersimpan di database dan
environment diabaikan. Lewat endpoint /api/v1/configs/suggestions perubahan
langsung berlaku dan idempoten.
"""
from __future__ import annotations

import json
import os
import urllib.request

BASE = os.environ.get("LOCALLEARN_BASE", "http://localhost:8080")

SUGGESTIONS = [
    {
        "title": ["Ringkas materi saya", "unggah PDF, lalu tentukan halamannya"],
        "content": "ringkas hlm 1-3",
    },
    {
        "title": ["Buatkan kuis pilihan ganda", "lengkap dengan kunci dan kutipan sumber"],
        "content": "kuis hlm 1-3",
    },
    {
        "title": ["Active recall", "uji saya satu per satu tanpa melihat kunci"],
        "content": "active recall hlm 1-3",
    },
    {
        "title": ["Materinya masih kurang?", "Tambahkan penjelasan dari internet"],
        "content": "tambahkan penjelasan dari internet",
    },
]


def post(path: str, payload: dict, token: str | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        BASE + path, data=json.dumps(payload).encode(), headers=headers
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read())


def main() -> int:
    # Mode tanpa login pun tetap meminta token untuk endpoint admin; signin
    # menerima apa saja pada mode itu, jadi tidak ada sandi yang disimpan.
    email = os.environ.get("LOCALLEARN_EMAIL") or "locallearn@localhost"
    password = os.environ.get("LOCALLEARN_PASSWORD") or "locallearn"
    try:
        token = post("/api/v1/auths/signin", {"email": email, "password": password}).get("token")
    except Exception as exc:
        raise SystemExit(f"Tidak bisa masuk ke Open WebUI: {exc}")

    result = post("/api/v1/configs/suggestions", {"suggestions": SUGGESTIONS}, token)
    saved = result.get("suggestions") or []
    print(f"{len(saved)} kartu saran tersimpan:")
    for item in saved:
        print(" -", " / ".join(item.get("title", [])))
    if len(saved) != len(SUGGESTIONS):
        raise SystemExit("Jumlah kartu yang tersimpan tidak cocok.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
