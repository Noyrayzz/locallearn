"""Web-search behaviour: the offer, the gate, and what a web answer may contain.

Network-dependent checks are skipped unless LOCALLEARN_LIVE_SEARCH=1, so the
release gate stays hermetic. Everything else runs offline against stubbed
search results and a stub model.
"""
from __future__ import annotations

import asyncio
import os
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))

from test_security import check, load_pipe, results  # noqa: E402

pipe = load_pipe()

FAKE_RESULTS = [
    {"title": "Dampak Pendudukan Jepang di Bidang Ekonomi — Kompas",
     "url": "https://www.kompas.com/skola/read/2020/03/26/180000469/akibat",
     "snippet": "Jepang mengerahkan tenaga kerja dan hasil bumi untuk kebutuhan perang."},
    {"title": "Romusha — Wikipedia",
     "url": "https://id.wikipedia.org/wiki/R%C5%8Dmusha",
     "snippet": "Romusha adalah pekerja paksa pada masa pendudukan Jepang."},
]


class StubModel:
    def __init__(self) -> None:
        self.stats: list[dict] = []

    async def chat(self, messages, **kwargs):
        self.last = messages[-1]["content"]
        return "Tenaga kerja dikerahkan untuk perang [1]. Romusha adalah kerja paksa [2]."


def main() -> int:
    # 1. Trigger parsing: only an explicit ask starts a search.
    check("explicit ask becomes a query",
          pipe._search_intent("cari di internet dampak romusha") == "dampak romusha",
          str(pipe._search_intent("cari di internet dampak romusha")))
    check("politeness and page ranges are stripped",
          pipe._search_intent("tolong cari kan di web dampak ekonomi 1945")
          == "dampak ekonomi 1945",
          str(pipe._search_intent("tolong cari kan di web dampak ekonomi 1945")))
    check("a normal request never searches",
          pipe._search_intent("ringkas hlm 1-3") is None
          and pipe._search_intent("buat soal hlm 4-6") is None)

    # 2. The offer fires only when the material really looks insufficient.
    pages = [pipe.Page(number=i, label=f"hlm {i+1}", text="fotosintesis klorofil " * 40)
             for i in range(3)]
    off_topic = pipe._search_offer("dampak ekonomi pendudukan jepang", pages, pages)
    on_topic = pipe._search_offer("bagaimana fotosintesis memakai klorofil", pages, pages)
    check("off-topic question gets an offer", "cari di internet" in off_topic, off_topic[:60])
    check("on-topic question gets no offer", on_topic == "", on_topic[:60])

    thin = [pipe.Page(number=0, label="hlm 1", text="isi " * 60, kind="body"),
            pipe.Page(number=1, label="hlm 2", text="", kind="blank"),
            pipe.Page(number=2, label="hlm 3", text="", kind="blank")]
    check("mostly-empty material gets an offer",
          "belum cukup" in pipe._search_offer("apa saja bab 1", thin, thin))

    # 3. A web answer is labelled, cites numbered sources, and is not mixed
    #    with PDF page numbers. The model's own "Sumber:" line is dropped.
    answer = pipe._render_web_answer(
        "dampak romusha", "Dikerahkan untuk perang [1].\nSumber: [1]", FAKE_RESULTS
    )
    check("web answer says it is not from the PDF",
          "bukan" in answer and "internet" in answer.lower(), answer[:48])
    check("sources are the code's own list",
          "1. [" in answer and "kompas.com" in answer and "Sumber: [1]" not in answer,
          answer.splitlines()[-1][:60])
    check("no PDF page claim on a web answer", "hlm" not in answer.lower())

    # 4. End-to-end: asking for a search works with no PDF attached at all.
    replies = {}

    class _StubClientFactory:
        """Stands in for the Ollama client so this check needs no model server."""

        def __init__(self, *args, **kwargs):
            self.stats = []

        async def chat(self, messages, **kwargs):
            return "Tenaga kerja dikerahkan untuk perang [1]."

    async def run_search():
        real = pipe._web_search
        real_client = pipe._OllamaClient
        pipe._web_search = lambda *a, **k: (FAKE_RESULTS, "")
        pipe._OllamaClient = _StubClientFactory
        try:
            return await pipe.Pipe().pipe(
                {"model": "pdf_study_pipe.ringkasan",
                 "messages": [{"role": "user", "content": "cari di internet dampak romusha"}]},
                __metadata__={"chat_id": "web-test"}, __chat_id__="web-test",
            )
        finally:
            pipe._web_search = real
            pipe._OllamaClient = real_client

    reply = asyncio.run(run_search())
    check("search works without any attachment",
          "Jawaban dari internet" in reply and "kompas.com" in reply, reply[:52])

    # 5. Offline or blocked: a clear message, never a traceback.
    _, error = pipe._web_search("x", "http://127.0.0.1:9", 2, 2)
    check("an unreachable network produces a readable message",
          "internet" in error and "Traceback" not in error, error[:70])

    # 6. Numbers in prose are not page instructions.
    pages3 = [pipe.Page(number=i, label=f"hlm {i+1}", text="kisi kisi " * 30, kind="body")
              for i in range(3)]
    check("prose numbers are not read as a page range",
          pipe.parse_page_range("tolong rangkumkan tambah dari internet kalo perlu", pages3) is None
          and pipe.parse_page_range("apa yang terjadi tahun 1945-1949", pages3) is None)
    check("a real page instruction is still read",
          pipe.parse_page_range("ringkas hlm 1-15", pages3) == (1, 15)
          and pipe.parse_page_range("4-9", pages3) == (4, 9))

    # 7. A range past the end adjusts itself instead of asking the user to retype.
    first, last, note = pipe._range_or_whole("ringkas hlm 49-58", pages3)
    check("out-of-range falls back to the whole document",
          (first, last) == (0, 2) and "seluruh dokumen" in note, note[:70])

    # 8. "kalau perlu ambil dari internet" is already consent.
    check("'kalo perlu' pre-authorises the search",
          pipe._pre_authorized("tolong rangkumkan tambah dari internet kalo perlu")
          and not pipe._pre_authorized("ringkas hlm 1-3"))
    topical = [pipe.Page(number=i, label=f"hlm {i+1}", kind="body",
                         text="Kisi-kisi ujian. Indikator: kebijakan romusha dan dampaknya "
                              "bagi rakyat. Romusha memaksa kerja paksa. Dampak romusha berat.")
               for i in range(3)]
    query = pipe._search_query_for("tambah dari internet kalo perlu", topical)
    check("a filler-only request searches the document topic, not its title",
          "romusha" in query.lower() and "kisi" not in query.lower(), query[:60])

    # 8b. The same question asked twice must not hit the network twice.
    import tempfile

    calls = {"n": 0}

    def counting_search(*args, **kwargs):
        calls["n"] += 1
        return list(FAKE_RESULTS), ""

    real_search = pipe._web_search
    pipe._web_search = counting_search
    try:
        with tempfile.TemporaryDirectory() as tmp:
            cached_pipe = pipe.Pipe()
            cached_pipe.valves.CACHE_DIR = tmp
            first, _ = cached_pipe._search_cached("dampak romusha")
            second, _ = cached_pipe._search_cached("  Dampak  Romusha ")
        check("an identical search is served from cache", calls["n"] == 1 and bool(second),
              f"{calls['n']} upstream call(s)")
    finally:
        pipe._web_search = real_search

    # 9. Fetching result pages must not become a request forger.
    check("loopback and link-local targets are refused",
          not pipe._is_public_url("http://127.0.0.1:8080/api/config")
          and not pipe._is_public_url("http://169.254.169.254/latest/meta-data")
          and not pipe._is_public_url("http://10.0.0.5/admin")
          and not pipe._is_public_url("file:///etc/passwd"))
    check("a public address is allowed",
          pipe._is_public_url("https://93.184.216.34/"))
    check("no page text is read from a private target",
          pipe._page_text("http://127.0.0.1:9/", 2) == "")

    if os.environ.get("LOCALLEARN_LIVE_SEARCH") == "1":
        live, err = pipe._web_search("pendudukan jepang romusha", "", 3, 20)
        check("live search returns usable sources",
              bool(live) and all(r["url"].startswith("http") for r in live),
              f"{len(live)} results, err={err[:30]}")

    passed = sum(1 for ok, _, _ in results if ok)
    print(f"\n{passed}/{len(results)} web-search checks passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
