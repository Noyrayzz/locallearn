"""
Release gate (FR-14): run every check before shipping.

Order matters — the Pipe is installed first, then the suites run against the
live server. Exits non-zero if anything fails, so CI or `run_checks.bat` can
gate a release on it.

Run:  .venv/Scripts/python.exe spike/run_all.py
"""
from __future__ import annotations

import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
PY = pathlib.Path(__file__).resolve().parent.parent / ".venv" / "Scripts" / "python.exe"

STEPS = [
    ("fixtures", ["spike/make_fixtures.py"]),
    ("install pipe", ["spike/install_pipe.py"]),
    ("benchmark", ["spike/benchmark_pdf.py"]),
    ("smoke test", ["spike/smoke_test.py"]),
    ("edge cases", ["spike/test_edge_cases.py"]),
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
