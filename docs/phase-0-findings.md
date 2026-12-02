# Phase 0 — hasil pengukuran

Semua angka di bawah diukur di mesin ini (Ryzen 5 7500F, 12 core, 16 GB RAM,
tanpa GPU), dengan `open-webui==0.13.5`, `qwen3:4b-instruct-2507-q4_K_M`
(`num_ctx=4096`, `think=false`), dan Pipe asli di `functions/pdf_study_pipe.py`.

Catatan metodologi: PRD memakai VM 4 core / 8 GB sebagai **batas atas**. Mesin
ini lebih cepat, jadi angka latensi di bawah adalah **batas bawah**, bukan bukti
bahwa target di laptop pelajar tercapai. RAM puncak relatif tidak terpengaruh
kecepatan CPU, jadi angka RAM lebih bisa dipercaya daripada latensi.

---

## Ringkasan: gerbang Go/No-Go

| # | Asumsi PRD | Status | Bukti |
| --- | --- | --- | --- |
| 1 | Pipe dapat mengakses PDF yang diunggah | **GO** | `__files__[0].file.path` menunjuk file nyata; `%PDF-` terbaca; ukuran cocok |
| 2 | Bypass RAG mencegah embedding **dan** teks tidak masuk prompt | **NO-GO apa adanya** | Embedding memang dilewati, tapi seluruh teks dokumen tetap disuntikkan: 78% dari prompt |
| 3 | Satu Pipe bisa menyediakan banyak mode via `pipes()` | **GO** | Dua mode muncul sebagai model terpisah di pemilih |
| 4 | Mekanisme Function stabil | Sebagian | Ada bug Windows hardcode `/tmp` yang mematikan server |
| 5 | Qwen3 4B cukup cepat dan cukup baik untuk bahasa Indonesia | **GO (dengan catatan)** | 100% JSON valid, 100% kutipan cocok, ~9.5 s/soal |
| 6 | Rentang 5–10 halaman selesai dalam waktu wajar | **GO** | Ringkasan 3 halaman ≈ 11–15 s; 10 halaman ≈ 4–5 langkah |
| 7 | RAM puncak ≤ 6.5 GB | **GO** | 3.2 GB untuk model; +0.5–1 GB Open WebUI |
| 8 | Label halaman dan deteksi scan akurat | **GO** | Label romawi terbaca; PDF scan ditolak dengan pesan benar |

---

## 1. Kontrak upload (risiko #1)

`spike/test_owui_upload.py` memasang Pipe perekam, mengunggah `materi.pdf`, lalu
mencatat semua yang diterima Pipe.

Yang diterima Pipe:

```
__files__[0].file.path       = D:\...\data\uploads\<id>_materi.pdf
                          exists = True, size = 11651, magic = "%PDF-"
__files__[0].file.data.content = 3760 karakter (hasil ekstraksi Open WebUI)
__metadata__["user_prompt"]    = "ringkas hlm 1-2"   (bersih, tanpa wrapper)
__chat_id__                    = <uuid chat>
```

Kesimpulan: **arsitektur Open WebUI bisa dipakai.** Tidak perlu rencana cadangan
Streamlit/Gradio.

Catatan penting yang tidak ada di PRD: `file.data.content` adalah **satu blob
tanpa batas halaman** (tidak ada `\f`, tidak ada penanda halaman). Dari 13
halaman, semuanya tergabung jadi 3760 karakter. Artinya sitasi per halaman
**mustahil** dari jalur itu — keputusan PRD untuk re-parse dengan `pymupdf` di
dalam Pipe bukan optimasi, tapi syarat. Halaman hasil `pymupdf`:

```
hlm PDF ke-1  cover           84 char   -> body (tetap dipakai)
hlm PDF ke-2  daftar isi     106 char   -> toc (dibuang)
hlm PDF ke-3..12             ~330 char  -> body
hlm PDF ke-13 daftar pustaka 411 char   -> references (dibuang)
```

Filter FR-05 bekerja: daftar isi dan daftar pustaka tersaring.

## 2. Bypass RAG (risiko #2) — asumsi PRD salah

PRD mengasumsikan `BYPASS_EMBEDDING_AND_RETRIEVAL=true` membuat teks dokumen
tidak disisipkan ke prompt. Terukur: **tidak benar.**

```
total prompt chars           4596
teks dokumen mulai di char   1009
terinjeksi                   3587  (78.0% dari prompt)
ada tag <context>            True
```

Sumbernya `get_sources_from_items()` di `retrieval/utils.py`: dengan bypass aktif,
cabang `item.get('type') == 'file'` masuk ke `if item.get('context') == 'full' or
bypass_embedding_and_retrieval:` dan mengembalikan `file.data.content` **utuh**
sebagai konteks. Jadi bypass mematikan vector search, tapi menggantinya dengan
full-context injection.

Dampak nyata yang ketangkap saat uji: prompt yang diterima Pipe berisi
`"...BAB I PENDAHULUAN .......... 3..."`, dan parser rentang halaman membaca
angka dari situ, menghasilkan `"ringkas hlm 4-6"` → rentang `3–455` → error
"di luar dokumen".

Perbaikan yang dipakai (sudah ada di kode):

```python
# __metadata__["user_prompt"] diambil sebelum Open WebUI membungkus sitasi
prompt = metadata.get("user_prompt") or _strip_injected_context(last_message)
```

`_strip_injected_context()` mengambil teks setelah `</context>` terakhir sebagai
fallback.

**Untuk PRD:** rencana cadangan "Pipe membuang konteks yang disisipkan" naik dari
opsional ke **wajib**. Dan karena konteks itu tetap dihitung terhadap `num_ctx`,
`num_ctx=4096` bisa habis oleh dokumen, bukan oleh materi yang diminta. Ini juga
argumen tambahan untuk menyetel `RAG_FULL_TEXT_THRESHOLD=0` atau
`RAG_FULL_CONTEXT=false` di installer.

## 3. Multi-mode via pipes() (risiko #3) — terverifikasi

```python
def pipes(self):
    return [{"id": "ringkasan", "name": "Ringkasan Bertahap"},
            {"id": "kuis", "name": "Kuis & Active Recall"}]
```

Hasil di `/api/models`:

```
pdf_study_pipe.ringkasan   LocalLearnRingkasan Bertahap
pdf_study_pipe.kuis        LocalLearnKuis & Active Recall
```

Dua catatan yang tidak ada di PRD:

- Open WebUI **menempelkan** nama function ke depan nama sub-model. Jadi
  `name` di `pipes()` jangan diulang dengan nama produk, atau hasilnya
  "LocalLearnLocalLearn · ...".
- `id` sub-model jadi `<function_id>.<id>`, dan function id **harus** identifier
  Python valid (huruf kecil). Ini batasan keras saat memilih id.

Konsekuensi: `presets/*.json` di PRD **tidak diperlukan**. Risiko #3 sudah
selesai, jadi preset JSON (yang jadi rencana cadangan bila `pipes()` gagal) bisa
dibuang dari lingkup MVP.

## 4. Instalasi (risiko #4, FR-01/02)

Dua kegagalan nyata, keduanya reproducible:

**(a) Hardcode `/tmp` mematikan server di Windows.**

```
File "open_webui/utils/machines/managed.py", line 48, in <module>
    RUN_DIR = Path(tempfile.mkdtemp(prefix='open-webui-', dir='/tmp'))
FileNotFoundError: [WinError 3] The system cannot find the path specified: '/tmp\\open-webui-m0s3250m'
```

Terjadi saat **import**, bukan saat fitur machines dipakai. Jadi Open WebUI
0.13.5 tidak bisa start sama sekali di Windows native. Workaround:
`set TMPDIR=%TEMP%` sebelum `serve`. Sudah ditangani `scripts/run-windows.bat`.

**(b) Venv dari `uv` tidak punya pip, dan `requirements:` di frontmatter
mematikan function creation.**

`install_frontmatter_requirements()` memanggil `[sys.executable, '-m', 'pip', 'install', ...]`.
Venv `uv` tidak menyertakan pip → exception → `create_new_function` balas 400
`Error creating function`. Perbaikan: `uv pip install pip` saat instalasi
(sudah ada di installer).

Implikasi untuk PRD: FR-01 perlu menyebut **pip harus ada di venv**, dan
FR-04's `pymupdf` sebaiknya dipasang oleh installer (bukan hanya lewat
`requirements:`), karena `OFFLINE_MODE` juga melewati instalasi requirements —
di mesin tanpa internet, Pipe akan gagal import `pymupdf`.

## 5. Kualitas model (risiko #5)

`spike/benchmark_pdf.py`, 5 halaman materi biologi berbahasa Indonesia:

| Metrik | Target PRD | Hasil |
| --- | --- | --- |
| JSON valid | ≥ 90% | **100%** (5/5) |
| `source_quote` cocok | ≥ 90% | **100%** (5/5) |
| Kunci muncul di kutipan | ≥ 90% | **100%** (5/5) |
| Distraktor tidak menyalin kutipan | ≥ 90% | **100%** (5/5) |
| Soal diterima pengguna | — | **100%** (5/5) |

Latensi (CPU, `num_ctx=4096`, diukur ulang 3× berturut-turut):

| Operasi | Waktu |
| --- | --- |
| Panggilan pertama setelah model di-unload | 7.5 s (termasuk ~4–5 s load model) |
| Satu soal pilihan ganda (model panas) | 2.5–3.1 s (median 2.6 s) |
| Satu langkah ringkasan (3 hlm) | 3.7–4.7 s |
| Ringkasan 3 halaman via API | 13 s (panggilan pertama) |
| Ringkasan sama, dari cache | 0.1 s |
| Throughput generasi | 65.9 tok/s, stabil di semua panggilan |

Angka latensi per-soal sempat terukur 9.5 s di run paling awal. Itu **bukan**
angka yang bisa dikutip: run itu berjalan sambil Open WebUI ikut memakai CPU,
sehingga core-nya berebut. Angka yang dipakai adalah 2.6 s (tiga run berturut
setelah mesin tenang). Pelajaran untuk Fase 0 di PRD: ukur latensi dengan
aplikasi lain diam, atau angkanya akan 3–4× terlalu tinggi.

**Cacat validasi yang ditemukan dan diperbaiki.** Aturan PRD "teks distraktor
tidak muncul di kutipan" kalau diimplementasikan sebagai "semua token distraktor
ada di kutipan" menghasilkan **false positive 60%** (3 dari 5 soal ditolak
padahal benar). Contoh nyata:

```
Soal: "Di mana reaksi terang terjadi?"
Kunci: "Di membran tilakoid"
Pengecoh: "Di stroma"
Kutipan: "Reaksi terang terjadi di membran tilakoid, sedangkan siklus
          Calvin berlangsung di stroma."
```

"Di stroma" adalah pengecoh yang **sah** — kutipannya justru menegaskan tempat
lain. Aturan diperbaiki menjadi: hanya tolak bila distraktor menyalin **frasa**
(≥3 kata berurutan) dari kutipan. Setelah perbaikan: 5/5 diterima.

Ini bug di **validator**, bukan di model — dan menunjukkan bahwa acceptance
criteria FR-09 perlu ditulis lebih tepat di PRD.

## 6. RAM (risiko #7)

Diukur dengan `psutil` menelusuri pohon proses dari listener port 11434:

```
ollama.exe          31.7 MB    <- hanya launcher
llama-server.exe  3278.7 MB    <- bobot model sebenarnya
puncak (sampled)  2907-3679 MB
```

Puncak bervariasi 2.9–3.7 GB antar run (alokasi KV cache mengikuti panjang
prompt yang diproses). Angka 2.9 GB adalah kondisi ringan, 3.7 GB kondisi paling
berat yang terukur.

Jebakan pengukuran: `Get-Process ollama*` melaporkan ~65 MB dan **menyesatkan**,
karena bobot model hidup di proses anak `llama-server.exe`. Siapa pun yang
mengukur RAM seperti itu akan salah kesimpulan 50×.

Ramalan total saat inferensi: ~3.0–3.7 GB (model) + 0.5–1 GB (Open WebUI) ≈
**3.5–4.7 GB**, di bawah target 6.5 GB dengan margin ~1.8 GB. Angka ini perlu
diulang di mesin 8 GB untuk memastikan, tapi tidak ada tanda akan melewati batas.

## 7. Temuan yang mengubah PRD

Temuan di luar daftar risiko, ketemu saat menjalankan Pipe sungguhan:

**(a) Open WebUI memanggil Pipe untuk tugas internalnya sendiri.**
`__task__` berisi `query_generation`, `title_generation`, `tags_generation`,
`follow_up_generation`, dan sejenisnya. Tanpa penjagaan, setiap pesan pengguna
memicu **dua kali kerja penuh**: sekali untuk `query_generation` (prompt-nya
berisi instruksi bahasa Inggris), sekali untuk permintaan asli. Prompt tugas itu
juga mengandung teks seperti "1-3 broad queries" yang **ter-parse sebagai rentang
halaman** dan merusak state sesi.

Perbaikan (wajib): balas kosong bila `__task__` terisi.

```python
task = metadata.get("task") or __task__
if task:
    return ""
```

**Untuk PRD:** tambahkan FR — "Pipe mengabaikan panggilan tugas internal Open
WebUI". Tanpa ini, biaya LLM dua kali lipat dan sesi kuis rusak.

**(b) `__chat_id__` kosong pada panggilan API biasa.**
Fallback ke satu bucket `"anonymous"` membuat dua PDF berbeda berbagi satu state
sesi, sehingga rentang halaman PDF pertama bocor ke PDF kedua. Perbaikan: fallback
per-hash dokumen.

**(c) `PDFError` yang lolos jadi traceback, bukan pesan.** Open WebUI mengubah
exception yang keluar dari `pipe()` menjadi error generik. Semua pesan
pengguna harus ditangkap dan dikembalikan sebagai string.

## 8. Yang belum diukur

- **20 dokumen uji.** Benchmark memakai 1 dokumen, 5 soal. Frasa "akurasi ≥ 90%
  pada 20 dokumen" belum bisa diklaim; yang bisa diklaim adalah mekanismenya
  jalan dan angka awalnya menggembirakan. Ukuran sampel untuk akurasi kunci
  (audit manual) belum ditetapkan.
- **Gemma 3 4B.** Belum diunduh/diuji sebagai pembanding.
- **Mesin 8 GB asli.** Semua angka dari mesin 16 GB.
- **Latensi `num_ctx` lebih besar.** 4096 sudah cukup untuk halaman tunggal,
  tapi ringkasan 10 halaman yang menggabungkan 4–5 hasil parsial bisa mendekati
  batas. Perlu diukur apakah `num_ctx=4096` cukup untuk langkah merge.

## 9. Rekomendasi untuk PRD v3

1. Risiko #1 dan #3 → tandai **selesai**, bukan lagi gerbang yang memblokir.
   Fase 0 menyusut ke pengukuran model + RAM di 8 GB.
2. Risiko #2 → ubah asumsinya. Bypass RAG **tidak** mencegah injeksi teks;
   "buang konteks" naik jadi kebutuhan MVP, dan installer sebaiknya menyetel
   `RAG_FULL_TEXT_THRESHOLD=0`.
3. Tambah FR: abaikan `__task__`.
4. Tambah FR: `pip` wajib ada di venv; `pymupdf` dipasang installer, bukan
   hanya via `requirements:` (karena `OFFLINE_MODE` melewatinya).
5. Tulis ulang FR-09: distraktor dinilai dari **frasa** yang disalin, bukan
   kehadiran token. Cantumkan contoh "Di stroma" sebagai kasus yang harus lolos.
6. Buang `presets/` dari struktur repo; `pipes()` sudah terbukti.
7. NFR-04: catat bug `/tmp` sebagai syarat kerja di Windows (butuh `TMPDIR`),
   dan tambahkan smoke test yang benar-benar start server di Windows.
8. G-1: tetapkan ukuran sampel audit manual dan pembagian per bahasa sebelum
   mengklaim 90%.


## Pembaruan: `num_ctx` 8192 (Feb 2026)

Nilai awal 4096 diukur lagi dan terlalu kecil untuk materi nyata: tiga halaman
buku padat menghasilkan prompt ~5800 token, sehingga Ollama menolak dengan 400
(`request exceeds the available context size`). Nilai awal dinaikkan ke **8192**.

Biaya RAM terukur (hardware-independent — bobot dan KV sama di mesin mana pun):

| `num_ctx` | RSS model + Ollama |
| --- | --- |
| 4096 | 3,2 GB |
| 8192 | 3,9 GB |
| 12288 | 4,5 GB |
| 16384 | 5,1 GB |

Jadi ~175 MB per 1024 token. Pada 8192, anggaran target (Ollama + Open WebUI +
model ≤ 6,5 GB) masih terpenuhi: 3,9 GB model + ~0,6–0,9 GB Open WebUI +
~0,3 GB OS ≈ 4,8–5,1 GB puncak.

Pengaman tambahan: setiap prompt dihitung terhadap `num_ctx` (sistem + template +
dokumen + jatah jawaban). Kalau satu halaman tetap lebih besar dari jendela, teks
dipotong di batas kalimat dan ringkasannya menyebut halaman mana yang dipotong.
