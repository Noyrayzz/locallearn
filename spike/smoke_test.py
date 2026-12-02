"""
End-to-end test of the LocalLearn Pipe inside a live Open WebUI (FR-14 seed).

Covers what the benchmark cannot: that Open WebUI hands the Pipe a usable PDF,
that both modes respond, that page labels come through, that the cache prevents
a second LLM pass, and that the Pipe refuses a non-PDF.

Run:  .venv/Scripts/python.exe spike/smoke_test.py
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import time
import uuid

import requests

BASE = "http://localhost:8080"
PIPE_ID = "pdf_study_pipe"
HERE = pathlib.Path(__file__).resolve().parent
PDF = HERE / "fixtures" / "materi.pdf"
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
        mime = "application/pdf" if path.suffix == ".pdf" else "text/plain"
        r = requests.post(f"{BASE}/api/v1/files/", headers={"Authorization": f"Bearer {tok}"},
                          files={"file": (path.name, fh, mime)}, timeout=300)
    r.raise_for_status()
    meta = r.json()
    for _ in range(60):
        got = requests.get(f"{BASE}/api/v1/files/{meta['id']}",
                           headers={"Authorization": f"Bearer {tok}"}, timeout=60).json()
        if (got.get("data") or {}).get("status") == "completed":
            break
        time.sleep(1)
    return meta


def clear_sessions() -> None:
    """Isolate phases: without a chat id, sessions are keyed per document."""
    root = pathlib.Path.home() / ".locallearn" / "sessions"
    for old in root.glob("*.json"):
        old.unlink(missing_ok=True)


def new_chat(tok: str) -> str:
    """A real chat row, so __chat_id__ is valid on the server side."""
    r = requests.post(f"{BASE}/api/v1/chats/new", headers={"Authorization": f"Bearer {tok}"},
                      json={"chat": {"title": "LocalLearn smoke", "messages": [],
                                     "history": {"currentId": None, "messages": {}}}},
                      timeout=60)
    if r.status_code != 200:
        print(f"  (chat create failed {r.status_code}: {r.text[:120]})")
        return ""
    data = r.json()
    if isinstance(data, list):  # some builds answer with a one-item list
        data = data[0] if data else {}
    return str(data.get("id", "")) if isinstance(data, dict) else ""


def ask(tok: str, model: str, text: str, file_meta: dict | None, chat_id: str | None = None) -> str:
    body = {
        "model": model,
        # Open WebUI pairs each turn by id; without a fresh assistant id and a
        # per-message id, a second call in the same chat is rejected with 409.
        "id": str(uuid.uuid4()),
        "messages": [{"role": "user", "content": text, "id": str(uuid.uuid4())}],
        "stream": False,
    }
    if chat_id:
        chat_id = str(chat_id)
        # The completions route pops chat_id from the request body and puts it in
        # metadata itself; sending only metadata leaves the pipe without a chat id
        # and every call then shares one per-file session.
        body["chat_id"] = chat_id
        body["metadata"] = {"chat_id": chat_id, "session_id": f"sess-{chat_id}",
                            "message_id": f"msg-{int(time.time()*1000)}"}
    if file_meta:
        body["files"] = [{
            "type": "file",
            "id": file_meta["id"],
            "name": file_meta["filename"],
            "file": file_meta,
            "url": f"/api/v1/files/{file_meta['id']}",
        }]
        body["metadata"] = {**body.get("metadata", {}),
                            "files": body["files"]}
    r = requests.post(f"{BASE}/api/chat/completions",
                      headers={"Authorization": f"Bearer {tok}"}, json=body, timeout=900)
    if r.status_code != 200:
        return f"__HTTP_{r.status_code}__ {r.text[:300]}"
    data = r.json()
    if "choices" not in data:
        return f"__NO_CHOICES__ {json.dumps(data)[:300]}"
    return data["choices"][0]["message"]["content"]


def main() -> int:
    tok = token()

    # Start from a clean cache, otherwise the "first" request is already warm
    # and the cold-vs-warm comparison proves nothing.
    cache_root = pathlib.Path.home() / ".locallearn"
    for pattern in ("cache/*.json", "sessions/*.json"):
        for old in cache_root.glob(pattern):
            old.unlink(missing_ok=True)
    print("cache cleared\n")

    pdf_meta = upload(tok, PDF)
    print(f"uploaded {pdf_meta['filename']} id={pdf_meta['id']}\n")

    # 1. Summary mode on an explicit range.
    t0 = time.perf_counter()
    out = ask(tok, f"{PIPE_ID}.belajar", "ringkas hlm 4-6", pdf_meta)
    first_s = time.perf_counter() - t0
    check("summary returns text", len(out) > 100 and not out.startswith("__HTTP"), f"{len(out)} chars, {first_s:.0f}s")
    check("summary has all three sections",
          all(s in out for s in ("Peta Konsep", "Poin Inti", "Daftar Istilah")))
    check("summary cites the range", "4" in out.split("\n")[0], out.split("\n")[0][:70])

    # 2. Cache: same range again must be fast and marked cached.
    t0 = time.perf_counter()
    again = ask(tok, f"{PIPE_ID}.belajar", "ringkas hlm 4-6", pdf_meta)
    cached_s = time.perf_counter() - t0
    check("second identical request served from cache",
          "cache" in again.lower() and cached_s < first_s / 3,
          f"{cached_s:.1f}s vs {first_s:.0f}s")

    # 3. Quiz mode.
    clear_sessions()
    chat = new_chat(tok)
    out = ask(tok, f"{PIPE_ID}.belajar", "buat soal hlm 4-8", pdf_meta, chat_id=chat or None)
    print("\n--- quiz output ---\n" + out[:700] + "\n")
    check("quiz returns a question", "Soal 1/" in out, out.split("\n")[0][:60])
    check("quiz shows 4 options", all(f"{c}." in out for c in "ABCD"))
    check("quiz cites a source page", "sumber" in out.lower())

    # 4. Session state: same chat_id must not rebuild the question set.
    out2 = ask(tok, f"{PIPE_ID}.belajar", "lanjut", pdf_meta, chat_id=chat or None)
    check("the same chat keeps the session", "Soal 1/" in out2 or "Soal" in out2, out2.split("\n")[0][:60])
    check("follow-up keeps the page range from the first request",
          out2.split("\n")[0].split("·")[-1].strip() == out.split("\n")[0].split("·")[-1].strip(),
          f"{out.split(chr(10))[0]} vs {out2.split(chr(10))[0]}")

    # 4b. Answering is graded by code and reveals the stored key + citation.
    out3 = ask(tok, f"{PIPE_ID}.belajar", "A", pdf_meta, chat_id=chat or None)
    graded = ("Benar" in out3 or "Salah" in out3)
    check("answer letter is graded", graded, out3.split("\n")[0][:70])
    check("grading reveals key, explanation and page",
          "Kenapa" in out3 and "hlm" in out3.lower(), out3.split("\n")[0][:60])
    check("score is tracked", "/" in out3 and ("Skor" in out3 or "Selesai" in out3))

    # 4c. After grading, "lanjut" must move to the next question, not restart.
    out4 = ask(tok, f"{PIPE_ID}.belajar", "lanjut", pdf_meta, chat_id=chat or None)
    check("lanjut advances to the next question", "Soal 2/" in out4, out4.split("\n")[0][:60])

    # 4d. A bare "rangkum" (no pages at all) still summarises.
    chat2 = new_chat(tok)
    check("a chat can be created for the continuation test", bool(chat2), repr(chat2))
    out = ask(tok, f"{PIPE_ID}.belajar", "rangkum", pdf_meta, chat_id=chat2 or None)
    check("a bare 'rangkum' still summarises", "# Ringkasan" in out, out.split("\n")[0][:70])
    # 4e. "lanjut" moves to the next pages instead of repeating the same block.
    ask(tok, f"{PIPE_ID}.belajar", "ringkas hlm 1-3", pdf_meta, chat_id=chat2 or None)
    out_next = ask(tok, f"{PIPE_ID}.belajar", "lanjut", pdf_meta, chat_id=chat2 or None)
    check("'lanjut' moves to the next pages",
          "# Ringkasan" in out_next and "ke-4" in out_next.split("\n")[0],
          out_next.split("\n")[0][:70])

    # 4f. Sending only a PDF (no words at all) must just work.
    clear_sessions()
    chat3 = new_chat(tok)
    out_empty = ask(tok, f"{PIPE_ID}.belajar", "", pdf_meta, chat_id=chat3 or None)
    check("a PDF with no message is summarised anyway",
          "# Ringkasan" in out_empty, out_empty.split("\n")[0][:70])

    # 5. Bad range -> falls back to the document instead of demanding a retype.
    out = ask(tok, f"{PIPE_ID}.belajar", "ringkas hlm 900-950", pdf_meta)
    check("an out-of-document range still answers, and says it fell back",
          "# Ringkasan" in out and "seluruh dokumen" in out, out[-120:])

    txt_meta = upload(tok, FIX / "notes.txt")
    out = ask(tok, f"{PIPE_ID}.belajar", "ringkas hlm 1-2", txt_meta)
    check("non-PDF rejected with the required message",
          "Format file tidak didukung" in out, out[:90])

    # 7. No attachment at all.
    out = ask(tok, f"{PIPE_ID}.belajar", "ringkas hlm 1-2", None)
    check("missing PDF prompts an upload", "Unggah" in out, out[:70])

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\n{passed}/{len(results)} checks passed")
    (HERE / "artifacts").mkdir(exist_ok=True)
    (HERE / "artifacts" / "smoke_test.json").write_text(
        json.dumps([{"check": n, "ok": o, "detail": d} for n, o, d in results], indent=2),
        encoding="utf-8")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
