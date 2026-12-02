"""Pemeriksaan tema LocalLearn (offline, tanpa server).

Yang diverifikasi di browser secara terpisah: tema terang bertahan setelah
settings dimuat, empat kartu muncul di layar awal dan hilang di dalam chat,
serta klik kartu mengisi kolom tulisan. Skrip ini menjaga sisi berkasnya.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
checks: list[tuple[bool, str]] = []


def check(condition: bool, name: str) -> None:
    checks.append((bool(condition), name))
    print(f"{'PASS' if condition else 'FAIL'}  {name}")


def main() -> int:
    spec = importlib.util.find_spec("open_webui")
    static = Path(list(spec.submodule_search_locations)[0]) / "static"

    css = (ROOT / "themes" / "locallearn.css").read_text(encoding="utf-8")
    loader = (ROOT / "themes" / "loader.js").read_text(encoding="utf-8")

    check((static / "custom.css").read_text(encoding="utf-8") == css,
          "custom.css terpasang sama dengan berkas tema di repo")
    check((static / "loader.js").read_text(encoding="utf-8") == loader,
          "loader.js terpasang sama dengan berkas tema di repo")
    check((static / "locallearn" / "nunito.woff2").stat().st_size > 10000,
          "font Nunito terpasang lokal (tetap offline)")
    # Open WebUI menghapus semua berkas di static/ setiap start lalu menyalin
    # ulang dari frontend/static/, jadi sumber itu yang harus memuat tema.
    source = static.parent / "frontend" / "static"
    check((source / "custom.css").read_text(encoding="utf-8") == css,
          "frontend/static/custom.css memuat tema (tahan restart)")
    check((source / "loader.js").read_text(encoding="utf-8") == loader,
          "frontend/static/loader.js memuat tema (tahan restart)")
    check((static / "locallearn" / "OFL.txt").is_file(),
          "lisensi font ikut disalin")

    check("ll-quickstart" in loader, "kartu mulai-cepat ada di loader")
    check("location.pathname.startsWith('/c/')" in loader,
          "kartu disembunyikan di dalam percakapan")
    check("EXPLICIT" in loader and "'dark'" in loader,
          "pilihan tema gelap pengguna tetap dihormati")
    check("background-attachment: fixed" not in css,
          "tidak ada background fixed (berat di mesin 8 GB)")
    check("@font-face" in css and "LocalLearn Sans" in css, "font wajah dimuat dari /static")

    failed = [name for ok, name in checks if not ok]
    print(f"\n{len(checks) - len(failed)}/{len(checks)} pemeriksaan tema lolos")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
