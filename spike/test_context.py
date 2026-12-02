"""Context-window safety: no prompt may exceed num_ctx, whatever the PDF looks like.

The failure this pins: a 3-page chunk of dense text produced a 6020-token prompt
against a 4096-token window, so Ollama answered 400 and the learner got a JSON
error instead of a summary.
"""
from __future__ import annotations

import asyncio
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_security import check, load_pipe, results  # noqa: E402

pipe = load_pipe()


class Recorder:
    """Stands in for the Ollama client and records every prompt it is given."""

    def __init__(self, window: int) -> None:
        self.window = window
        self.stats: list[dict] = []
        self.prompts: list[int] = []
        self.fail_on_overflow = True

    async def chat(self, messages, num_predict=700, **kwargs):
        tokens = sum(pipe._estimate_tokens(m.get("content", "")) for m in messages) + num_predict
        self.prompts.append(tokens)
        if self.fail_on_overflow and tokens > self.window:
            raise RuntimeError(
                f"Ollama 400: request ({tokens} tokens) exceeds the available context size ({self.window})"
            )
        return "## Peta Konsep\nringkas\n## Poin Inti\n1. satu\n## Daftar Istilah\nistilah — arti"


def page(number: int, chars: int) -> "pipe.Page":
    return pipe.Page(number=number, label=f"hlm {number + 1}", text="kata " * (chars // 5), kind="body")


def run(window: int, pages, prompt="ringkas hlm 1-30"):
    engine = pipe.Pipe()
    engine.valves.NUM_CTX = window
    engine.valves.CACHE_DIR = os.path.join(os.environ["TMPDIR"], f"ll-ctx-{window}")
    pathlib.Path(engine.valves.CACHE_DIR).mkdir(parents=True, exist_ok=True)
    for stale in pathlib.Path(engine.valves.CACHE_DIR).glob("*.json"):
        stale.unlink()
    client = Recorder(window)
    reply = asyncio.run(engine._mode_summary(prompt, pages, f"hash{window}", f"chat{window}", client))
    return reply, client


def main() -> int:
    dense = [page(i, 9000) for i in range(3)]           # ~1800 tokens each
    reply, client = run(4096, dense)
    check("a dense 3-page range stays inside a 4096 window",
          bool(client.prompts) and max(client.prompts) <= 4096,
          f"max prompt {max(client.prompts) if client.prompts else '?'} tokens")
    check("the summary is produced, not an Ollama error",
          "# Ringkasan" in reply and "exceeds the available context size" not in reply,
          reply[:60])

    # One page far larger than the whole window must be trimmed, not crash.
    huge = [page(0, 120_000)]
    reply, client = run(4096, huge, prompt="ringkas hlm 1")
    check("a single oversized page is trimmed, not sent whole",
          max(client.prompts) <= 4096 and "# Ringkasan" in reply,
          f"max prompt {max(client.prompts)} tokens")
    check("the learner is told the text was cut",
          "dipotong" in reply, reply[-160:].replace("\n", " ")[:90])
    check("a bare page command gets no search offer",
          "cari di internet" not in reply, reply[-90:].replace("\n", " "))

    # Many pages -> more steps, and the merge step must still fit.
    many = [page(i, 6000) for i in range(9)]
    reply, client = run(4096, many)
    check("a 9-page range keeps every prompt inside the window",
          max(client.prompts) <= 4096, f"{len(client.prompts)} calls, max {max(client.prompts)} tokens")

    # The shipped default must hold three dense pages without trimming.
    default_ctx = pipe.Pipe().valves.NUM_CTX
    check("the default context window is at least 8192", default_ctx >= 8192, str(default_ctx))
    reply, client = run(default_ctx, dense)
    check("3 dense pages fit the default window with room to spare",
          max(client.prompts) <= default_ctx, f"max prompt {max(client.prompts)} of {default_ctx}")
    check("at the default window nothing has to be cut",
          "dipotong" not in reply, reply[:60])

    # A tiny window must fail with advice, not a JSON error.
    reply, _client = run(512, dense)
    check("a window too small for the task is reported plainly",
          "konteks" in reply.lower() and "exceeds" not in reply, reply[:80])

    # Same guarantee at the real setting used in production.
    reply, client = run(4096, [page(i, 20000) for i in range(4)])
    check("4 very dense pages still fit",
          max(client.prompts) <= 4096 and "# Ringkasan" in reply,
          f"max prompt {max(client.prompts)} tokens")

    passed = sum(1 for ok, _, _ in results if ok)
    print(f"\n{passed}/{len(results)} context-window checks passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
