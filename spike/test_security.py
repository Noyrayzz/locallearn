"""Security regressions for the controls added after the first audit run.

Each check fails if the corresponding control is removed, so the fix cannot
quietly disappear in a later refactor:

1. an upload path outside the uploads root is refused (arbitrary .pdf read);
2. a symlink named *.pdf pointing outside the root is refused;
3. a real upload inside the root is still accepted;
4. model text headed for chat markdown is escaped, and markup-laden questions
   are rejected before they are shown;
5. a summary range above the per-request chunk budget is refused without
   calling the model.
"""
from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import pathlib
import sys
import tempfile
import unittest.mock

import pymupdf

HERE = pathlib.Path(__file__).resolve().parent
PIPE_PATH = HERE.parent / "functions" / "pdf_study_pipe.py"

results: list[tuple[bool, str, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((ok, name, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))


def load_pipe():
    spec = importlib.util.spec_from_file_location("pdf_study_pipe", PIPE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    # dataclasses look their module up in sys.modules, so register it first.
    sys.modules["pdf_study_pipe"] = module
    spec.loader.exec_module(module)
    return module


def _fake_files(records: dict):
    """Stand in for open_webui's Files model so ownership can be tested offline."""
    import contextlib
    import types

    module = types.ModuleType("open_webui.models.files")

    class _Files:
        @staticmethod
        def get_file_by_id(file_id):
            return records.get(file_id)

    module.Files = _Files
    parent = types.ModuleType("open_webui")
    parent.__path__ = []
    models = types.ModuleType("open_webui.models")
    models.__path__ = []
    parent.models = models
    models.files = module

    @contextlib.contextmanager
    def ctx():
        saved = {k: sys.modules.get(k) for k in ("open_webui", "open_webui.models", "open_webui.models.files")}
        sys.modules.update({"open_webui": parent, "open_webui.models": models, "open_webui.models.files": module})
        try:
            yield
        finally:
            for key, value in saved.items():
                if value is None:
                    sys.modules.pop(key, None)
                else:
                    sys.modules[key] = value

    return ctx()


def make_pdf(path: pathlib.Path, pages: int) -> None:
    doc = pymupdf.open()
    for i in range(pages):
        page = doc.new_page()
        body = " ".join(
            f"Kalimat {i + 1} butir {n}: fotosintesis memakai klorofil untuk menyerap cahaya."
            for n in range(1, 25)
        )
        page.insert_textbox(
            pymupdf.Rect(40, 40, 555, 800), f"Bab {i + 1}\n\n{body}", fontsize=9
        )
    doc.save(path)
    doc.close()


def main() -> int:
    pipe = load_pipe()

    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp) / "uploads"
        outside = pathlib.Path(tmp) / "private"
        root.mkdir()
        outside.mkdir()

        victim = outside / "victim.pdf"
        make_pdf(victim, 1)

        inside = root / "real.pdf"
        make_pdf(inside, 2)

        # 1. path outside the uploads root
        try:
            pipe._resolve_upload_path(str(victim), [root])
            check("path outside the uploads root is refused", False, "accepted")
        except pipe.PDFError as exc:
            check("path outside the uploads root is refused", True, str(exc)[:48])

        # 2. traversal through .. segments
        try:
            pipe._resolve_upload_path(str(root / ".." / "private" / "victim.pdf"), [root])
            check(".. traversal out of the root is refused", False, "accepted")
        except pipe.PDFError:
            check(".. traversal out of the root is refused", True)

        # 3. a symlink named *.pdf is refused -- tested deterministically: on a
        # Windows host without link privilege creating one is impossible, so the
        # flag is driven directly on a path that exists.
        def symlink_flagged(path_: pathlib.Path) -> str:
            real_is_symlink = pathlib.Path.is_symlink
            with unittest.mock.patch.object(
                pathlib.Path,
                "is_symlink",
                lambda self: True if str(self) == str(path_) else real_is_symlink(self),
            ):
                try:
                    pipe._resolve_upload_path(str(path_), [root])
                    return "accepted"
                except pipe.PDFError:
                    return "refused"

        check("a symlink named *.pdf is refused", symlink_flagged(inside) == "refused",
              "flag driven directly")

        link = root / "innocent.pdf"
        try:
            link.symlink_to(victim)
        except (OSError, NotImplementedError):
            check("a real symlink to another document is refused",
                  symlink_flagged(inside) == "refused",
                  "link creation unavailable; flag driven directly")
        else:
            try:
                pipe._resolve_upload_path(str(link), [root])
                check("a real symlink to another document is refused", False, "accepted")
            except pipe.PDFError:
                check("a real symlink to another document is refused", True)

        # 4. the legitimate case still works
        try:
            resolved = pipe._resolve_upload_path(str(inside), [root])
            check("real upload inside the root is accepted", resolved == inside.resolve(),
                  str(resolved.name))
        except pipe.PDFError as exc:
            check("real upload inside the root is accepted", False, str(exc)[:60])

        # 5. chat markdown cannot be driven by model text
        hostile = '![x](http://attacker.invalid/p.png) <img src="http://a.invalid"> [y](http://a)'
        escaped = pipe._safe_text(hostile)
        check("markup in model text is escaped",
              "![x](" not in escaped and "<img" not in escaped and "](" not in escaped,
              escaped[:52])

        poisoned = {
            "question": "Apa gambar ini ![x](http://attacker.invalid/p.png)?",
            "options": ["satu", "dua", "tiga", "empat"],
            "answer_index": 0,
            "explanation": "Karena itu",
            "source_quote": "fotosintesis memakai klorofil untuk menyerap cahaya",
        }
        chunk_text = "Kalimat 1 butir 1: fotosintesis memakai klorofil untuk menyerap cahaya."
        page = pipe.Page(number=0, label="hlm 1", text=chunk_text)
        chunk = pipe.Chunk(pages=[page])
        _q, problems = pipe.validate_question(json.dumps(poisoned), chunk)
        check("question carrying an image is rejected", "markup_in_question" in problems,
              ",".join(problems[:3]))

        # 6. summary chunk budget is enforced before any model call
        big = pathlib.Path(tmp) / "big.pdf"
        make_pdf(big, 40)
        os.environ.setdefault("LOCALLEARN_UPLOAD_ROOT", str(tmp))
        engine = pipe.Pipe()
        try:
            _path, pages, _digest = asyncio.run(engine._open_pdf([{
                "type": "file",
                "file": {"filename": big.name, "path": str(big)},
            }]))
        except pipe.PDFError as exc:
            check("summary budget test reaches the pipe", False, str(exc)[:60])
        else:
            selected = [p for p in pages if p.kind == "body"]
            chunks = pipe._summary_chunks(selected)
            check("chunk count exceeds the budget for 40 pages",
                  len(chunks) > pipe.MAX_SUMMARY_CHUNKS, f"{len(chunks)} chunks")
            # The budget check must fire before the model is ever reached, so
            # an inert client is enough here.
            reply = asyncio.run(
                engine._mode_summary("ringkas hlm 1-40", pages, "digest", "chat-x", object())
            )
            check("over-budget range is refused with a message",
                  "batas" in reply and "langkah" in reply, reply[:64])

        # 7. the summary escaper must not flatten the structure the prompt asks for
        structured = "## Peta Konsep\n- satu\n- dua\n\n## Poin Inti\n1. tiga"
        kept = pipe._safe_block(structured)
        check("summary keeps headings and line breaks",
              "## Peta Konsep" in kept and kept.count("\n") >= 4 and "- satu" in kept,
              repr(kept[:40]))
        hostile_block = "## Judul\n![x](http://a.invalid/p.png)\n[klik](http://b.invalid)"
        safe_block = pipe._safe_block(hostile_block)
        check("summary cannot carry an image or link",
              "![" not in safe_block and "](" not in safe_block,
              repr(safe_block[:44]))
        check("ordinary angular prose is not treated as markup",
              not pipe._has_markup("nilai x<y and z>w, lihat http://contoh.id"),
              "x<y and z>w")
        check("a real img tag is still rejected as markup",
              pipe._has_markup('lihat <img src="http://a.invalid/x.png">'),
              "<img>")

        check("any real HTML tag counts as markup",
              pipe._has_markup("<b>halo</b>") and pipe._has_markup("</template>"),
              "<b>")
        check("a tag glued to a word is still a tag",
              pipe._has_markup("kata<b>tebal</b>")
              and pipe._has_markup("x<img src=x onerror=alert(1)>"),
              "kata<b>")
        check("slash-joined tags are rejected",
              pipe._has_markup("<svg/onload=alert(1)>")
              and pipe._has_markup("<img/src=x onerror=1>"),
              "<svg/onload=…>")
        check("prose with an equation between brackets is not markup",
              not pipe._has_markup("Jika a<b dan c=a+b>d maka hipotesis ditolak.")
              and not pipe._has_markup("Bandingkan a<b dengan c=d>e pada tabel 3.")
              and not pipe._has_markup("Nilai p<0,05 dianggap signifikan, r>0,8 kuat."),
              "a<b dan c=a+b>d")
        check("valueless attributes on a known element are rejected",
              pipe._has_markup("<details open>") and pipe._has_markup("<video controls>"),
              "<details open>")
        ref = pipe._safe_block("[ref]: http://a.invalid/x\n\n[klik][ref] dan https://b.invalid")
        import re as _re
        check("reference links and bare URLs cannot stay clickable",
              "http&#58;" in ref and "https&#58;" in ref
              and not _re.search(r"(?<!\\)\[ref\]:", ref),
              repr(ref[:46]))
        try:
            asyncio.run(engine._open_pdf([{
                "type": "file",
                "file": {"filename": "big.pdf", "path": str(big)},
            }], {"id": "u2", "role": "user"}))
            check("an attachment without a verifiable file id is refused", False, "accepted")
        except pipe.PDFError as exc:
            check("an attachment without a verifiable file id is refused", True, str(exc)[:44])

        # ownership: the record must be this user's AND name the file we open
        import types as _types

        def rec(user_id, path):
            return _types.SimpleNamespace(user_id=user_id, path=str(path))

        def attempt_owner(item, user, records):
            with _fake_files(records):
                try:
                    asyncio.run(pipe._require_file_owner(item, user, pathlib.Path(os.path.realpath(inside))))
                    return "accepted"
                except pipe.PDFError as exc:
                    return f"refused: {exc}"

        mine = {"f1": rec("u1", inside)}
        theirs = {"f2": rec("u2", inside)}
        elsewhere = {"f3": rec("u1", victim)}
        no_path = {"f4": _types.SimpleNamespace(user_id="u1", path=None)}

        def item_with(fid):
            return {"type": "file", "file": {"id": fid, "filename": inside.name, "path": str(inside)}}

        owner = {"id": "u1", "role": "user"}
        check("owner check accepts the caller's own upload",
              attempt_owner(item_with("f1"), owner, mine) == "accepted")
        check("owner check refuses another account's record",
              attempt_owner(item_with("f2"), owner, theirs).startswith("refused"))
        check("owner check refuses a record naming a different file",
              attempt_owner(item_with("f3"), owner, elsewhere).startswith("refused"))
        check("owner check refuses a record with no stored path",
              attempt_owner(item_with("f4"), owner, no_path).startswith("refused"))
        check("admin may read but must still match the stored path",
              attempt_owner(item_with("f3"), {"id": "root", "role": "admin"}, elsewhere).startswith("refused"))
        check("admin reading with a matching path is allowed",
              attempt_owner(item_with("f1"), {"id": "root", "role": "admin"}, mine) == "accepted")

        # the whole open path must work for a caller, not only the refusal branch
        with _fake_files(mine):
            _p, ok_pages, _d = asyncio.run(engine._open_pdf(
                [item_with("f1")], {"id": "u1", "role": "user"}))
        check("open_pdf succeeds for the owner's own upload", len(ok_pages) == 2, f"{len(ok_pages)} pages")

    # 8. page labels come from the PDF and must be escaped where they are shown,
    #    including the rendered summary heading (keep the range inside the budget
    #    so the summary is actually produced).
    class _StubModel:
        def __init__(self):
            self.stats: list[dict] = []

        async def chat(self, messages, **kwargs):
            return "## Peta Konsep\n- klorofil menyerap cahaya\n## Poin Inti\n1. fotosistem"

    with tempfile.TemporaryDirectory() as tmp:
        poisoned = pathlib.Path(tmp) / "labels.pdf"
        doc = pymupdf.open()
        for i in range(9):
            page = doc.new_page()
            page.insert_textbox(
                pymupdf.Rect(40, 40, 555, 800),
                f"Bab {i + 1}\n\n" + "fotosintesis memakai klorofil untuk menyerap cahaya. " * 20,
                fontsize=9,
            )
        # Labels are arbitrary strings in the /PageLabels number tree; a prefix is
        # enough to carry Markdown image syntax into the chat pane.
        doc.set_page_labels([{
            "startpage": 0,
            "prefix": "![x](http://attacker.invalid/p.png) ",
            "style": "D",
            "firstpagenum": 1,
        }])
        doc.save(poisoned)
        doc.close()
        os.environ["LOCALLEARN_UPLOAD_ROOT"] = tmp
        engine = pipe.Pipe()
        _p, pages, digest = asyncio.run(engine._open_pdf([{
            "type": "file",
            "file": {"filename": poisoned.name, "path": str(poisoned)},
        }]))
        reply = asyncio.run(
            engine._mode_summary("ringkas hlm 1-9", pages, digest, "chat-y", _StubModel())
        )
        check("a hostile page label cannot render as an image",
              "![" not in reply and "](" not in reply and "&lt;img" not in reply,
              reply[:52])
        check("the summary body keeps its headings",
              "## Peta Konsep" in reply and "## Poin Inti" in reply,
              reply[:40])

    passed = sum(1 for ok, _, _ in results if ok)
    total = len(results)
    print(f"\n{passed}/{total} security checks passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
