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


def static_dir() -> Path:
    spec = importlib.util.find_spec("open_webui")
    if spec is None or not spec.submodule_search_locations:
        raise SystemExit("Open WebUI belum terpasang di environment ini.")
    path = Path(list(spec.submodule_search_locations)[0]) / "static"
    if not path.is_dir():
        raise SystemExit(f"Direktori static tidak ditemukan: {path}")
    return path


def main() -> int:
    static = static_dir()
    fonts = static / "locallearn"
    fonts.mkdir(parents=True, exist_ok=True)

    copied = []
    for src, dst in (
        (THEME / "locallearn.css", static / "custom.css"),
        (THEME / "loader.js", static / "loader.js"),
        (THEME / "fonts" / "nunito.woff2", fonts / "nunito.woff2"),
        (THEME / "fonts" / "OFL.txt", fonts / "OFL.txt"),
    ):
        if not src.is_file():
            raise SystemExit(f"Berkas tema hilang: {src}")
        shutil.copyfile(src, dst)
        copied.append(dst.name)

    print("Tema LocalLearn terpasang:", ", ".join(copied))
    print("Lokasi:", static)
    print("Muat ulang halaman (Ctrl+Shift+R) untuk melihat perubahannya.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
