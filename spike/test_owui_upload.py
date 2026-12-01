"""
Open WebUI upload => Pipe contract probe (Phase 0, risks #1 and #2).

Answers, with recorded evidence rather than assumptions:
  1. Does a Pipe receive the uploaded PDF, and in what form? (path, hash, data.content)
  2. Does BYPASS_EMBEDDING_AND_RETRIEVAL actually stop the document text from
     being injected into the prompt the model sees?

Method: install a tiny "recorder" Pipe that writes whatever it receives to a JSON
file on disk, chat with it while a PDF is attached, then read that file back.

Run:  .venv/Scripts/python.exe spike/test_owui_upload.py
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import time

import requests

BASE = "http://localhost:8080"
PIPE_ID = "locallearn_probe"
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "artifacts"
PDF = HERE / "fixtures" / "materi.pdf"

PIPE_SOURCE = '''
"""
title: LocalLearn Probe
author: LocalLearn Phase 0
version: 0.1
"""
import json, os, time
from pydantic import BaseModel, Field


class Pipe:
    class Valves(BaseModel):
        OUT_PATH: str = Field(default="{out}")

    def __init__(self):
        self.valves = self.Valves()

    def pipes(self):
        return [{{"id": "recorder", "name": "LocalLearn Probe"}}]

    async def pipe(self, body: dict, __files__: list = None, __metadata__: dict = None,
                   __chat_id__: str = None, __event_emitter__=None):
        record = {{
            "ts": time.time(),
            "chat_id": __chat_id__,
            "model": body.get("model"),
            "files_arg": __files__,
            "metadata_files": (__metadata__ or {{}}).get("files"),
            "body_files": body.get("files"),
            "messages": body.get("messages"),
        }}
        # Does the byte content survive? Does the path resolve?
        paths = []
        for item in (__files__ or []):
            f = item.get("file") or {{}}
            p = f.get("path")
            info = {{"path": p, "exists": bool(p) and os.path.exists(p)}}
            if info["exists"]:
                info["size"] = os.path.getsize(p)
                with open(p, "rb") as fh:
                    info["magic"] = fh.read(5).decode("latin-1")
            d = f.get("data") or {{}}
            c = d.get("content") or ""
            info["content_chars"] = len(c)
            info["content_head"] = c[:300]
            paths.append(info)
        record["file_probe"] = paths

        out = self.valves.OUT_PATH
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(record, fh, indent=2, ensure_ascii=False, default=str)
        return "probe recorded"
'''


def token() -> str:
    """Sign in with the operator's credentials; this probe never signs up."""
    email = os.environ.get("LOCALLEARN_EMAIL")
    password = os.environ.get("LOCALLEARN_PASSWORD")
    if not email or not password:
        raise SystemExit(
            "Setel LOCALLEARN_EMAIL dan LOCALLEARN_PASSWORD ke akun yang sudah ada. "
            "Skrip probe tidak lagi membuat akun sendiri."
        )
    r = requests.post(f"{BASE}/api/v1/auths/signin",
                      json={"email": email, "password": password}, timeout=60)
    r.raise_for_status()
    return r.json()["token"]


def install_pipe(tok: str) -> None:
    src = PIPE_SOURCE.format(out=str(OUT.joinpath("probe.json")).replace("\\", "\\\\"))
    body = {
        "id": PIPE_ID,
        "name": "LocalLearn Probe",
        "content": src,
        "meta": {"description": "Phase 0 contract probe", "manifest": {}},
    }
    r = requests.post(
        f"{BASE}/api/v1/functions/id/{PIPE_ID}/update",
        headers={"Authorization": f"Bearer {tok}"},
        json=body,
        timeout=120,
    )
    if r.status_code != 200:  # not installed yet -> create
        r = requests.post(
            f"{BASE}/api/v1/functions/create",
            headers={"Authorization": f"Bearer {tok}"},
            json=body,
            timeout=120,
        )
    r.raise_for_status()
    # toggle only when the function is currently inactive (toggle flips state)
    state = requests.get(
        f"{BASE}/api/v1/functions/id/{PIPE_ID}",
        headers={"Authorization": f"Bearer {tok}"},
        timeout=60,
    ).json()
    if not state.get("is_active"):
        r = requests.post(
            f"{BASE}/api/v1/functions/id/{PIPE_ID}/toggle",
            headers={"Authorization": f"Bearer {tok}"},
            timeout=60,
        )
        r.raise_for_status()
    print(f"pipe installed, active={state.get('is_active') or r.json().get('is_active')}")


def upload(tok: str) -> dict:
    with open(PDF, "rb") as fh:
        r = requests.post(
            f"{BASE}/api/v1/files/",
            headers={"Authorization": f"Bearer {tok}"},
            files={"file": (PDF.name, fh, "application/pdf")},
            timeout=300,
        )
    r.raise_for_status()
    return r.json()


def chat(tok: str, file_meta: dict, model: str) -> dict:
    body = {
        "model": model,
        "messages": [{"role": "user", "content": "ringkas hlm 1-2"}],
        "stream": False,
        "files": [{"type": "file", "id": file_meta["id"], "name": file_meta["filename"],
                   "file": file_meta, "url": f"/api/v1/files/{file_meta['id']}"}],
    }
    r = requests.post(
        f"{BASE}/api/chat/completions",
        headers={"Authorization": f"Bearer {tok}"},
        json=body,
        timeout=600,
    )
    print("  chat status:", r.status_code)
    return r.json() if r.headers.get("content-type", "").startswith("application/json") else {"raw": r.text[:500]}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    probe = OUT / "probe.json"
    if probe.exists():
        probe.unlink()

    tok = token()
    print("authenticated")
    install_pipe(tok)

    meta = upload(tok)
    print(f"uploaded: {meta['filename']} size={meta['meta']['size']} id={meta['id']}")

    # Extraction is async; poll until the server has parsed the PDF.
    data: dict = {}
    for _ in range(40):
        got = requests.get(f"{BASE}/api/v1/files/{meta['id']}",
                           headers={"Authorization": f"Bearer {tok}"}, timeout=60).json()
        data = got.get("data") or {}
        if data.get("status") == "completed":
            break
        time.sleep(1)
    content = data.get("content") or ""
    print(f"  server-extracted content chars={len(content)}")
    print(f"  page markers present: {'no — flat blob' if '\\f' not in content else 'yes'}")
    print(f"  head={content[:150]!r}")

    resp = chat(tok, meta, f"{PIPE_ID}.recorder")
    print("  response:", json.dumps(resp, ensure_ascii=False)[:200])

    for _ in range(20):
        if probe.exists():
            break
        time.sleep(0.5)

    if not probe.exists():
        print("FAIL: pipe never ran / never recorded")
        return 1

    rec = json.loads(probe.read_text(encoding="utf-8"))
    OUT.joinpath("upload_report.json").write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n--- recorded contract ---")
    print("files_arg entries:", len(rec.get("files_arg") or []))
    for info in rec.get("file_probe") or []:
        print("  path exists:", info.get("exists"), "| size:", info.get("size"),
              "| magic:", repr(info.get("magic")), "| content_chars:", info.get("content_chars"))

    msgs = rec.get("messages") or []
    print("messages:", len(msgs))
    for m in msgs:
        c = m.get("content")
        c = c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
        print(f"  [{m.get('role')}] {len(c)} chars :: {c[:160]!r}")

    # Risk #2: did document text leak into the prompt despite the bypass?
    doc_marker = "Fotosintesis"
    leaked = any(doc_marker in (m.get("content") if isinstance(m.get("content"), str) else json.dumps(m.get("content"), ensure_ascii=False)) for m in msgs)
    print("\nRISK #2 document text in prompt:", "LEAKED" if leaked else "not injected")
    print("report ->", OUT / "upload_report.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
