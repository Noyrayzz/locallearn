"""Follow-up turns: a question about what was just shown must be answered.

The failure this pins: Open WebUI sends only the current message's attachments,
so a second turn ("kenapa itu penting?") arrived with no files and the pipe
answered "Unggah dulu file PDF-nya" — or, when files were present but no page
range, it re-printed the same summary. Both read as "it refuses to answer".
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
SOURCE_PDF = HERE / "fixtures" / "materi.pdf"


class Stub:
    """Answers like the model would, and records what it was asked."""

    def __init__(self) -> None:
        self.stats: list[dict] = []
        self.seen: list[str] = []

    async def chat(self, messages, num_predict=700, **kwargs):
        joined = "\n".join(m.get("content", "") for m in messages)
        self.seen.append(joined)
        if "Pertanyaan:" in joined:
            return "Karena tanpa hak istimewa itu, pelajar tetap kesulitan mengakses pendidikan."
        if "Gabungkan ringkasan" in joined:
            return "## Peta Konsep\nringkas\n## Poin Inti\n1. satu\n## Daftar Istilah\nistilah — arti"
        return "### Halaman hlm 1\n1. poin\n2. poin lain"


def engine(tag: str):
    """A pipe wired to a private cache dir and an uploads root with the fixture."""
    root = pathlib.Path(os.environ["TMPDIR"]) / f"ll-follow-{tag}"
    uploads = root / "uploads"
    shutil.rmtree(root, ignore_errors=True)
    uploads.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SOURCE_PDF, uploads / "materi.pdf")
    p = pipe.Pipe()
    p.valves.CACHE_DIR = str(root / "cache")
    pathlib.Path(p.valves.CACHE_DIR).mkdir(parents=True, exist_ok=True)
    p.valves.UPLOAD_ROOT = str(uploads)
    p.valves.ENABLE_WEB_SEARCH = False
    p.valves.DEBUG = False
    return p, uploads


def send(p, uploads, prompt, chat="chat-1", attach=True, model="pipe.ringkasan"):
    files = []
    if attach:
        files = [{
            "type": "file",
            "file": {
                "filename": "materi.pdf",
                "path": str(uploads / "materi.pdf"),
                "meta": {"content_type": "application/pdf"},
            },
        }]
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
    }
    # pipe() builds its own client; swap it so the test never needs a model.
    stub = Stub()
    original = pipe._OllamaClient
    pipe._OllamaClient = lambda *a, **k: stub
    try:
        reply = asyncio.run(
            p.pipe(body=body, __files__=files, __metadata__={"chat_id": chat}, __chat_id__=chat)
        )
    finally:
        pipe._OllamaClient = original
    return reply, stub


def main() -> int:
    p, uploads = engine("a")

    first, _ = send(p, uploads, "ringkas hlm 1-2")
    check("the first turn summarises the PDF", "# Ringkasan" in first or "Peta Konsep" in first,
          first[:60])

    state = pipe._session_load(p.valves.CACHE_DIR, "chat-1")
    check("the session remembers the document for later turns",
          isinstance(state.get("pdf_item"), dict), str(state.get("pdf_item"))[:60])
    check("the session remembers the page range",
          state.get("range") == [0, 1], str(state.get("range")))

    # The turn that used to fail: no attachment at all.
    reply, stub = send(p, uploads, "kenapa itu penting?", attach=False)
    check("a follow-up without an attachment is answered, not refused",
          "Unggah dulu file PDF-nya" not in reply, reply[:70])
    check("the answer comes from the page range already studied",
          any("[hlm PDF ke-1]" in s and "Pertanyaan: kenapa itu penting" in s for s in stub.seen)
          and "> Sumber: hlm PDF ke-1" in reply,
          reply[-90:].replace("\n", " "))
    check("the follow-up is not turned into another summary",
          "## Peta Konsep" not in reply, reply[:60])

    # A new explicit range must still summarise, not answer as a question.
    reply, stub = send(p, uploads, "ringkas hlm 2-3", attach=False)
    check("a new range still produces a summary",
          "Peta Konsep" in reply or "# Ringkasan" in reply, reply[:60])
    check("the session follows the new range",
          pipe._session_load(p.valves.CACHE_DIR, "chat-1").get("range") == [1, 2], "")

    # Quiz mode: "kenapa jawaban nomor 3 B?" is a question about the quiz.
    q, quploads = engine("q")
    send(q, quploads, "kuis hlm 1-2", chat="quiz-1", model="pipe.kuis")
    qstate = pipe._session_load(q.valves.CACHE_DIR, "quiz-1")
    qstate["questions"] = [{"question": "Apa itu?", "answer": "A", "source_quote": "x"}]
    pipe._session_save(q.valves.CACHE_DIR, "quiz-1", qstate)

    reply, stub = send(q, quploads, "kenapa jawaban nomor 1 A?", chat="quiz-1",
                       attach=False, model="pipe.kuis")
    check("a quiz follow-up question is answered from the quiz context",
          "Unggah dulu file PDF-nya" not in reply and "> Sumber" in reply, reply[:70])

    # A plain quiz answer ("A") must remain an answer, not a question.
    reply, _ = send(q, quploads, "A", chat="quiz-1", attach=False, model="pipe.kuis")
    check("a bare quiz answer still goes through the quiz flow",
          "> Sumber: hlm" not in reply, reply[:70])

    # Attachment markup is appended by Open WebUI to every message; it must not
    # be mistaken for the learner's words, nor leak into saved state.
    check("attachment markup alone is not a question",
          pipe._looks_like_question('<attached_files> <file type="file" id="x" name="materi.pdf"/> </attached_files>') is False,
          "")
    check("'jelaskan bagian itu' counts as a question",
          pipe._looks_like_question("jelaskan bagian itu lebih detail") is True, "")
    check("a search query never quotes attachment markup",
          "<attached_files>" not in pipe._search_query_for(
              'ringkas hlm 1-2 <attached_files> <file type="file" id="x"/> </attached_files>'), "")
    check("saved session text has no attachment markup",
          "<attached_files>" not in str(pipe._session_load(p.valves.CACHE_DIR, "chat-1")),
          "")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
