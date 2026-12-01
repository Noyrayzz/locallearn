"""
Phase 0 benchmark: is Qwen3 4B non-thinking good enough, and fast enough,
for Indonesian study material on a CPU-only 8 GB machine?

What it measures, per PRD G-1/G-4 and NFR-01/02:
  * JSON validity rate           (target >= 90%)
  * source_quote match rate      (target >= 90%)
  * key appears in quote         (target >= 90%)
  * distractors absent from quote(target >= 90%)
  * wall time per question and per summary step
  * peak RSS of the whole test process + Ollama's RSS from the OS

It imports the *real* Pipe module, so the numbers describe shippable code and
the validator is exercised exactly as it runs in production.

Run:  .venv/Scripts/python.exe spike/benchmark_pdf.py
"""
from __future__ import annotations

import asyncio
import json
import pathlib
import statistics
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "functions"))

import pdf_study_pipe as ll  # noqa: E402  the actual Pipe

MODELS = ["qwen3:4b-instruct-2507-q4_K_M"]
PDF = HERE / "fixtures" / "materi.pdf"
OUT = HERE / "artifacts"


def ollama_rss_mb() -> float | None:
    """Resident memory of the Ollama server *and its children*.

    On Windows the weights live in a child process (`llama-server.exe`), so
    summing only processes named `ollama*` reports ~60 MB and misses the model
    entirely. Walk the tree from whoever is listening on 11434.
    """
    try:
        import psutil
    except ImportError:
        return None

    root = None
    for conn in psutil.net_connections(kind="inet"):
        if conn.laddr and conn.laddr.port == 11434 and conn.status == psutil.CONN_LISTEN:
            try:
                root = psutil.Process(conn.pid)
            except psutil.Error:
                continue
            break
    if root is None:
        return None

    total = 0
    try:
        procs = [root, *root.children(recursive=True)]
    except psutil.Error:
        procs = [root]
    for proc in procs:
        try:
            total += proc.memory_info().rss
        except psutil.Error:
            continue  # child exited mid-sample
    return round(total / (1024 * 1024), 1)


class RssSampler:
    """Sample total RAM while a model is actually generating.

    Ollama unloads the model after a delay, so a before/after pair is
    meaningless — this polls during the run and keeps the maximum.
    """

    def __init__(self, interval: float = 1.0):
        self.interval = interval
        self.peak = 0.0
        self.samples: list[float] = []
        self._task: asyncio.Task | None = None

    async def _loop(self) -> None:
        while True:
            val = ollama_rss_mb()
            if val:
                self.samples.append(val)
                self.peak = max(self.peak, val)
            await asyncio.sleep(self.interval)

    async def __aenter__(self):
        self._task = asyncio.create_task(self._loop())
        return self

    async def __aexit__(self, *exc):
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass


def peak_rss_mb() -> float:
    import ctypes
    from ctypes import wintypes

    class PMC(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    pid = ctypes.windll.kernel32.GetCurrentProcess()
    counters = PMC()
    counters.cb = ctypes.sizeof(PMC)
    ctypes.windll.psapi.GetProcessMemoryInfo(pid, ctypes.byref(counters), counters.cb)
    return round(counters.PeakWorkingSetSize / (1024 * 1024), 1)


async def bench_model(model: str, pages: list[ll.Page]) -> dict:
    client = ll._OllamaClient("http://localhost:11434", model, num_ctx=4096)
    chunks = ll._question_chunks(pages)[: ll.MAX_QUESTIONS]

    rows = []
    for chunk in chunks:
        t0 = time.perf_counter()
        raw = await client.chat(
            [
                {"role": "system", "content": ll.QUESTION_SYSTEM},
                {"role": "user", "content": ll._question_prompt(chunk)},
            ],
            temperature=0.3,
            num_predict=600,
            json_mode=True,
        )
        wall = time.perf_counter() - t0

        data = ll._load_json_object(raw)
        json_ok = data is not None
        question, problems = ll.validate_question(raw, chunk)

        quote = str((data or {}).get("source_quote") or "")
        quote_ok, quote_score = ll._quote_matches(quote, chunk.source_quote_pool) if quote else (False, 0.0)

        key_ok = False
        distractor_clean = False
        options = (data or {}).get("options") or []
        answer_index = (data or {}).get("answer_index")
        if quote and isinstance(options, list) and len(options) == 4 and isinstance(answer_index, int) \
                and 0 <= answer_index <= 3:
            nquote = ll._normalize(quote)
            key_tokens = [t for t in ll._normalize(options[answer_index]).split()
                          if len(t) > 3 and t not in ll._STOPWORDS]
            key_ok = bool(key_tokens) and any(t in nquote for t in key_tokens)
            # Must call the same helper the shipped validator uses, or the
            # benchmark measures a different rule than production.
            lifted = [
                opt for i, opt in enumerate(options)
                if i != answer_index and isinstance(opt, str)
                and ll._distractor_lifted_from(opt, nquote)
            ]
            distractor_clean = not lifted

        rows.append({
            "page": chunk.label,
            "wall_s": round(wall, 2),
            "json_ok": json_ok,
            "quote_ok": quote_ok,
            "quote_score": round(quote_score, 3),
            "key_ok": key_ok,
            "distractor_clean": distractor_clean,
            "accepted": question is not None,
            "problems": problems,
            "question": question.as_dict() if question else None,
        })

    # One summary step, timed separately: that is what FR-06 pays per 3 pages.
    body = ll._body_pages(pages)[: ll.SUMMARY_GROUP_PAGES]
    chunk = ll.Chunk(pages=body)
    t0 = time.perf_counter()
    await client.chat(
        [
            {"role": "system", "content": ll.SYSTEM_PROMPT},
            {"role": "user", "content": (
                f"Ringkas halaman {chunk.label} ini dalam 3-5 poin inti. "
                f"Sertakan istilah penting beserta arti singkatnya.\n\n{chunk.source_quote_pool}"
            )},
        ],
        num_predict=600,
    )
    summary_wall = time.perf_counter() - t0

    n = len(rows) or 1
    return {
        "model": model,
        "num_questions": len(rows),
        "json_valid_rate": round(sum(r["json_ok"] for r in rows) / n, 3),
        "quote_match_rate": round(sum(r["quote_ok"] for r in rows) / n, 3),
        "key_in_quote_rate": round(sum(r["key_ok"] for r in rows) / n, 3),
        "distractor_clean_rate": round(sum(r["distractor_clean"] for r in rows) / n, 3),
        "accepted_rate": round(sum(r["accepted"] for r in rows) / n, 3),
        "question_wall_s": {
            "median": round(statistics.median([r["wall_s"] for r in rows]), 2),
            "values": [r["wall_s"] for r in rows],
        },
        "summary_step_wall_s": round(summary_wall, 2),
        "call_stats": client.stats,
        "rows": rows,
    }


async def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"PDF: {PDF}")
    pages = ll._usable_pages(ll._extract_pages(PDF))
    kinds = {}
    for p in pages:
        kinds[p.kind] = kinds.get(p.kind, 0) + 1
    print(f"pages={len(pages)} kinds={kinds}")
    print(f"  body labels: {[p.label for p in ll._body_pages(pages)]}")
    print(f"  filtered out: {[(p.label, p.kind) for p in pages if p.kind != 'body']}")

    results = []
    for model in MODELS:
        print(f"\n=== {model}")
        rss = RssSampler()
        async with rss:
            res = await bench_model(model, pages)
        res["ollama_peak_rss_mb"] = rss.peak
        res["ollama_samples_mb"] = rss.samples
        res["python_peak_rss_mb"] = peak_rss_mb()
        results.append(res)

        print(f"  JSON valid      : {res['json_valid_rate']:.0%}")
        print(f"  quote matched   : {res['quote_match_rate']:.0%}")
        print(f"  key in quote    : {res['key_in_quote_rate']:.0%}")
        print(f"  distractor clean: {res['distractor_clean_rate']:.0%}")
        print(f"  accepted        : {res['accepted_rate']:.0%}")
        print(f"  per-question s  : {res['question_wall_s']['median']} (median)")
        print(f"  summary step s  : {res['summary_step_wall_s']}")
        print(f"  ollama peak RSS : {res['ollama_peak_rss_mb']} MB")
        for row in res["rows"]:
            flag = "OK " if row["accepted"] else "REJ"
            print(f"    {flag} {row['page']:>12} {row['wall_s']:6.1f}s "
                  f"json={row['json_ok']} quote={row['quote_score']:.2f} {row['problems']}")

    out = OUT / "benchmark.json"
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nresults -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
