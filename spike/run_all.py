"""
Release gate (FR-14): run every check before shipping.

Order matters — the Pipe is installed first, then the suites run against the
live server. Exits non-zero if anything fails, so CI or `run_checks.bat` can
gate a release on it.

Run:  .venv/Scripts/python.exe spike/run_all.py
"""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
PY = pathlib.Path(__file__).resolve().parent.parent / ".venv" / "Scripts" / "python.exe"

# Subprocesses inherit this process's environment, so seed the same values the
# launcher would: the server-side tests need the vault key and data directory.
_LL_HOME = pathlib.Path(os.environ.get("LOCALLEARN_HOME") or pathlib.Path.home() / ".locallearn")
if not os.environ.get("WEBUI_SECRET_KEY"):
    _secret = _LL_HOME / "secret.key"
    if _secret.exists():
        os.environ["WEBUI_SECRET_KEY"] = _secret.read_text(encoding="utf-8").strip()

STEPS = [
    ("fixtures", ["spike/make_fixtures.py"]),
    ("install pipe", ["spike/install_pipe.py"]),
    ("benchmark", ["spike/benchmark_pdf.py"]),
    ("smoke test", ["spike/smoke_test.py"]),
    ("edge cases", ["spike/test_edge_cases.py"]),
    ("security regressions", ["spike/test_security.py"]),
    ("web search", ["spike/test_web_search.py"]),
    ("network guard", ["spike/test_ssrf.py"]),
    ("context window", ["spike/test_context.py"]),
    ("follow-up turns", ["spike/test_followup.py"]),
    ("search offer", ["spike/test_offer.py"]),
    ("install theme", ["scripts/install_theme.py"]),
    ("theme", ["spike/test_theme.py"]),
]


def main() -> int:
    root = HERE.parent
    failures = []
    for name, args in STEPS:
        print(f"\n{'=' * 60}\n{name}\n{'=' * 60}")
        proc = subprocess.run([str(PY), *args], cwd=root)
        if proc.returncode != 0:
            failures.append(name)
            print(f"!! {name} FAILED (exit {proc.returncode})")

    print("\n" + "=" * 60)
    if failures:
        print(f"RELEASE BLOCKED — failing: {', '.join(failures)}")
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
