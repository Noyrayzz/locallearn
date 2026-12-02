# LocalLearn

Asisten belajar **offline** untuk laptop 8 GB tanpa GPU. Unggah PDF materi, dapat
ringkasan per bagian dan kuis latihan — dengan **nomor halaman dan kutipan yang
ditempel oleh kode, bukan dikarang model**.

Dibangun di atas [Ollama](https://ollama.com) + [Open WebUI](https://openwebui.com). Setelah instalasi, tidak ada satu pun permintaan yang keluar ke internet.

**Repo:** <https://github.com/Noyrayzz/locallearn> · MIT · tanpa akun, tanpa cloud.

![MIT](https://img.shields.io/badge/lisensi-MIT-14776a)
![Python](https://img.shields.io/badge/Python-3.12-14776a)
![Offline](https://img.shields.io/badge/offline-100%25-14776a)
![Open WebUI](https://img.shields.io/badge/Open%20WebUI-0.13.5-d9822b)
![Model](https://img.shields.io/badge/model-Qwen3%204B%20Q4__K__M-d9822b)

---

## Demo

[![Tonton demo LocalLearn](brag-output/video.jpg)](brag-output/video.mp4)

Video 20 detik, 1080p: hook → layar awal → ringkasan dengan sitasi terverifikasi →
kuis dengan kunci — semuanya dari aplikasi yang berjalan di `localhost`.

---

## Kenapa

Alat AI yang ada butuh internet, RAM besar, atau jawabannya sulit dicek ke halaman
sumber. LocalLearn menempuh jalan lain:

- **Jalan di laptop sekolah.** Qwen3 4B kuantisasi Q4_K_M, CPU-only, puncak RAM
  aplikasi ~4,8 GB (batas desain 6,5 GB pada mesin 8 GB).
- **Sitasi tidak bisa dikarang.** Nomor halaman, kutipan, dan kunci jawaban
  seluruhnya berasal dari kode yang membaca PDF; model hanya menulis prosa.
- **Tanpa hafal perintah.** Kirim PDF saja, atau ketik `rangkum` / `kuis` / `lanjut`.
- **Tidak butuh akun, tidak butuh login.** Satu pengguna, satu laptop, jalan di
  `127.0.0.1`.

---

## Fitur

| | |
| --- | --- |
| **Ringkasan bertahap** | Peta Konsep, Poin Inti, Daftar Istilah. Halaman diringkas per 3 lembar lalu digabung; hasil di-cache. |
| **Kuis pilihan ganda** | Maksimal 5 soal, satu per satu, tiap soal wajib lolos verifikasi kutipan. |
| **Active recall** | Soal tanpa opsi; jawaban acuan + kutipan ditampilkan setelah kamu menjawab, dinilai sendiri. |
| **Tanya lanjutan** | "kenapa itu penting?" dijawab dari halaman yang tadi dibahas — tanpa unggah ulang. |
| **Judul bagian** | `rangkum day 1-3` atau `ringkas bab 2` tanpa mencari nomor halaman. |
| **Cari di internet (opsional)** | Hanya kalau kamu minta; hasil diberi label jelas dan terpisah dari materi. |
| **Tema ramah** | Antarmuka terang, membulat, huruf besar, 4 kartu kegiatan, chip saran. Tanpa fork Open WebUI. |

---

## Kebutuhan

| Komponen | Kebutuhan |
| --- | --- |
| OS | Windows 10/11, Ubuntu 22.04+, macOS 13+ |
| RAM | 8 GB (aplikasi ~4,8 GB saat inferensi) |
| Disk | ~7 GB (model 2,5 GB + Open WebUI + PyTorch CPU) |
| GPU | Tidak perlu |
| Internet | Hanya saat instalasi |
| Python | 3.12 (dipasang otomatis oleh `uv`) |

---

## Instalasi

```bash
git clone https://github.com/Noyrayzz/locallearn.git
cd locallearn
```

**Windows**

```bat
scripts\install-windows.bat
```

**Linux / macOS**

```bash
bash scripts/install-linux-mac.sh
```

Installer melakukan hal yang sama di kedua platform: menyiapkan Ollama, mengunduh
model, membuat venv Python 3.12, memasang PyTorch CPU-only, memasang
`open-webui==0.13.5` (di-pin), lalu mendaftarkan Pipe beserta temanya.
Waktu 30–60 menit, sebagian besar untuk unduh model.

---

## Menjalankan

```bash
# Windows
scripts\run-windows.bat

# Linux / macOS
bash scripts/run-linux-mac.sh
```

Buka <http://localhost:8080>. Server diikat ke `127.0.0.1`, `ENABLE_SIGNUP=false`,
dan berjalan dengan `WEBUI_AUTH=false` — langsung masuk sebagai satu pengguna lokal.
Tidak ada sandi yang perlu diketik atau disimpan.

> Ingin login? Jalankan dengan `WEBUI_AUTH=true`, buat akun pertama, Pipe tetap dipakai.
> Open WebUI menolak `WEBUI_AUTH=false` bila database sudah punya user.

---

## Cara pakai

Hanya ada satu model: **LocalLearn · Belajar**. Niat dibaca dari pesan, bukan dari
dropdown.

| Yang kamu lakukan | Yang terjadi |
| --- | --- |
| Unggah PDF, kirim tanpa teks | Langsung diringkas (≤ 12 halaman: seluruh dokumen) |
| `rangkum` / `ringkas` | Ringkasan bagian pertama |
| `lanjut` | Lanjut ke halaman berikutnya |
| `kuis` / `latihan` / `active recall` | Mulai latihan |
| Jawab `A` / `B` / `C` / `D` | Dinilai langsung; kunci, alasan, dan halaman sumber muncul |
| "kenapa itu penting?" | Dijawab dari materi yang tadi dibahas |
| Klik chip di atas kolom tulis | Lanjut / Buat kuis / Jelaskan lagi / Cari di internet |

Nomor halaman tetap bisa dipakai kalau mau presisi (`ringkas hlm 9-11`), dan judul
bagian juga (`rangkum day 1-3`). Tidak wajib.

### Contoh sesi

```
kamu : (unggah Modul_Kokurikuler.pdf, tekan kirim)
bot  : # Ringkasan hlm 1–3
       ## Peta Konsep …
       ## Poin Inti …
       ## Daftar Istilah …
       > Ketik lanjut untuk hlm 4–6.

kamu : lanjut
bot  : # Ringkasan hlm 4–6 …

kamu : kuis
bot  : **Soal 1/5** · sumber hlm 4
       Pertanyaan …
       A. …  B. …  C. …  D. …

kamu : C
bot  : ✅ Benar — kuncinya C. …
       > Sumber: hlm 4
```

---

## Sitasi dijamin kode

Aturan keras proyek ini: **model tidak pernah menulis nomor halaman**.

- Teks diekstrak per halaman dengan `pymupdf`, jadi batas halaman tidak hilang
  (tanpa chunking RAG yang mengaburkan asal kutipan).
- Setiap `source_quote` dari model dicocokkan ke teks halaman (`_quote_matches`,
  ambang 0,86). Soal yang kutipannya tidak ada di halaman tersebut **dibuang**,
  bukan ditampilkan dengan sitasi palsu.
- Kunci jawaban harus muncul di dalam kutipan itu; pengecoh harus memakai kata
  yang tidak ada di kutipan.
- Baris `Sumber:` dan label halaman ditempel kode setelah jawaban jadi.
- Halaman kosong / daftar isi / daftar pustaka difilter sebelum dipakai.

Konsekuensinya: kalau model mengarang, pengguna tidak melihatnya sebagai fakta —
soal gagal verifikasi dan dibuang, atau ringkasan tetap menyebut halaman aslinya.

---

## Kalau materinya kurang

Tidak ada pencarian otomatis. Kalau kode menilai materi tidak cukup (banyak halaman
tanpa teks, atau istilah dalam pertanyaan tidak ada di dokumen), muncul tawaran:

> Materi ini kemungkinan belum cukup: pertanyaanmu memakai istilah yang tidak ada di materi ini.
> Kalau mau, ketik **cari di internet dampak ekonomi pendudukan jepang**, atau **ya**.

Kalau topiknya ternyata ada di halaman lain, LocalLearn menunjuk halamannya
alih-alih mengeluh:

> Istilah itu ada di hlm 12, di luar rentang yang tadi dibahas. Ketik **ringkas hlm 12** …

Hasil web selalu diberi label "Jawaban dari internet", disusun hanya dari kutipan
hasil pencarian dengan penanda `[1]`, `[2]`, dan daftar sumbernya ditempel kode.
Offline atau diblokir → pesan jelas, bukan error.

---

## Privasi

- Setelah instalasi, **tidak ada trafik keluar**: model, PDF, dan riwayat ada di mesin.
- Pencarian web hanya berjalan bila kamu memintanya (bisa dimatikan lewat valve).
- Unggahan disimpan di `DATA_DIR/uploads`; cache dan sesi di `~/.locallearn/`.
- Pipe hanya mau membuka PDF di dalam folder unggahan server — permintaan tidak bisa
  menyuruh server membaca dokumen lain di laptop.

---

## Arsitektur

```text
Browser ──> Open WebUI 0.13.5 (localhost:8080)
                │
                └─ Pipe "pdf_study_pipe"  (fungsi Python, tanpa fork)
                     ├─ pymupdf        ekstraksi teks per halaman
                     ├─ filter halaman daftar isi / pustaka / kosong
                     ├─ ringkasan bertahap 3 halaman → gabung
                     ├─ kuis + verifikasi kutipan
                     └─ HTTP ──> Ollama (localhost:11434, qwen3:4b-instruct Q4_K_M)
```

### Struktur repo

```text
locallearn/
├── functions/
│   └── pdf_study_pipe.py      # seluruh logika: ekstraksi, ringkasan, kuis, web
├── scripts/
│   ├── install-windows.bat    # installer Windows
│   ├── install-linux-mac.sh   # installer Linux/macOS
│   ├── run-windows.bat        # server + tema
│   ├── run-linux-mac.sh
│   ├── install_pipe.py        # daftarkan Pipe lewat API + verifikasi
│   ├── install_theme.py       # pasang custom.css / loader.js / font
│   └── apply_theme_when_ready.py
├── themes/
│   ├── locallearn.css         # tema "Belajar Ceria"
│   ├── loader.js              # tema terang default, sapaan, kartu, chip
│   └── fonts/                 # Nunito (SIL OFL) + lisensi
├── spike/                     # harness uji + fixture PDF
├── docs/
└── README.md
```

### Konfigurasi (Valves)

Admin Panel → Functions → LocalLearn → Valves.

| Valve | Default | Arti |
| --- | --- | --- |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Alamat Ollama |
| `MODEL` | `qwen3:4b-instruct-2507-q4_K_M` | Model non-thinking |
| `NUM_CTX` | `8192` | Jendela konteks. 3,9 GB RAM terukur; turunkan ke 4096 di mesin 4–6 GB |
| `CACHE_DIR` | kosong = `~/.locallearn` | Cache ringkasan + sesi |
| `UPLOAD_ROOT` | kosong = `DATA_DIR/uploads` | Satu-satunya folder PDF yang boleh dibaca |
| `SHOW_PROGRESS` | `true` | Catatan progres per langkah |
| `ENABLE_WEB_SEARCH` | `true` | Izinkan "cari di internet" |
| `SEARXNG_URL` | kosong = DuckDuckGo | Instance SearXNG sendiri |
| `MAX_WEB_RESULTS` | `4` | Hasil web yang dipakai |
| `SEARCH_TIMEOUT` | `15` | Detik per permintaan web |
| `DEBUG` | `false` | Tulis jejak ke `~/.locallearn/trace.jsonl` |

---

## Testing

```bash
.venv/Scripts/python.exe spike/run_all.py      # Windows
.venv/bin/python        spike/run_all.py       # Linux/macOS
```

Gerbang rilis: fixtures → pasang Pipe → benchmark → smoke → edge cases → keamanan
→ web search → redirect → konteks → follow-up → offer → sections → tema.
Rilis hanya kalau semuanya lulus; `run_all.py` keluar non-zero bila ada yang gagal.

| Suite | Isi |
| --- | --- |
| `smoke_test.py` | End-to-end lewat API: PDF kosong, `rangkum`, `lanjut`, kuis, cache |
| `test_edge_cases.py` | PDF scan, label romawi, recall, DOCX ditolak, rentang mustahil |
| `test_security.py` | Kontainmen path unggahan, escaping markdown, batas chunk |
| `test_web_search.py` | Pencarian diizinkan/ditolak, hasil kosong, offline |
| `test_ssrf.py` | Alamat privat/redirect tidak diikuti |
| `test_context.py` | Tidak ada prompt melebihi `NUM_CTX` |
| `test_followup.py` | Pertanyaan lanjutan dijawab, bukan diulang |
| `test_offer.py` | Tawaran "materi kurang" tidak salah tuduh |
| `test_sections.py` | `day 1-3` / `bab 2` → halaman yang benar |
| `test_intent.py` | Satu model, niat dari pesan |
| `test_theme.py` | Tema terpasang dan tahan restart |

Uji tidak menyimpan kredensial: di mode tanpa login dipakai akun default server;
bila `WEBUI_AUTH=true`, setel `LOCALLEARN_EMAIL` / `LOCALLEARN_PASSWORD`.

---

## Troubleshooting

**Server mati saat start: `FileNotFoundError: '/tmp\open-webui-...'`**
Open WebUI 0.13.5 hardcode `/tmp`. Skrip `run` sudah menyetel `TMPDIR`; kalau kamu
menjalankan `open-webui serve` manual, set `TMPDIR=%TEMP%` dulu.

**`Error creating function` saat memasang Pipe**
Venv buatan `uv` tidak menyertakan pip, sedangkan frontmatter `requirements:`
dipasang lewat pip. Installer sudah menjalankan `uv pip install pip`. Manual:
`uv pip install --python .venv/Scripts/python.exe pip`.

**Model lambat / mesin nge-lag**
Turunkan `NUM_CTX` (8192 → 4096) atau pakai rentang lebih pendek. Model sendiri
memakai 3,2 GB pada 4096 dan 3,9 GB pada 8192; Open WebUI menambah 0,5–1 GB.

**"Format file tidak didukung. Gunakan PDF."**
Hanya PDF berteks. DOCX/PPTX belum didukung.

**"PDF ini tampaknya hasil scan…"**
Tidak ada layer teks. Jalankan OCR dulu (mis. `ocrmypdf`), lalu unggah hasilnya.

**Model tidak muncul di pemilih**
Admin Panel → Functions: Pipe harus **Active**, lalu refresh halaman.

**`model ... not found` padahal sudah diunduh**
Ollama manual memakai `~/.ollama/models`; app desktop bisa memakai folder lain.
Samakan dengan `set OLLAMA_MODELS=<folder>` sebelum `ollama serve`.

**Tema hilang setelah restart**
Open WebUI menghapus semua berkas di `static/` saat boot lalu menyalin ulang dari
`frontend/static/`. Jalankan `python scripts/install_theme.py` (menulis ke sumber
itu juga), atau pakai skrip `run` yang memasangnya otomatis.

---

## Batasan yang disengaja

- **PDF berteks saja.** OCR, DOCX, PPTX belum ada.
- **Tanpa RAG/embedding.** Teks dibaca per halaman agar batas halaman tetap pasti.
- **Satu pengguna, satu laptop.** Tidak ada multi-user, cloud, atau sinkronisasi.
- **CPU-only.** Tidak ada akselerasi GPU.
- **Heuristik niat.** Kalau pesan ambigu, LocalLearn memilih ringkasan dan
  menyebutkan apa yang dilakukannya — bukan diam-diam salah.

---

## Berkontribusi

1. Jalankan `spike/run_all.py` sampai hijau sebelum mengirim PR.
2. **Aturan keras:** nomor halaman dan kutipan selalu berasal dari kode, tidak
   pernah dari keluaran model. Mode baru wajib memakai `_extract_pages()` dan
   `_quote_matches()`.
3. Soal baru wajib lewat `validate_question()` sebelum ditampilkan.
4. Menambah mode = tambah entri di `Pipe.pipes()`, tangani di `Pipe.pipe()`, tulis
   `_mode_*`, dan tambahkan suite di `spike/`.

### Konvensi commit

Pakai [Conventional Commits](https://www.conventionalcommits.org/):

| Prefiks | Untuk |
| --- | --- |
| `feat:` | kemampuan baru yang terlihat pengguna |
| `fix:` | perbaikan bug |
| `docs:` | README, komentar, dokumentasi |
| `test:` | suite uji, fixture, gerbang rilis |
| `refactor:` | ubah struktur tanpa ubah perilaku |
| `perf:` | kecepatan atau RAM |
| `chore:` | skrip, tema, dependensi, hal kecil |

Contoh: `fix(quiz): tampilkan kunci saat jawaban benar`.

---

## Lisensi & kredit

MIT — lihat [LICENSE](LICENSE).

- [Open WebUI](https://github.com/open-webui/open-webui) 0.13.5 (di-pin, tanpa fork)
- [Ollama](https://ollama.com) + Qwen3 4B Instruct (Apache-2.0)
- Font [Nunito](https://fonts.google.com/specimen/Nunito) — SIL Open Font License,
  disalin di `themes/fonts/OFL.txt`
