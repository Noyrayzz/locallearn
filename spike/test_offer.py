"""The "material is insufficient" offer must not fire when the document has it.

Reported: a slide titled "PILIHAN KATEGORI PROYEK" was in the PDF, the learner
asked "pilihan kategori project nya ada apa aja", and the pipe answered that the
material did not cover the question and offered a web search.

Two causes fixed here:
- spelling variants (project/proyek) counted as different words
- only the selected range was searched, not the rest of the document
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_security import check, load_pipe  # noqa: E402

pipe = load_pipe()

SLIDE = (
    "PILIHAN KATEGORI PROYEK 4-DAY COMMUNITY IMPACT PROJECT "
    "ECO INNOVATION berfokus pada pengembangan solusi dan inovasi sederhana "
    "untuk membantu masyarakat mengelola sampah menghemat sumber daya "
    "digital waste bank eco sorting guide smart energy tracker eco campaign kit "
    "SMART VILLAGE SMART RT berfokus pada pemanfaatan teknologi digital untuk "
    "membantu pengurus rt rw desa komunitas memanfaatkan informasi "
    "smart rt information digital event registration community information kit"
)
OTHER = (
    "Fotosintesis berlangsung di kloroplas dan terdiri atas reaksi terang serta "
    "siklus Calvin yang mengikat karbon dioksida menjadi glukosa."
)


def page(number: int, label: str, text: str):
    return pipe.Page(number=number, label=label, text=text, kind="body")


def main() -> int:
    check("a spelling variant still counts as the same word",
          pipe._topic_overlap("pilihan kategori project", SLIDE) >= 0.99,
          f"{pipe._topic_overlap('pilihan kategori project', SLIDE):.2f}")

    pages = [page(0, "hlm 1", OTHER), page(1, "hlm 2", OTHER), page(2, "hlm 12", SLIDE)]
    selected = [pages[0]]

    offer = pipe._search_offer("pilihan kategori project nya ada apa aja", pages, selected)
    check("the offer does not claim the material lacks the topic",
          "tidak ada di materi" not in offer, offer[:90])
    check("the offer points at the page that actually has it",
          "hlm 12" in offer, offer[:90])
    check("the suggested command reads naturally (no doubled 'hlm')",
          "hlm hlm" not in offer and "ringkas hlm 12" in offer, offer[:90])
    check("the offer still lets the learner search the web",
          "cari di internet" in offer, offer[:90])

    # A topic that is nowhere in the document must keep the honest refusal.
    absent = pipe._search_offer("jelaskan hukum ohm dan hambatan listrik", pages, selected)
    check("an absent topic still gets the honest refusal",
          "tidak ada di materi" in absent or "belum cukup" in absent, absent[:90])

    # Fully covered, in-range questions get no nagging offer at all.
    covered = pipe._search_offer("apa itu fotosintesis dan kloroplas", pages, selected)
    check("a covered question gets no offer", covered == "", covered[:80])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
