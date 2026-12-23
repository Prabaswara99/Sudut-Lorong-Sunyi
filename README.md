# Sudut Lorong Sunyi — Engine v3 (Remotion)

Arsitektur produksi video dokumenter horor & misteri vertikal (`1080×1920 @ 30 fps`, format Shorts/Reels/TikTok berbasis detail riset dan multi-shot tiap 2,5–4 detik) lintas-platform (**Windows & Linux VM**).

Panduan spesifikasi lengkap editorial, visual, audio, QA Gate, dan format output ada di [TEMPLATE.md](TEMPLATE.md).

## Struktur Folder

- `studio/` — Project **Remotion** (React + TypeScript + `@remotion/install-whisper-cpp`)
- `pipeline/` — Skrip orkestrasi **Python** (lintas-platform, tanpa path hardcode)
- `shared/` — Font (`Anton`, `Barlow Condensed`), branding (`logo-sls.png`, `banner-2560x1440.png`, `noise.png`), audio bebas vokal (`bed_horror_drone.wav` + 5 event SFX), dan kamus pelafalan (`glossary.json`)
- `episodes/<id>/` — Data per episode (`episode.json`, `assets/` + `.credit.json`, hasil di `audio/` + `out/`)

## Persiapan Awal (Sekali per Mesin)

1. Salin `.env.example` menjadi `.env`, lalu isi `GEMINI_API_KEY`.
2. Di folder `studio/`:
   - Windows: `npm.cmd install`
   - Linux VM: `npm install`
3. *(Opsional jika perlu regenerasi aset bersama)*:
   - `py pipeline/build_audio_pack.py` — membuat ulang stem `bed_horror_drone.wav` & SFX di `shared/audio/`.
   - `py pipeline/build_branding.py` — membuat ulang `logo-sls.png` & `banner-2560x1440.png`.

## Membuat Episode Baru

```bash
py pipeline/new_episode.py ep08-nama-topik --title "Judul Topik" --format standard --label "FAKTA × LEGENDA"
```

Pilihan `--format`: `standard`, `uji_legenda`, `malam_demi_malam`.

## Cara Menjalankan Pipeline

Dari dalam folder `sls-engine/` (gunakan `py` di Windows atau `python3` di Linux VM):

```bash
# Jalankan penuh: cek aset -> VO -> mix -14 LUFS -> Whisper -> QA -> thumbnail -> render MP4 -> paket rilis 4 platform
py pipeline/run_episode.py ep07-gunungsalak --step all
```

Atau jalankan per tahap:

```bash
py pipeline/run_episode.py ep07-gunungsalak --step assets    # Buat peta satelit + cek foto/video & .credit.json
py pipeline/run_episode.py ep07-gunungsalak --step vo        # Generate VO Gemini Algenib (gaya per tipe scene)
py pipeline/run_episode.py ep07-gunungsalak --step mix       # Trim, timings.json, ducking stereo, loudnorm anti-clipping
py pipeline/run_episode.py ep07-gunungsalak --step captions  # Whisper.cpp + alignment naskah + merge orphan word
py pipeline/run_episode.py ep07-gunungsalak --step qa        # Cek QA Gate (durasi, label, startPhrase, resolusi, kredit)
py pipeline/run_episode.py ep07-gunungsalak --step thumbs    # Buat thumbnail full-bleed 1080x1920 & 1280x720 Rule-of-Thirds
py pipeline/run_episode.py ep07-gunungsalak --step preview   # Buka preview interaktif Remotion Studio di browser
py pipeline/run_episode.py ep07-gunungsalak --step render    # Render MP4 final (yuv420p, bt709, crf 22; tambah --draft untuk 50%)
py pipeline/run_episode.py ep07-gunungsalak --step qc        # Buat grid QC 12 frame (out/qc-sheet.jpg)
py pipeline/run_episode.py ep07-gunungsalak --step release   # Buat paket-rilis.md + caption ringkas YT/TikTok/IG/FB
```

## Paket Output Jadi (`episodes/<id>/out/`)

- `<id>-final.mp4` — Video final `1080×1920` beserta audio & SFX
- `*.png` — Thumbnail vertikal (`1080×1920`), YouTube (`1280×720`), dan TikTok/Reels safe
- `captions/youtube.txt`, `tiktok.txt`, `instagram.txt`, `facebook.txt` — Caption siap posting per platform
- `paket-rilis.md` & `paket-rilis.json` — Ringkasan lengkap video, thumbnail, kredit, sumber, dan semua caption
