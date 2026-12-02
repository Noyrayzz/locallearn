# LocalLearn

Asisten belajar offline untuk laptop 8 GB tanpa GPU. Ubah PDF materi jadi
ringkasan per bab dan kuis latihan, dengan nomor halaman dan kutipan yang
ditempel oleh kode — bukan dikarang model.

Berjalan di atas [Ollama](https://ollama.com) dan [Open WebUI](https://openwebui.com),
tanpa fork. 100% offline setelah instalasi.

---

## Prasyarat

| Komponen | Kebutuhan |
| --- | --- |
| OS | Windows 10/11, Ubuntu 22.04+, macOS 13+ |
| RAM | 8 GB (6.5 GB dipakai saat inferensi) |
| Disk | ~7 GB (model 2.5 GB + Open WebUI + PyTorch CPU) |
| GPU | Tidak perlu. CPU-only. |
| Internet | Hanya saat instalasi (unduh model + paket) |
| Python | 3.12 — dipasang otomatis oleh `uv` |

---

## Instalasi

### Windows

```bat
git clone <repo> locallearn
cd locallearn
scripts\install-windows.bat
```

### Linux / macOS

```bash
git clone <repo> locallearn
cd locallearn
bash scripts/install-linux-mac.sh
```

Keduanya melakukan hal yang sama: pasang Ollama, unduh Qwen3 4B, buat venv
Python 3.12, pasang PyTorch CPU-only, pasang Open WebUI versi yang di-pin,
lalu daftarkan Pipe-nya. Waktu: 30–60 menit, kebanyakan untuk unduh model.

Setelah selesai:

```bash
# Windows
scripts\run-windows.bat
# Linux / macOS
bash scripts/run-linux-mac.sh
```

Buka <http://localhost:8080>. **Tidak ada login dan tidak ada sandi** — server
jalan dengan `WEBUI_AUTH=false`, jadi UI langsung masuk ke chat sebagai satu
pengguna lokal (`User`).

Skrip `run` juga menyetel `ENABLE_SIGNUP=false` dan mengikat server ke
`127.0.0.1`, supaya hanya mesin ini yang bisa membukanya. LocalLearn memang
untuk satu pengguna: tanpa login, siapa pun yang bisa menjangkau port 8080
memegang kendali penuh.

Dua hal yang perlu kamu tahu soal mode ini:

- Open WebUI menolak `WEBUI_AUTH=false` kalau database-nya **sudah punya user**.
  Instalasi baru langsung jalan begini; kalau kamu punya instalasi lama yang
  memakai sandi, hapus folder data (`~/.locallearn/…`, `DATA_DIR`) untuk pindah
  ke mode tanpa login — chat lama ikut terhapus.
- Kalau kamu ingin login kembali, jalankan dengan `WEBUI_AUTH=true` lalu buat
  akun pertama; Pipe yang sudah terpasang tetap dipakai.

---

## Windows: native atau WSL?

**Pakai native** (`install-windows.bat`). Itu jalur utama dan yang diuji.

Alasannya bukan selera, tapi RAM — dan RAM adalah batasan produk ini:

| | Native | WSL2 |
| --- | --- | --- |
| Windows sendiri | ~2,5–3 GB | ~2,5–3 GB |
| Kernel/VM tambahan | — | VM Linux penuh + page cache sendiri |
| Aplikasi (WebUI + Ollama + model) | ~3,3–4 GB | sama, tapi di dalam VM |
| Sisa untuk browser/tugas lain | ~1,5–2 GB | ~0,5–1 GB |

WSL2 default memakai 50% RAM host sebagai plafon dan **tidak segera
mengembalikannya** ke Windows (`autoMemoryReclaim` membantu, tapi malas). Di
laptop 8 GB hasilnya: Windows + VM saling dorong ke swap, dan laptop pelajar
justru lebih lambat daripada native. Contoh nyata dari mesin pengembangan
(15,7 GB): `~/.wslconfig` di sana berisi `memory=10GB` — angka itu akan
mematikan laptop 8 GB.

Kalau kamu tetap mau WSL (misalnya sudah hidup di dalamnya), setel dulu:

```ini
# %USERPROFILE%\.wslconfig
[wsl2]
memory=4GB
swap=2GB
processors=4

[experimental]
autoMemoryReclaim=gradual
```

lalu `wsl --shutdown`, baru jalankan `bash scripts/install-linux-mac.sh` di
dalam distro. Skrip Linux-nya POSIX murni (tidak ada bagian khusus Windows),
jadi jalan apa adanya.

Yang perlu kamu tahu kalau memilih WSL: server harus diakses dari browser
Windows lewat `http://localhost:8080` (WSL2 meneruskan localhost), dan folder
data sebaiknya di dalam filesystem Linux (`~/.locallearn`), bukan di `/mnt/c`,
karena akses `/mnt/c` lambat dan mengubah izin file.

---

## Penggunaan

1. Pilih model **LocalLearn · Ringkasan Bertahap** atau **LocalLearn · Kuis &
   Active Recall** di pemilih model.
2. Unggah PDF berteks (bukan hasil scan).
3. Kirim pesan berisi rentang halaman.

### Ringkasan Bertahap

```
ringkas hlm 4-15
```

Menghasilkan tiga bagian: **Peta Konsep**, **Poin Inti**, **Daftar Istilah**.
Halaman diringkas per 3 halaman lalu digabung, dengan progres per langkah.
Hasilnya di-cache — permintaan yang sama tidak memanggil model lagi.

### Kuis & Active Recall

```
buat soal hlm 4-8
```

Maksimal 5 soal, satu per satu, satu soal per halaman bersih. Jawab dengan
`A` / `B` / `C` / `D`. Kunci, penjelasan, kutipan, dan halaman sumber
ditampilkan setelah menjawab.

Untuk Active Recall, tulis `recall hlm 4-6`. Soal tanpa pilihan ganda; setelah
kamu menjawab, ketik `jawaban referensi` untuk melihat jawaban acuan dan
kutipannya, lalu nilai sendiri. Model tidak pernah menilai jawabanmu.

### Perintah lain

| Perintah | Arti |
| --- | --- |
| `lanjut` | Soal berikutnya |
| `jawaban referensi` | Tampilkan acuan (mode recall) |
| `ringkas hlm i-iii` | Rentang memakai label romawi juga bisa |

---

## Kalau materinya kurang

LocalLearn tidak searching sendiri. Setelah ringkasan, kalau kode melihat materinya
tidak cukup — halaman banyak yang kosong/scan, atau pertanyaanmu memakai istilah yang
tidak ada di dokumen — dia menawarkan:

> Materi ini kemungkinan belum cukup: pertanyaanmu memakai istilah yang tidak ada di
> materi ini.
> Kalau mau, ketik **cari di internet dampak ekonomi pendudukan jepang** atau cuma
> **ya**, dan aku cari di luar materi ini.

Kalau kamu setuju, hasil web muncul dengan label jelas:

- judulnya **"Jawaban dari internet"**, dengan catatan bahwa nomor halaman PDF tidak
  berlaku di situ;
- jawaban disusun **hanya** dari kutipan hasil pencarian, dengan penanda `[1]`, `[2]`;
- daftar sumbernya ditempel oleh kode (judul + URL asli), bukan dikarang model;
- offline atau diblokir → pesan jelas, bukan error.

Kamu juga bisa langsung minta tanpa menunggu tawaran: `cari di internet <pertanyaan>`
— bahkan tanpa mengunggah PDF.

Valve yang mengatur: `ENABLE_WEB_SEARCH` (default nyala), `SEARXNG_URL` (kosong =
DuckDuckGo), `MAX_WEB_RESULTS` (4), `SEARCH_TIMEOUT` (15 detik).

---

## Batasan yang disengaja

- **PDF saja.** DOCX/PPTX dan OCR belum ada; PDF hasil scan ditolak dengan pesan jelas.
- **Tanpa RAG.** Teks diekstrak per halaman dengan `pymupdf` supaya batas halaman
  tidak hilang. Embedding dinonaktifkan.
- **Satu pengguna.** Tidak ada riwayat antar-sesi, multi-user, atau cloud.
- **Tanpa GPU.** Model digerakkan di CPU.
- **Hanya PDF di folder unggahan.** Pipe menolak path di luar `DATA_DIR/uploads`
  (atau `UPLOAD_DIR`/valve `UPLOAD_ROOT`), supaya permintaan tidak bisa menyuruh
  server membaca dokumen lain di laptop.

---

## Testing

`spike/run_all.py` adalah gerbang rilis. Skripnya tidak pernah mendaftarkan akun
dan tidak menyimpan kredensial di repo: di mode tanpa login ia memakai akun
default server, dan kalau kamu menjalankan `WEBUI_AUTH=true` setel
`LOCALLEARN_EMAIL`/`LOCALLEARN_PASSWORD` ke akun yang sudah ada.

```bash
python spike/run_all.py
```

Isi suite: `benchmark_pdf.py` (kualitas soal), `smoke_test.py` (end-to-end lewat
API), `test_edge_cases.py` (scan, label romawi, recall), `test_security.py`
(kontainmen path unggahan, escaping markdown, batas jumlah chunk ringkasan).

---

## Troubleshooting

**Server mati saat start dengan `FileNotFoundError: '/tmp\\open-webui-...'`.**
Open WebUI 0.13.5 hardcode `/tmp` di `utils/machines/managed.py`, yang tidak ada
di Windows. Skrip `run` sudah menangani ini dengan menyetel `TMPDIR`. Kalau kamu
menjalankan `open-webui serve` manual, set dulu:

```bat
set TMPDIR=%TEMP%
```

**Pipe gagal dipasang: `Error creating function`.**
Frontmatter `requirements:` dipasang lewat `python -m pip`. Venv yang dibuat `uv`
tidak menyertakan pip, jadi langkah itu gagal dan function ditolak. Perbaikannya
sudah ada di installer (`uv pip install pip`). Kalau manual:

```bash
uv pip install --python .venv/Scripts/python.exe pip
```

**Model lambat atau mesin nge-lag.**
Turunkan `NUM_CTX` di Admin Panel > Functions > LocalLearn > Valves (8192 → 4096),
atau pakai rentang halaman yang lebih pendek. RAM puncak terukur ~3.2 GB untuk
model saja; Open WebUI menambah ~0.5–1 GB.

**"Format file tidak didukung. Gunakan PDF."**
File yang diunggah bukan PDF. Hanya PDF berteks yang didukung.

**"PDF ini tampaknya hasil scan..."**
Tidak ada layer teks. Jalankan OCR dulu (mis. `ocrmypdf`), lalu unggah hasilnya.

**Model tidak muncul di pemilih.**
Cek Admin Panel > Functions: Pipe harus **Active**. Lalu refresh halaman.

**`model ... not found` padahal modelnya sudah pernah diunduh.**
Ollama yang dijalankan manual memakai `~/.ollama/models`, sedangkan app desktop
bisa memakai folder lain (di mesin ini `D:\llm`). Setel dulu:

```bat
set OLLAMA_MODELS=D:\llm
ollama serve
```

**"File PDF harus berasal dari berkas yang kamu unggah ke sini."**
Pipe hanya mau membuka PDF di dalam direktori unggahan server. Kalau kamu
menjalankan Open WebUI dengan `DATA_DIR`/`UPLOAD_DIR` non-standar, setel juga
salah satu variabel itu untuk proses server (atau valve `LOCALLEARN_UPLOAD_ROOT`),
lalu kirim ulang pesannya.

---

## Berkontribusi

Struktur repo:

```text
locallearn/
├── functions/
│   └── pdf_study_pipe.py     # seluruh logika: ekstraksi, filter, ringkasan, kuis
├── scripts/
│   ├── install-windows.bat
│   ├── install-linux-mac.sh
│   ├── run-windows.bat
│   ├── run-linux-mac.sh
│   └── install_pipe.py       # daftarkan Pipe ke Open WebUI + verifikasi
├── spike/
│   ├── make_fixtures.py      # PDF uji (berteks, scan, label romawi)
│   ├── benchmark_pdf.py      # ukur kualitas + latensi + RAM
│   ├── smoke_test.py         # uji end-to-end di server hidup
│   ├── test_edge_cases.py    # scan, label romawi, recall
│   ├── test_owui_upload.py   # probe kontrak upload Open WebUI
│   └── run_all.py            # gerbang rilis
└── README.md
```

### Menambah mode baru

1. Tambahkan entri di `Pipe.pipes()`:
   ```python
   {"id": "istilah", "name": "Kartu Istilah"}
   ```
2. Tangani `mode` di `Pipe.pipe()`:
   ```python
   if mode == "istilah":
       return await self._mode_glossary(prompt, pages, file_hash, chat_id, client)
   ```
3. Tulis `_mode_glossary`. **Aturan keras:** nomor halaman dan kutipan selalu
   berasal dari `_extract_pages()`, tidak pernah dari output model. Kalau butuh
   validasi teks, pakai `_quote_matches()`.
4. Kalau mode menghasilkan soal, lewatkan `validate_question()` sebelum
   ditampilkan.

### Menjalankan uji

```bash
.venv/Scripts/python.exe spike/run_all.py     # semua
.venv/Scripts/python.exe spike/benchmark_pdf.py
```

`run_all.py` adalah gerbang rilis (FR-14): fixtures → pasang Pipe → benchmark →
smoke test → edge cases. Rilis hanya kalau semuanya lulus.

---

## Lisensi

MIT.

## Tampilan (tema Belajar Ceria)

Antarmuka dibuat ramah untuk pelajar dan orang tua: terang, hangat, membulat,
huruf lebih besar, dan empat kartu kegiatan di layar awal.

- **Tanpa fork.** Dipasang lewat dua hook resmi Open WebUI yang memang kosong:
  `static/custom.css` dan `static/loader.js` (keduanya dimuat `frontend/index.html`).
- `themes/locallearn.css` — palet hangat, komposer membulat, pil mode berwarna,
  kontras teks sekunder dinaikkan, target sentuh lebih besar.
- `themes/loader.js` — menjaga tema terang sebagai default (pilihan gelap
  pengguna tetap dihormati), sapaan dan placeholder berbahasa Indonesia, serta
  kartu mulai-cepat yang mengisi prompt saat diklik. Kartu hilang di dalam chat.
- `themes/fonts/` — Nunito (SIL OFL, lisensi ikut disalin) dibundle lokal,
  jadi tampilan tidak mengambil apa pun dari internet.

```bash
python scripts/install_theme.py      # pasang / perbarui tema, idempoten
python scripts/apply_branding.py     # kartu saran bawaan untuk akun tanpa riwayat
python spike/test_theme.py           # 9 pemeriksaan berkas tema
```

Kedua skrip `run` memanggil `install_theme.py` otomatis. Setelah memasang,
muat ulang halaman dengan Ctrl+Shift+R. Contoh hasil: `docs/theme-home.png`.

## Percakapan lanjutan (follow-up)

Setelah ringkasan atau kuis, kamu bisa langsung bertanya tanpa mengunggah PDF lagi
— misalnya "kenapa itu penting?" atau "jelaskan bagian itu lebih detail". Aturannya:

- Pertanyaan dijawab dari **halaman yang tadi dipelajari** (rentang yang sama) plus
  ringkasan/soal sebelumnya, dan baris `Sumber:` tetap ditempel kode.
- Kalau menulis rentang baru ("ringkas hlm 5-7"), itu tetap ringkasan baru.
- Di mode Kuis, menjawab "A" tetap jawaban kuis; pertanyaan seperti "kenapa nomor 3 B?"
  dijawab dari soal yang sedang berjalan.
- PDF dan rentangnya diingat per percakapan di `~/.locallearn/sessions/`. Kalau file
  unggahannya dihapus, pesan berikutnya minta unggah ulang.

## Menyebut judul, bukan halaman

Kalau modulnya memakai judul bagian ("DAY 1 — DISCOVER", "BAB 3"), kamu tidak
perlu mencari nomor halamannya:

- `rangkum day 1-3` → memakai halaman yang memuat judul Day 1 sampai Day 3,
  dan menyebutkan rentang yang dipilih di jawabannya.
- `ringkas bab 2`, `kuis day 1-4` juga berlaku.
- Nomor halaman tetap didahulukan: `ringkas hlm 9-11` selalu berarti halaman itu.
- Kalau dokumen tidak memakai penomoran tersebut, sistem kembali ke perilaku
  biasa (rentang default), bukan menebak.

## Cara pakai (tanpa hafal perintah)

Cuma ada satu model: **LocalLearn · Belajar**. Niatnya dibaca dari pesan.

| Yang kamu lakukan | Yang terjadi |
| --- | --- |
| Unggah PDF lalu kirim kosong | Langsung diringkas (dokumen ≤ 12 halaman diringkas utuh) |
| Ketik `rangkum` / `ringkas` | Ringkasan bagian pertama |
| Ketik `lanjut` | Lanjut ke halaman berikutnya |
| Ketik `kuis` / `latihan` / `active recall` | Mulai latihan pilihan ganda |
| Jawab `A` / `B` / `C` / `D` | Dinilai langsung, kunci + halaman sumber ditampilkan |
| Tanya bebas ("kenapa itu penting?") | Dijawab dari materi yang tadi dibahas |
| Klik chip di atas kolom tulis | Lanjut / Buat kuis / Jelaskan lagi / Cari di internet |

Nomor halaman tetap bisa dipakai kalau mau presisi (`ringkas hlm 9-11`), dan
judul bagian juga (`rangkum day 1-3`). Tidak wajib.
