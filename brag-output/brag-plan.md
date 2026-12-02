# Brag Plan: LocalLearn

## What is this app?
LocalLearn adalah asisten belajar **100% offline** untuk laptop 8 GB tanpa GPU (berbasis Ollama + Qwen3 4B + Open WebUI) yang merangkum PDF dan membuat kuis dengan **nomor halaman dan kutipan yang ditempel oleh kode, bukan dikarang model**.

## The angle
Di saat alat AI lain butuh internet, GPU, atau sering mengarang sitasi, LocalLearn membuktikan sebaliknya: jalan lokal di `127.0.0.1` dengan RAM ~4,8 GB, antarmuka "Belajar Ceria" yang ramah pelajar/orang tua, dan aturan keras bahwa model tidak pernah menulis nomor halaman sendiri.

## Hook (first 2-3 seconds)
Klaim teknis paling mencolok langsung di awal: **"Laptop 8 GB. Tanpa GPU. 100% Offline."** — tampil di atas kanvas kertas hangat `#fbf4ea` dengan tiga lencana spesifikasi nyata (`~4,8 GB RAM`, `Qwen3 4B`, `127.0.0.1`).

## Key moments (the middle)
- Layar awal tema **"Belajar Ceria"** (`Halo! Selamat datang di LocalLearn 👋`) dengan 4 kartu kegiatan (`Ringkas materi`, `Latihan kuis`, `Active recall`, `Kurang lengkap?`) dan simulasi unggah `Modul_Kokurikuler.pdf`.
- Hasil ringkasan bertahap (`# Ringkasan hlm 1–3`: Peta Konsep, Poin Inti, Daftar Istilah) dengan highlight utama: **"Sitasi ditempel oleh kode, bukan dikarang model"** (`> Sumber: hlm 1–3`).
- Simulasi kuis pilihan ganda (`Soal 1/5 · sumber hlm 4`), klik opsi `C` → umpan balik instan `✅ Benar — kuncinya C.` dengan sumber halaman terverifikasi.

## Outro / punchline
**LocalLearn** — *"Teman belajar dari PDF kamu. Semuanya di laptop sendiri."* disertai stack `Ollama · Qwen3 4B · Open WebUI`.

## User flow worth showing
1. **Entry:** Unggah `Modul_Kokurikuler.pdf` di layar sambutan LocalLearn lalu klik kirim.
2. **Key action:** Sistem meringkas per 3 halaman (`Ringkasan hlm 1–3`) dan menempelkan kutipan terverifikasi kode (`_quote_matches`, ambang 0,86).
3. **Result:** Pengguna mengerjakan `kuis` (`Soal 1/5 · sumber hlm 4`), memilih jawaban `C`, dan langsung mendapat kunci + alasan + `> Sumber: hlm 4`.

## Tone
- Preset: `app-store`
- Creative direction: hangat, ramah pelajar, dan jujur soal hal teknis
- Interpretation: ritme bersih dan terstruktur seperti demo produk yang meyakinkan, tipografi membulat (`Nunito`), transisi halus, tanpa hiperbola SaaS generik.

## Format: landscape — 1920x1080 (30fps)
## Duration: 20s

## Visual identity (from the project)
- Background: `#fbf4ea` (`--ll-paper`) dengan radial glow lembut `#e2f3ee` (mint) dan `#f0eafa` (lilac)
- Surface: `#ffffff` (`--ll-surface`), border `#ecdfcd` (`--ll-line`)
- Accent: `#14776a` (`--ll-brand`), `#0e5a50` (`--ll-brand-deep`), `#d9822b` (`--ll-accent`), kartu pastel `#e2f3ee` / `#fdf0dd` / `#f0eafa` / `#e9f1fc`
- Text: `#322e3d` (`--ll-ink`), `#6c6478` (`--ll-muted`)
- Display font: `LocalLearn Sans` (`Nunito`, bundled dari `themes/fonts/nunito.woff2`)
- Body font: `LocalLearn Sans` (`Nunito`)
- Strongest visual element: layar sambutan "Belajar Ceria" (sapaan ramah, composer bar membulat dengan tombol kirim hijau `#14776a`, dan 4 kartu kegiatan pastel) + kartu ringkasan/kuis dengan badge `> Sumber: hlm ...`.

## Share copy (draft)
Bikin asisten belajar PDF 100% offline untuk laptop 8 GB tanpa GPU: LocalLearn merangkum materi dan bikin kuis dengan nomor halaman yang ditempel kode, bukan dikarang model.

## Audio direction
- Role: warm bed
- Music: `happy-beats-business-moves-vol-1-by-ende-dot-app.mp3`
- Music treatment: mulai di 0s pada volume `0.32`, fade-in singkat 0.4s, tahan stabil di seluruh demo, fade-out halus di 19.0s–20.0s agar logo outro mendarat bersih.
- Music cue guidance: preset `happy-beats-business-moves-vol-1-by-ende-dot-app.music-cues.md` terbaca (tempo 120.19 BPM). Strong cues target: `17.02s` (outro logo reveal), `20.02s` (akhir video). Beat-grid window: `4.53s`–`6.52s` (kartu kegiatan muncul bertahap setiap ~1.0s / selang 2 beat agar tetap mudah dibaca).
- Audio-reactive treatment: subtle; gunakan energi RMS/bass musik untuk membuat glow latar `#e2f3ee` / `#f0eafa` dan bayangan kartu UI bernapas halus. Tanpa waveform atau equalizer.
- SFX posture: moderate; motion-matched, low/medium high-frequency risk.
- Audio-coupled moments:
  - Lencana spesifikasi di Scene 1 (soft drop)
  - Unggah PDF & klik tombol kirim di Scene 2 (click)
  - 4 kartu kegiatan muncul bertahap (soft card/drop)
  - Jawaban kuis `C` dipilih & hasil `✅ Benar` di Scene 4 (click + bell sukses)
  - Logo outro di Scene 5 (soft reveal / bell hangat)
- Restraint rule: jangan menumpuk SFX di setiap teks kecil; utamakan keterbacaan dan kejernihan UI.

## Storyboard

### Scene 1 — Hook — 3.5s (0.0s–3.5s)
Latar kertas hangat `#fbf4ea` dengan ambient glow mint & lilac. Teks utama masuk tegas: **"Laptop 8 GB. Tanpa GPU. 100% Offline."** Sub-judul: *"Asisten belajar PDF yang berjalan penuh di laptop sendiri."* Tiga pill spec muncul rapi: `RAM ~4,8 GB`, `Qwen3 4B`, `127.0.0.1`.
Sequential/interaction: yes — 3 pill spec muncul berurutan setelah headline stabil.
Audio intent: pembuka yang hangat dan meyakinkan.
Audio-coupled idea: soft drop saat pill spec mendarat.
Music: upbeat warm bed (`vol-1`) mulai di 0.0s.
Transition mood: clean slide → Scene 2

### Scene 2 — Layar Awal & Unggah PDF — 4.0s (3.5s–7.5s)
Rekreasi antarmuka asli "Belajar Ceria": judul **"Halo! Selamat datang di LocalLearn 👋"**, subjudul *"Teman belajar dari PDF kamu. Ringkas, bikin kuis, dan latihan ingatan — semuanya di laptop sendiri."*, composer bar membulat dengan tombol `+` dan tombol kirim `#14776a`, serta 4 kartu kegiatan (`Ringkas materi`, `Latihan kuis`, `Active recall`, `Kurang lengkap?`).
Sequential/interaction: yes — kursor menjatuhkan chip `Modul_Kokurikuler.pdf` ke composer lalu mengklik tombol kirim `#14776a`.
Audio intent: terasa seperti aplikasi nyata yang responsif.
Audio-coupled idea: simulated tap/click saat file masuk dan tombol kirim diklik.
Transition mood: clean wipe → Scene 3

### Scene 3 — Ringkasan & Sitasi Dijamin Kode — 5.0s (7.5s–12.5s)
Tampilan hasil chat LocalLearn: `# Ringkasan hlm 1–3` dengan tiga blok rapi (**Peta Konsep**, **Poin Inti**, **Daftar Istilah**) dan callout utama di samping/bawah: **"Sitasi ditempel oleh kode, bukan dikarang model."** Badge verifikasi: `pymupdf · verifikasi kutipan 0,86` dan kutipan `> Sumber: hlm 1–3`.
Sequential/interaction: yes — blok ringkasan muncul berurutan lalu badge `> Sumber: hlm 1–3` mengunci dengan sorotan hijau `#14776a`.
Audio intent: rasa percaya dan presisi teknis.
Audio-coupled idea: soft drop saat blok ringkasan tampil, aksen hangat saat badge sumber terkunci.
Transition mood: clean slide → Scene 4

### Scene 4 — Kuis & Verifikasi Jawaban — 4.0s (12.5s–16.5s)
Kartu kuis interaktif dari contoh sesi: **`Soal 1/5 · sumber hlm 4`**, empat pilihan `A`, `B`, `C`, `D`. Kursor memilih opsi **`C`**, langsung muncul banner hijau: **`✅ Benar — kuncinya C.`** beserta `> Sumber: hlm 4`. Label kecil: `Pilihan ganda & Active Recall`.
Sequential/interaction: yes — simulated click pada opsi `C` memicu status `✅ Benar` dan sumber halaman.
Audio intent: kepuasan belajar saat jawaban benar langsung terverifikasi.
Audio-coupled idea: click saat memilih `C`, bell sukses lembut saat `✅ Benar` muncul.
Transition mood: clean crossfade → Scene 5

### Scene 5 — Outro — 3.5s (16.5s–20.0s)
Kanvas kembali lapang. Logo/judul **LocalLearn** mendarat tegas di `17.02s` (beat-locked ke strong cue), diikuti tagline: **"Teman belajar dari PDF kamu. Semuanya di laptop sendiri."** dan barisan pill stack: `Ollama · Qwen3 4B · Open WebUI · MIT`.
Sequential/interaction: none
Audio intent: penutup yang hangat, bersih, dan berkesan.
Audio-coupled idea: logo payoff hit di `17.02s`, musik fade-out halus menuju `20.0s`.
Transition mood: fade out

**Music mood for this video:** upbeat
**Audio summary:** Musik latar upbeat hangat di volume rendah dengan aksen UI dan konfirmasi yang presisi mengikuti alur unggah PDF, ringkasan tersitasi, hingga kuis terjawab benar.
