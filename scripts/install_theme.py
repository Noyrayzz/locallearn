"""Pasang tema LocalLearn ke instalasi Open WebUI yang sudah ada.

Open WebUI menyediakan dua hook resmi yang memang kosong untuk dikustomisasi:
  static/custom.css  -> dimuat oleh frontend/index.html
  static/loader.js   -> dimuat sebelum custom.css, untuk default tema
Jadi tidak ada fork dan tidak ada berkas Open WebUI yang ditimpa selain kedua
hook tersebut. Font disalin apa adanya supaya antarmuka tetap 100% offline.

Jalankan ulang kapan saja; idempoten.
"""
from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = ROOT / "themes"


def package_dir() -> Path:
    spec = importlib.util.find_spec("open_webui")
    if spec is None or not spec.submodule_search_locations:
        raise SystemExit("Open WebUI belum terpasang di environment ini.")
    path = Path(list(spec.submodule_search_locations)[0])
    if not (path / "static").is_dir():
        raise SystemExit(f"Direktori static tidak ditemukan: {path / 'static'}")
    return path


def main() -> int:
    package = package_dir()
    static = package / "static"
    source = package / "frontend" / "static"
    fonts = static / "locallearn"
    fonts.mkdir(parents=True, exist_ok=True)
    source_fonts = source / "locallearn"
    if source.is_dir():
        source_fonts.mkdir(parents=True, exist_ok=True)

    # Setiap start, Open WebUI menghapus semua berkas di static/ lalu menyalin
    # ulang dari frontend/static/. Menulis ke sumber itu yang membuat tema
    # bertahan; salinan di static/ membuatnya langsung berlaku tanpa restart.
    copies = [
        (THEME / "locallearn.css", static / "custom.css"),
        (THEME / "loader.js", static / "loader.js"),
        (THEME / "fonts" / "nunito.woff2", fonts / "nunito.woff2"),
        (THEME / "fonts" / "OFL.txt", fonts / "OFL.txt"),
    ]
    if source.is_dir():
        copies += [
            (THEME / "locallearn.css", source / "custom.css"),
            (THEME / "loader.js", source / "loader.js"),
            (THEME / "fonts" / "nunito.woff2", source_fonts / "nunito.woff2"),
            (THEME / "fonts" / "OFL.txt", source_fonts / "OFL.txt"),
        ]

    copied = []
    for src, dst in copies:
        if not src.is_file():
            raise SystemExit(f"Berkas tema hilang: {src}")
        shutil.copyfile(src, dst)
        copied.append(str(dst.relative_to(package)))

    print("Tema LocalLearn terpasang:", ", ".join(copied))
    print("Lokasi:", static)
    print("Muat ulang halaman (Ctrl+Shift+R) untuk melihat perubahannya.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
