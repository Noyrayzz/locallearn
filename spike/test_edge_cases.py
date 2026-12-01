"""
Edge-case checks the happy-path smoke test does not cover.

  * a scanned PDF must be refused with the OCR message (FR-05)
  * a PDF whose printed labels are roman numerals must report those labels,
    not raw sheet numbers (risk #8)
  * Active Recall must give a question without options, and a reference
    answer, and must not grade the learner (FR-10)

Run:  .venv/Scripts/python.exe spike/test_edge_cases.py
"""
from __future__ import annotations

import os
import pathlib
import sys
import time

import requests

BASE = "http://localhost:8080"
PIPE_ID = "pdf_study_pipe"
HERE = pathlib.Path(__file__).resolve().parent
FIX = HERE / "fixtures"

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))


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


def upload(tok: str, path: pathlib.Path) -> dict:
    with open(path, "rb") as fh:
        r = requests.post(f"{BASE}/api/v1/files/", headers={"Authorization": f"Bearer {tok}"},
                          files={"file": (path.name, fh, "application/pdf")}, timeout=300)
    r.raise_for_status()
    meta = r.json()
    for _ in range(60):
        got = requests.get(f"{BASE}/api/v1/files/{meta['id']}",
                           headers={"Authorization": f"Bearer {tok}"}, timeout=60).json()
        if (got.get("data") or {}).get("status") in ("completed", "failed"):
            break
        time.sleep(1)
    return meta


def ask(tok: str, model: str, text: str, meta: dict, chat_id: str | None = None) -> str:
    body = {"model": model, "messages": [{"role": "user", "content": text}], "stream": False,
            "files": [{"type": "file", "id": meta["id"], "name": meta["filename"],
                       "file": meta, "url": f"/api/v1/files/{meta['id']}"}]}
    body["metadata"] = {"files": body["files"]}
    if chat_id:
        body["metadata"].update({"chat_id": chat_id, "session_id": f"s-{chat_id}",
                                 "message_id": f"m-{int(time.time()*1000)}"})
    r = requests.post(f"{BASE}/api/chat/completions",
                      headers={"Authorization": f"Bearer {tok}"}, json=body, timeout=900)
    data = r.json()
    if "choices" not in data:
        return f"__ERR__ {str(data)[:200]}"
    return data["choices"][0]["message"]["content"]


def main() -> int:
    # Start from a clean slate: a leftover session would resume an old quiz and
    # make these checks depend on whatever ran before.
    home = pathlib.Path(os.environ.get("LOCALLEARN_HOME") or pathlib.Path.home() / ".locallearn")
    for sub in ("sessions", "cache"):
        for item in (home / sub).glob("*.json") if (home / sub).exists() else []:
            item.unlink(missing_ok=True)

    tok = token()

    # 1. Scanned PDF -> OCR message, no traceback.
    scan = upload(tok, FIX / "scan.pdf")
    out = ask(tok, f"{PIPE_ID}.ringkasan", "ringkas hlm 1-2", scan)
    check("scanned PDF refused", "scan" in out.lower() and "OCR" in out, out[:90])

    # 2. Roman-numeral front matter -> labels come from the PDF, not sheet index.
    labels = upload(tok, FIX / "labels.pdf")
    out = ask(tok, f"{PIPE_ID}.ringkasan", "ringkas hlm i-ii", labels)
    check("roman-numeral labels honoured", "i" in out.split("\n")[0] and "__ERR__" not in out,
          out.split("\n")[0][:70])

    # 3. Active Recall: question only, then a reference answer with the quote.
    recall_pdf = upload(tok, FIX / "materi.pdf")
    chat = requests.post(f"{BASE}/api/v1/chats/new",
                         headers={"Authorization": f"Bearer {tok}"},
                         json={"chat": {"title": "recall", "messages": []}}, timeout=60).json().get("id", "")
    out = ask(tok, f"{PIPE_ID}.kuis", "recall hlm 4-6", recall_pdf, chat_id=chat or None)
    check("recall asks without options", "Soal 1/" in out and "A." not in out, out.split("\n")[0][:60])
    out2 = ask(tok, f"{PIPE_ID}.kuis", "jawaban referensi", recall_pdf, chat_id=chat or None)
    check("recall reference answer not graded by model",
          "Benar" not in out2 and "Salah" not in out2, out2.split("\n")[0][:70])

    # 4. A DOCX says which format it saw and how to fix it.
    docx_meta = {"id": "fake-docx", "filename": "Kisi_Kisi Sejarah Indonesia XI.docx",
                 "meta": {"content_type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}}
    out = ask(tok, f"{PIPE_ID}.ringkasan", "ringkas hlm 1-3", docx_meta)
    check("DOCX rejected by name, with a way out",
          "Word" in out and "PDF" in out and "Simpan" in out, out[:100])

    # 5. A range past the end says how many pages there are and what to type.
    short_pdf = upload(tok, FIX / "labels.pdf")
    out = ask(tok, f"{PIPE_ID}.ringkasan", "ringkas hlm 47-86", short_pdf)
    check("an impossible range still summarises, with a note",
          "# Ringkasan" in out and "seluruh dokumen" in out, out[:100])

    # 6. A summary states how much of the file it stands on.
    out = ask(tok, f"{PIPE_ID}.ringkasan", "ringkas hlm 4-6", recall_pdf)
    check("summary says how many pages it used",
          "Sumber:" in out and "halaman bertekst" in out, out.split("\n")[-3][:80])

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\n{passed}/{len(results)} edge checks passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
