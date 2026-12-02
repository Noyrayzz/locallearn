"""Named sections ("day 1-3", "bab 2") must resolve to the pages that hold them.

Reported: the module has "DAY 1 — DISCOVER", "DAY 2 — CREATE", "DAY 3 — IMPROVE"
on pages 9-11, but asking "rangkum day 1-3 ngapain aja" summarised the cover and
identity sheet instead, which reads as a refusal. The pipe only understood page
numbers, so a section name fell through to the default first pages.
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


class Stub:
    def __init__(self) -> None:
        self.stats: list[dict] = []
        self.seen: list[str] = []

    async def chat(self, messages, num_predict=700, **kwargs):
        joined = "\n".join(m.get("content", "") for m in messages)
        self.seen.append(joined)
        if "Gabungkan ringkasan" in joined:
            return "## Peta Konsep\nhari pertama mengamati\n## Poin Inti\n1. DAY 1\n## Daftar Istilah\nobservasi — pengamatan"
        return "### Halaman\n1. DAY 1 observasi\n2. DAY 2 rancangan"


def make_pages():
    """A module shaped like the reported one: cover, front matter, four days."""
    texts = {
        0: "PERAN TEKNOLOGI PADA MASYARAKAT Kelas XI Modul Kokurikuler",
        1: "IDENTITAS NAMA SATUAN PENDIDIKAN SMK TELKOM",
        2: "DIMENSI PROFIL LULUSAN PENALARAN KRITIS kemampuan peserta didik",
        3: "TUJUAN PEMBELAJARAN mengidentifikasi kebutuhan masyarakat",
        4: "INFORMASI UMUM PRAKTIK PEDAGOGIS project based learning observasi",
        5: "PILIHAN KATEGORI PROYEK eco innovation smart village",
        6: "DAY 1 DISCOVER Identifikasi Masalah dan Kebutuhan Masyarakat tujuan kegiatan murid mampu memahami",
        7: "Kegiatan Inti murid menyusun rencana pengerjaan membagi tugas setiap anggota kelompok",
        8: "Kegiatan Penutup refleksi untuk rancangan pada Day 2",
        9: "DAY 2 CREATE Perancangan dan pembuatan solusi murid mampu merancang produk media sistem",
        10: "Kegiatan Inti kelompok melanjutkan pengerjaan projek hingga selesai",
        11: "DAY 3 IMPROVE Penyempurnaan Projek tujuan kegiatan murid mampu menyempurnakan",
        12: "Kegiatan Inti uji coba serta penyempurnaan hasil",
        13: "DAY 4 IMPACT Implementasi Projek presentasi hasil",
        14: "Aspek Indikator Sangat Baik Cukup Perlu Bimbingan",
    }
    return [
        pipe.Page(number=n, label=f"hlm {n + 1}", text=t, kind="body")
        for n, t in sorted(texts.items())
    ]


def main() -> int:
    pages = make_pages()

    resolved = pipe._section_range("rangkum day 1-3 ngapain aja", pages)
    check("'day 1-3' resolves to the pages that carry the headings",
          resolved is not None and (resolved[0], resolved[1]) == (6, 12),
          str(resolved[:2]) if resolved else "None")
    check("the note names the section it used",
          resolved is not None and "Day 1–Day 3" in resolved[2],
          resolved[2] if resolved else "")

    single = pipe._section_range("ringkas day 2 aja", pages)
    check("a single section works too and stops before the next one",
          single is not None and (single[0], single[1]) == (9, 10), str(single[:2]) if single else "None")

    check("a document without that numbering falls back honestly",
          pipe._section_range("ringkas bab 7", pages) is None, "")

    # A table of contents lists "BAB 2 ... 6". The number must not be read as
    # page 2 when the learner clearly means the chapter.
    toc = [
        pipe.Page(number=0, label="hlm 1", text="DAFTAR ISI", kind="toc"),
        pipe.Page(number=1, label="hlm 2",
                  text="DAFTAR ISI\nBAB 2 Subsektor Ekonomi Kreatif ....... 6", kind="toc"),
        pipe.Page(number=5, label="hlm 6",
                  text="BAB 2 SUBSEKTOR EKONOMI KREATIF\nAda 17 subsektor.", kind="body"),
        pipe.Page(number=8, label="hlm 9",
                  text="BAB 3 PEMASARAN DIGITAL\nEmpat kanal utama.", kind="body"),
    ]
    chapter = pipe._section_range("rangkum bab 2", toc)
    check("'rangkum bab 2' means the chapter, not page 2",
          chapter is not None and chapter[0] == 5, str(chapter[:2]) if chapter else "None")
    check("the table of contents is not chosen as the chapter",
          chapter is not None and chapter[0] != 1, str(chapter[0]) if chapter else "None")

    # End to end through summary mode: the reply must cover the days, not the cover.
    root = pathlib.Path(os.environ["TMPDIR"]) / "ll-sections"
    shutil.rmtree(root, ignore_errors=True)
    (root / "uploads").mkdir(parents=True)
    shutil.copyfile(pathlib.Path(__file__).resolve().parent / "fixtures" / "materi.pdf",
                    root / "uploads" / "materi.pdf")
    engine = pipe.Pipe()
    engine.valves.CACHE_DIR = str(root / "cache")
    pathlib.Path(engine.valves.CACHE_DIR).mkdir(parents=True, exist_ok=True)
    engine.valves.UPLOAD_ROOT = str(root / "uploads")
    engine.valves.ENABLE_WEB_SEARCH = False
    engine.valves.DEBUG = False

    stub = Stub()
    original = pipe._OllamaClient
    pipe._OllamaClient = lambda *a, **k: stub
    try:
        reply = asyncio.run(engine._mode_summary("rangkum day 1-3 ngapain aja", pages, "hashsec", "chatsec", stub))
    finally:
        pipe._OllamaClient = original

    check("the summary covers Day 1 through Day 3",
          "Day 1–Day 3" in reply and "Peta Konsep" in reply, reply[:90].replace("\n", " "))
    check("the cover pages are not summarised instead",
          "IDENTITAS NAMA SATUAN" not in "\n".join(stub.seen), "")
    check("the model was given the day pages",
          any("DAY 1 DISCOVER" in s for s in stub.seen) and any("DAY 3 IMPROVE" in s for s in stub.seen),
          "")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
