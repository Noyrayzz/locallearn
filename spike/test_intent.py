"""Naive-user flow: one model, intent read from the message.

The old design made the learner pick "Ringkasan Bertahap" or "Kuis" from a
dropdown and type "ringkas hlm 4-6". A parent or a student will not do that.
These checks pin the replacement: one "Belajar" model, a bare "rangkum", a bare
PDF, one-word "lanjut", and bare quiz answers.
"""
from __future__ import annotations

import asyncio
import os
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_security import check, load_pipe  # noqa: E402

pipe = load_pipe()
HERE = pathlib.Path(__file__).resolve().parent


class Stub:
    def __init__(self) -> None:
        self.stats: list[dict] = []
        self.seen: list[str] = []

    async def chat(self, messages, num_predict=700, **kwargs):
        joined = "\n".join(m.get("content", "") for m in messages)
        self.seen.append(joined)
        if "Gabungkan ringkasan" in joined:
            return "## Peta Konsep\nringkas\n## Poin Inti\n1. satu\n## Daftar Istilah\nistilah — arti"
        if "JSON" in joined:
            return '{"questions": []}'
        return "### Halaman\n1. poin\n2. poin lain"


def pages_of(n: int):
    return [
        pipe.Page(number=i, label=f"hlm {i + 1}",
                  text=f"Halaman {i + 1} berisi materi pelajaran tentang sel dan metabolisme.",
                  kind="body")
        for i in range(n)
    ]


def make_pdf(path: pathlib.Path, n_pages: int) -> None:
    """A long, text-only handout so the default range is 'first pages, then lanjut'."""
    import pymupdf

    doc = pymupdf.open()
    for i in range(n_pages):
        page = doc.new_page()
        page.insert_text(
            (60, 80),
            f"Halaman {i + 1}\n\nSel adalah unit terkecil kehidupan. "
            "Metabolisme menghasilkan energi untuk pertumbuhan dan perbaikan "
            "jaringan. Semua organisme berasal dari sel.",
            fontsize=13,
        )
    doc.save(str(path))
    doc.close()


def engine(tag: str, n_pages: int = 20):
    root = pathlib.Path(os.environ["TMPDIR"]) / f"ll-intent-{tag}"
    shutil.rmtree(root, ignore_errors=True)
    (root / "uploads").mkdir(parents=True)
    make_pdf(root / "uploads" / "dok.pdf", n_pages)
    p = pipe.Pipe()
    p.valves.CACHE_DIR = str(root / "cache")
    pathlib.Path(p.valves.CACHE_DIR).mkdir(parents=True, exist_ok=True)
    p.valves.UPLOAD_ROOT = str(root / "uploads")
    p.valves.ENABLE_WEB_SEARCH = False
    p.valves.DEBUG = False
    return p, root / "uploads"


def send(p, uploads, prompt, chat="c1", attach=True):
    files = []
    if attach:
        files = [{"type": "file", "file": {"filename": "dok.pdf",
                                           "path": str(uploads / "dok.pdf"),
                                           "meta": {"content_type": "application/pdf"}}}]
    body = {"model": "pipe.belajar", "messages": [{"role": "user", "content": prompt}]}
    stub = Stub()
    original = pipe._OllamaClient
    pipe._OllamaClient = lambda *a, **k: stub
    try:
        reply = asyncio.run(p.pipe(body=body, __files__=files,
                                   __metadata__={"chat_id": chat}, __chat_id__=chat))
    finally:
        pipe._OllamaClient = original
    return reply, stub


def main() -> int:
    pages = pages_of(13)

    check("one model is exposed", [m["id"] for m in pipe.Pipe().pipes()] == ["belajar"],
          str([m["id"] for m in pipe.Pipe().pipes()]))
    check("legacy ids still resolve", pipe._intent_mode("ringkasan", "apa ini", pages, {}) in ("summary", "ask"),
          "")

    # Intent from the message, no dropdown.
    check("an empty message with a PDF means: summarise",
          pipe._intent_mode("belajar", "", pages, {}) == "summary", "")
    check("'rangkum' means: summarise", pipe._intent_mode("belajar", "rangkum", pages, {}) == "summary", "")
    check("'kuis' means: quiz", pipe._intent_mode("belajar", "kuis dong", pages, {}) == "quiz", "")
    check("a question after a summary means: answer it",
          pipe._intent_mode("belajar", "kenapa itu penting?", pages, {"range": [0, 2]}) == "ask", "")
    check("a bare answer while a quiz is running stays in the quiz",
          pipe._intent_mode("belajar", "A", pages,
                            {"built": True, "questions": [{"q": 1}], "answers": []}) == "quiz", "")
    check("'lanjut' during a quiz stays in the quiz",
          pipe._intent_mode("belajar", "lanjut", pages,
                            {"built": True, "questions": [{"q": 1}], "answers": []}) == "quiz", "")

    # Defaults: short handouts are summarised whole, long ones start small.
    short = pages_of(8)
    check("a short PDF is summarised whole by default",
          pipe._default_range(short) == (0, 7), str(pipe._default_range(short)))
    check("a long PDF starts with the first pages",
          pipe._default_range(pages) == (0, 2), str(pipe._default_range(pages)))

    # End to end: bare PDF, then a bare "lanjut".
    p, uploads = engine("a")
    reply, stub = send(p, uploads, "")
    check("a PDF with no message still gets a summary", "# Ringkasan" in reply, reply[:70])
    check("the summary offers 'lanjut' for the rest", "lanjut" in reply.lower(), reply[-90:].replace("\n", " "))
    state = pipe._session_load(p.valves.CACHE_DIR, "c1")
    check("the session remembers where to continue", state.get("next") == 3, str(state.get("next")))

    reply2, _ = send(p, uploads, "lanjut")
    check("a bare 'lanjut' summarises the next pages",
          "# Ringkasan" in reply2 and reply2.splitlines()[0] != reply.splitlines()[0],
          f"{reply.splitlines()[0]} -> {reply2.splitlines()[0]}")

    # A PDF that fits in one go must not nag about continuing.
    p2, uploads2 = engine("b", n_pages=8)
    reply3, _ = send(p2, uploads2, "rangkum")
    check("a summary that covers the whole document offers no 'lanjut'",
          "lanjut" not in reply3.lower(), reply3[-90:].replace("\n", " "))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
