# Hyperframes Composition Brief: LocalLearn

## Objective
Create a short launch-style brag video for LocalLearn.

## Output
- Composition directory: `D:\code\locallearn\brag-output\composition\`
- Rendered video: `D:\code\locallearn\brag-output\video.mp4`
- Format: landscape — 1920x1080 (30fps)
- Duration: 20s

## Source Material
- Project root: `D:\code\locallearn`
- Primary files read: `README.md`, `themes/locallearn.css`, `themes/loader.js`, `docs/theme-home.png`
- Product name: LocalLearn
- Tagline / strongest claim: "Asisten belajar offline untuk laptop 8 GB tanpa GPU — nomor halaman dan kutipan yang ditempel oleh kode, bukan dikarang model."
- Key UI or visual moment to recreate: Layar sambutan "Belajar Ceria" (`Halo! Selamat datang di LocalLearn 👋`), composer bar membulat dengan tombol kirim `#14776a`, 4 kartu kegiatan pastel, serta kartu hasil `# Ringkasan hlm 1–3` dan kuis `Soal 1/5 · sumber hlm 4`.
- Copy that must appear verbatim:
  - `Laptop 8 GB. Tanpa GPU. 100% Offline.`
  - `Halo! Selamat datang di LocalLearn 👋`
  - `Teman belajar dari PDF kamu. Ringkas, bikin kuis, dan latihan ingatan — semuanya di laptop sendiri.`
  - `Sitasi ditempel oleh kode, bukan dikarang model.`
  - `✅ Benar — kuncinya C.`
  - `Sumber: hlm 4`

## Creative Direction
- Tone preset: `app-store`
- Creative direction: hangat, ramah pelajar, dan jujur soal hal teknis
- Interpretation: ritme bersih dan terstruktur, tipografi membulat (`Nunito`), transisi halus, tanpa hiperbola SaaS generik.
- Angle: Di saat alat AI lain butuh internet, GPU, atau sering mengarang sitasi, LocalLearn jalan penuh secara lokal di `127.0.0.1` dengan RAM ~4,8 GB dan aturan keras bahwa nomor halaman serta kutipan ditempel oleh kode Python (`pymupdf` + verifikasi 0,86), bukan dikarang model.
- Hook: `Laptop 8 GB. Tanpa GPU. 100% Offline.` + pill spesifikasi nyata (`RAM ~4,8 GB`, `Qwen3 4B`, `127.0.0.1`).
- Outro / punchline: `LocalLearn` — `Teman belajar dari PDF kamu. Semuanya di laptop sendiri.`
- Avoid:
  - Generic SaaS language
  - Abstract filler visuals
  - Unrelated visual redesign

## Visual Identity
- Background: `#fbf4ea` (`--ll-paper`) dengan radial glow `#e2f3ee` dan `#f0eafa`
- Text: `#322e3d` (`--ll-ink`), `#6c6478` (`--ll-muted`)
- Accent: `#14776a` (`--ll-brand`), `#0e5a50` (`--ll-brand-deep`), `#d9822b` (`--ll-accent`)
- Display font: `LocalLearn Sans` (`Nunito`, lokal dari `assets/fonts/nunito.woff2`)
- Body font: `LocalLearn Sans` (`Nunito`, lokal dari `assets/fonts/nunito.woff2`)
- Visual references from the project: `themes/locallearn.css`, `themes/loader.js`, `docs/theme-home.png`

## Storyboard
Use the storyboard in `D:\code\locallearn\brag-output\brag-plan.md` as the creative contract.

Scene summary:
1. Hook — 3.5s (0.0s–3.5s) — `Laptop 8 GB. Tanpa GPU. 100% Offline.` + 3 pill spec (`RAM ~4,8 GB`, `Qwen3 4B`, `127.0.0.1`).
2. Layar Awal & Unggah PDF — 4.0s (3.5s–7.5s) — UI "Belajar Ceria" (`Halo! Selamat datang di LocalLearn 👋`, 4 kartu kegiatan, composer bar), simulasi unggah `Modul_Kokurikuler.pdf` + klik kirim.
3. Ringkasan & Sitasi Dijamin Kode — 5.0s (7.5s–12.5s) — `# Ringkasan hlm 1–3` (`Peta Konsep`, `Poin Inti`, `Daftar Istilah`) + callout `Sitasi ditempel oleh kode, bukan dikarang model.` + badge `pymupdf · verifikasi kutipan 0,86` & `> Sumber: hlm 1–3`.
4. Kuis & Verifikasi Jawaban — 4.0s (12.5s–16.5s) — `Soal 1/5 · sumber hlm 4`, opsi `A`–`D`, klik `C` → `✅ Benar — kuncinya C.` + `> Sumber: hlm 4`.
5. Outro — 3.5s (16.5s–20.0s) — `LocalLearn` mendarat di `17.02s` (strong cue), tagline `Teman belajar dari PDF kamu. Semuanya di laptop sendiri.`, stack `Ollama · Qwen3 4B · Open WebUI · MIT`.

## Audio
- Audio role: warm bed
- Audio arc: Bed musik upbeat hangat masuk halus di 0s, mendukung interaksi UI (klik kirim, blok ringkasan, jawaban kuis benar), mencapai puncak hangat pada logo outro di 17.02s, lalu fade-out bersih di 20.0s.
- Music: `happy-beats-business-moves-vol-1-by-ende-dot-app.mp3`
- Music treatment: `data-volume="0.32"`, mulai 0s, durasi 20s, fade-out di 19.0s–20.0s.
- Music cue guidance: `C:\Users\Noyra\.gemini\config\skills\brag\assets\music\cues\happy-beats-business-moves-vol-1-by-ende-dot-app.music-cues.md` (tempo 120.19 BPM). Strong cue lock utama: `17.02s` untuk outro logo reveal.
- Audio-reactive treatment: subtle; gunakan energi lembut atau denyut ritmis halus untuk membuat ambient glow `#e2f3ee` / `#f0eafa` dan shadow kartu UI bernapas ringan tanpa waveform/equalizer.
- Audio-coupled moments:
  - Scene 1 — pill spec mendarat (`interface/drop_001.ogg`)
  - Scene 2 — file PDF & tombol kirim diklik (`interface/click_003.ogg`, `ui/click2.ogg`)
  - Scene 3 — blok ringkasan & badge sumber terkunci (`interface/drop_002.ogg`, `impact/impactSoft_medium_001.ogg`)
  - Scene 4 — klik opsi `C` & konfirmasi `✅ Benar` (`interface/click_003.ogg`, `impact/impactBell_heavy_000.ogg`)
  - Scene 5 — logo payoff di `17.02s` (`impact/impactSoft_medium_004.ogg`)
- SFX selection guidance: pilih SFX dengan HF risk rendah/sedang dari `sfx-analysis.md` agar nyaman didengar dan konsisten dengan nuansa ramah pelajar.
- SFX analysis guidance: `C:\Users\Noyra\.gemini\config\skills\brag\assets\sfx\sfx-analysis.md`
- Audio files: semua file musik, SFX, dan font `nunito.woff2` disalin ke `D:\code\locallearn\brag-output\composition\assets\`.
