"""
Build reproducible Indonesian test PDFs for LocalLearn Phase 0.

Produces three fixtures that exercise the PRD's parsing rules (FR-04, FR-05):
  materi.txt.pdf     - 12 pages of real Indonesian academic prose, 2 chapters,
                       plus a "Daftar Isi" page and a "Daftar Pustaka" page that
                       the filter must drop.
  scan.pdf           - image-only pages (rendered text, no text layer) so the
                       "OCR belum didukung" path can be tested.
  labels.pdf         - front cover + roman-numeral front matter, to test whether
                       page.get_label() returns anything useful.

Run:  .venv/Scripts/python.exe spike/make_fixtures.py
"""
from __future__ import annotations

import pathlib
import sys

import pymupdf

OUT = pathlib.Path(__file__).resolve().parent / "fixtures"

# Real Indonesian academic prose, one paragraph per (page, para) slot.
CHAPTERS = [
    (
        "BAB I PENDAHULUAN",
        [
            "Fotosintesis merupakan proses biokimia yang mengubah energi cahaya menjadi energi kimia di dalam sel tumbuhan. Proses ini berlangsung di kloroplas dan melibatkan dua tahap utama, yaitu reaksi terang dan siklus Calvin. Reaksi terang terjadi di membran tilakoid, sedangkan siklus Calvin berlangsung di stroma.",
            "Klorofil a dan klorofil b adalah pigmen utama yang menyerap cahaya pada panjang gelombang tertentu. Klorofil a menyerap paling kuat pada cahaya merah dan biru-violet, sementara klorofil b menyerap pada cahaya biru dan merah-jingga. Pigmen aksesori seperti karotenoid memperluas spektrum cahaya yang dapat dimanfaatkan tumbuhan.",
            "Pada reaksi terang, fotolisis air menghasilkan oksigen, proton, dan elektron. Elektron tersebut mengalir melalui rantai transpor elektron yang terdiri atas fotosistem II, plastokuinon, kompleks sitokrom b6f, plastosianin, dan fotosistem I. Aliran elektron ini memompa proton ke dalam lumen tilakoid dan membentuk gradien proton.",
            "Gradien proton yang terbentuk digunakan oleh ATP sintase untuk menghasilkan ATP melalui kemiosmosis. Selain ATP, reaksi terang juga menghasilkan NADPH yang dibentuk oleh enzim ferredoksin-NADP+ reduktase. Kedua senyawa ini menjadi sumber energi untuk tahap berikutnya.",
            "Siklus Calvin berlangsung dalam tiga fase, yaitu fiksasi karbon, reduksi, dan regenerasi akseptor. Enzim ribulosa-1,5-bisfosfat karboksilase atau RuBisCO mengikat karbon dioksida dan menggabungkannya dengan ribulosa-1,5-bisfosfat. Produk awal yang terbentuk adalah senyawa tiga karbon yang kemudian direduksi menjadi gliseraldehida-3-fosfat.",
        ],
    ),
    (
        "BAB II METABOLISME SEL",
        [
            "Respirasi seluler adalah proses pemecahan senyawa organik untuk menghasilkan energi dalam bentuk ATP. Proses ini terdiri atas glikolisis, dekarboksilasi oksidatif, siklus asam sitrat, dan rantai transpor elektron. Glikolisis berlangsung di sitoplasma dan tidak memerlukan oksigen.",
            "Pada glikolisis, satu molekul glukosa dipecah menjadi dua molekul piruvat dengan hasil bersih dua ATP dan dua NADH. Enzim heksokinase mengkatalisis fosforilasi glukosa menjadi glukosa-6-fosfat, sedangkan fosfofruktokinase mengatur laju keseluruhan jalur melalui inhibisi alosterik oleh ATP dan sitrat.",
            "Dekarboksilasi oksidatif mengubah piruvat menjadi asetil koenzim A di dalam matriks mitokondria. Enzim piruvat dehidrogenase melepaskan satu molekul karbon dioksida dan mereduksi NAD+ menjadi NADH. Asetil koenzim A kemudian memasuki siklus asam sitrat.",
            "Siklus asam sitrat atau siklus Krebs menghasilkan tiga NADH, satu FADH2, satu GTP, dan dua karbon dioksida per putaran. Siklus ini bersifat amfibolik karena berperan dalam katabolisme maupun anabolisme. Enzim sitrat sintase mengkatalisis reaksi pertama dengan menggabungkan asetil koenzim A dan oksaloasetat.",
            "Rantai transpor elektron terletak di membran mitokondria bagian dalam dan terdiri atas empat kompleks protein. Kompleks I, III, dan IV memompa proton ke ruang antarmembran sehingga menciptakan gradien elektrokimia. ATP sintase memanfaatkan gradien ini untuk memproduksi ATP, dan oksigen berperan sebagai akseptor elektron terakhir.",
        ],
    ),
]

REFERENCES = [
    "Campbell, N. A., & Reece, J. B. (2020). Biology: A Global Approach (12th ed.). Pearson.",
    "Alberts, B., Johnson, A., Lewis, J., et al. (2022). Molecular Biology of the Cell (7th ed.). Garland Science.",
    "Nelson, D. L., & Cox, M. M. (2021). Lehninger Principles of Biochemistry (8th ed.). Macmillan Learning.",
    "Taiz, L., & Zeiger, E. (2015). Plant Physiology and Development (6th ed.). Sinauer Associates.",
]


def _text_page(doc: pymupdf.Document, heading: str | None, para: str) -> None:
    page = doc.new_page(width=595, height=842)  # A4
    rect = pymupdf.Rect(64, 72, 531, 760)
    y = 72
    if heading:
        page.insert_text((64, y), heading, fontsize=16, fontname="helv")
        y += 34
    result = page.insert_textbox(
        pymupdf.Rect(64, y, 531, 780),
        para,
        fontsize=11,
        fontname="helv",
        lineheight=1.45,
        align=pymupdf.TEXT_ALIGN_JUSTIFY,
    )
    if result < 0:
        print(f"  ! text overflowed page by {-result:.0f}pt", file=sys.stderr)
    page.insert_text((64, 810), f"- {doc.page_count} -", fontsize=9, fontname="helv")


def build_materi() -> pathlib.Path:
    doc = pymupdf.open()

    # Cover
    cover = doc.new_page(width=595, height=842)
    cover.insert_text((64, 300), "BIOLOGI SEL DAN METABOLISME", fontsize=22, fontname="helv")
    cover.insert_text((64, 330), "Modul Ajar untuk SMA Kelas XI", fontsize=13, fontname="helv")
    cover.insert_text((64, 700), "Disusun oleh Tim Kurikulum", fontsize=10, fontname="helv")

    # Daftar isi -- must be filtered out (FR-05)
    toc = doc.new_page(width=595, height=842)
    toc.insert_text((64, 90), "DAFTAR ISI", fontsize=16, fontname="helv")
    for i, (title, _) in enumerate(CHAPTERS):
        toc.insert_text((64, 140 + i * 24), f"{title} .......... {3 + i * 6}", fontsize=11, fontname="helv")
    toc.insert_text((64, 210), "Daftar Pustaka .......... 15", fontsize=11, fontname="helv")

    for ci, (title, paras) in enumerate(CHAPTERS):
        for pi, para in enumerate(paras):
            _text_page(doc, title if pi == 0 else None, para)

    # Daftar pustaka -- must be filtered out (FR-05)
    ref = doc.new_page(width=595, height=842)
    ref.insert_text((64, 90), "DAFTAR PUSTAKA", fontsize=16, fontname="helv")
    for i, entry in enumerate(REFERENCES):
        ref.insert_textbox(
            pymupdf.Rect(64, 130 + i * 46, 531, 170 + i * 46), entry, fontsize=10, lineheight=1.3
        )

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "materi.pdf"
    doc.save(path)
    doc.close()
    return path


def build_scan() -> pathlib.Path:
    """Render text into an image and wrap it in a PDF with no text layer."""
    src = build_materi()
    srcdoc = pymupdf.open(src)
    doc = pymupdf.open()
    for pno in (3, 4):
        pix = srcdoc[pno].get_pixmap(dpi=150)
        page = doc.new_page(width=595, height=842)
        page.insert_image(page.rect, pixmap=pix)
    srcdoc.close()
    path = OUT / "scan.pdf"
    doc.save(path)
    doc.close()
    return path


def build_labels() -> pathlib.Path:
    """Front matter with roman numerals, then arabic body: tests page.get_label()."""
    doc = pymupdf.open()
    front = doc.new_page(width=595, height=842)
    front.insert_text((64, 90), "KATA PENGANTAR", fontsize=16, fontname="helv")
    front.insert_textbox(
        pymupdf.Rect(64, 120, 531, 400),
        "Puji syukur penulis panjatkan atas selesainya modul ini. Modul disusun untuk "
        "memudahkan peserta didik memahami konsep biologi sel secara bertahap, dimulai "
        "dari struktur sel hingga metabolisme energi.",
        fontsize=11,
        lineheight=1.45,
    )
    for n in range(2):
        p = doc.new_page(width=595, height=842)
        p.insert_textbox(
            pymupdf.Rect(64, 90, 531, 500),
            "Halaman pengantar tambahan yang berisi ucapan terima kasih kepada pihak-pihak "
            "yang telah membantu penyusunan modul pembelajaran biologi ini.",
            fontsize=11,
            lineheight=1.45,
        )
    for i, (title, paras) in enumerate(CHAPTERS):
        for pi, para in enumerate(paras):
            _text_page(doc, title if pi == 0 else None, para)

    # Label front matter i, ii, iii and body 1..n like a real book.
    labels = {0: "i", 1: "ii", 2: "iii"}
    for i in range(3, doc.page_count):
        labels[i] = str(i - 2)
    doc.set_page_labels([{"startpage": 0, "prefix": "", "style": "r", "firstpagenum": 1}])
    path = OUT / "labels.pdf"
    doc.save(path)
    doc.close()
    return path


def main() -> None:
    for fn in (build_materi, build_scan, build_labels):
        p = fn()
        d = pymupdf.open(p)
        chars = [len(pg.get_text().strip()) for pg in d]
        labels = [pg.get_label() for pg in d]
        print(f"{p.name:14} pages={d.page_count:3}  chars/page={chars}")
        print(f"{'':14} labels={labels}")
        d.close()


if __name__ == "__main__":
    main()
