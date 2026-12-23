# Template Sudut Lorong Sunyi — Sistem Produksi v3 (Remotion)

Dokumen ini adalah **rujukan tunggal aktif** untuk standar editorial, desain visual, audio, QA Gate, dan paket rilis **Sudut Lorong Sunyi** di atas engine `sls-engine/` (Remotion + React + Python lintas-platform Windows & Linux VM).
Tagline channel: **"Kisah yang tidak selesai di siang hari."**

> **Catatan riset & katalog:** Dokumen katalog episode dan referensi contoh format riset tersimpan di folder `riset/` (`katalog-sudut-lorong-sunyi.md`, `riset-ep11-benteng-vastenburg.md`). Semua produksi episode baru berjalan penuh di `sls-engine/`.

---

## 1. Identitas Visual, Branding & Suara Channel

- **Palet Warna (`studio/src/lib/theme.ts`):**
  - Latar gelap: `#0a0c0e`
  - Teks kertas: `#f4f1ea`
  - Aksen tunggal oranye: `#ff8c1a`
  - Bar caption / panel arsip gelap: `rgba(5,8,10,0.88)` (dilarang warna baru di luar foto; tidak ada merah darah atau teks warna-warni).
- **Tipografi Lokal (`shared/fonts/`):**
  - `Anton` (`Anton-Regular.ttf`) — headline kapital, angka `FactBar`, nomor polling.
  - `Barlow Condensed` (`Regular`, `Medium`, `SemiBold`, `Bold`) — subjudul, badge, keterangan arsip, dan caption karaoke.
- **Branding Channel (`shared/branding/`):**
  - **Avatar / Ikon (`logo-sls.png`, 800×800):** Lorong beton gelap dengan pintu tua setengah terbuka dan berkas cahaya oranye + kabut tipis (ikon murni tanpa teks kecil, tetap terbaca jelas di crop bulat `48px–98px`).
  - **Banner YouTube (`banner-2560x1440.png`):** Teks `SUDUT LORONG SUNYI`, tagline, dan jadwal berada bersih di sisi gelap kiri di dalam *safe-area* desktop/mobile; pintu bercahaya oranye berada di sisi kanan tanpa tumpang tindih.
  - **TopBar Video (`TopBar.tsx`):** Ikon mini pintu lorong bercahaya + `SUDUT LORONG SUNYI` di kiri, tag label kategori oranye di kanan.
- **Suara Resmi Channel:**
  - Voice: **`Algenib`** (Gemini TTS, karakter bariton dingin) melalui model tunggal **`gemini-3.1-flash-tts-preview`** per episode dengan **preset akting otomatis per tipe scene** (`hook`, `context`, `beat`, `climax`, `close` — dikombinasikan dengan `audio.style` bila disetel, atau di-override per scene lewat `scene.voStyle`) dan kontrol tempo **`audio.voSpeed`** (`1.06` default untuk episode baru).
- **Jadwal Tayang:** **Selasa, Kamis (Flagship Malam Jumat), dan Sabtu pukul 20.30 WIB**.

---

## 2. Durasi Fleksibel Berbasis Detail & Ritme Multi-Shot

- **Prinsip utama:** Durasi tidak dipotong paksa jika mengorbankan informasi riset penting; retensi dijaga lewat **kepadatan informasi + pergantian visual tiap 2,5–4 detik**.
- **Batas durasi (`maxDurationSec` di `episode.json`):**
  - Format `standard` & `malam_demi_malam`: ideal **60–85 detik** (hard cap default `85 dtk`).
  - Format `uji_legenda` (tangga bantahan): ideal **75–110 detik** (hard cap default `110 dtk`).
- **Aturan Multi-Shot (`scene.shots[]`):**
  - Setiap scene VO (selain `close`) dipecah ke beberapa `shot` agar rata-rata durasi tiap tampilan visual berada di kisaran **2,5–4,5 detik**. Gunakan `startPhrase` agar potongan shot & SFX tersinkron presisi ke kata di `captions.json`, dengan `durationRatio` sebagai fallback.
  - `SceneView.tsx` mendukung `headline`, `subline`, `factBar`, `frameStyle` (`cover` / `archival`), serta `transition` (`cut_flash` / `zoom_punch` / `hard_cut`) di level per `shot`.

---

## 3. Struktur Cerita, Hook Kontras/Pertanyaan & Hybrid Loop-Poll CTA

1. **Hook (`0–5 dtk`, `type: "hook"`):**
   - Wajib membuka dengan **detail paling aneh / kontras tajam atau pertanyaan misteri** — **nama tempat TIDAK disebut di Hook**.
   - **Standar Hook Opsi A (Multi-Shot Kontras):**
     - Shot 1A (`0–2,2 dtk`): anomali/tragedi utama (mis. `PENDAKI HILANG. DUA PESAWAT JATUH.`).
     - Shot 1B (`2,2–5,0 dtk`, `cut_flash`): fakta pembanding yang memicu rasa ingin tahu (mis. `PADAHAL TINGGINYA CUMA 2.211 METER.`).
2. **Konteks (`type: "context"`):**
   - Nama tempat, lokasi geografis, dan dasar faktual baru diungkap di sini, disertai `<MapRadar />` dan `FactBar` angka/tahun bersumber.
3. **Eskalasi (`type: "beat"`):**
   - `standard`: eskalasi 2–3 beat fakta/kejadian yang makin menegangkan/aneh.
   - `uji_legenda`: urutan badge anak tangga **`KLAIM POPULER` → `CERITA WARGA` → `CATATAN RESMI` → `PENJELASAN LAIN` → `YANG TERSISA` → vonis label**. Dilarang menyimpulkan "terbukti tidak ada" dari ketiadaan bukti; redaksi sah: *"tidak ditemukan catatan yang mendukungnya"*.
   - `malam_demi_malam`: penanda waktu eksplisit **`MALAM 1` → `MALAM 2` → `MALAM TERAKHIR` → dampak sekarang** (wajib tampil di badge dan diucapkan di narasi).
4. **Klimaks (`type: "climax"`):**
   - `blackoutBefore: true` (±0,28 dtk jeda gelap + *riser* audio), *chromatic glitch* mikro pada headline, cahaya pintu oranye berdenyut (`doorGlow`), serta hentakan stempel label besar (`FAKTA` / `FAKTA × LEGENDA` / `LEGENDA` / `KISAH KIRIMAN`).
5. **Hybrid Loop-Poll CTA (`4–6 dtk` akhir, `type: "close"`):**
   - Tidak memutus suasana ke layar hitam polos selama 10 detik.
   - `<ClosingPoll />` merender **panel Mini-Poll 1–4 + badge logo baru + kotak CTA oranye** di atas foto lokasi/klimaks yang tetap bergerak pelan.
   - Mendukung 3 mode rotasi di `closing.mode` dengan **nada tetap dingin menyatu dengan cerita** (tanpa kalimat pengumuman `"Labelnya..."`, karena stempel label sudah tampil di layar):
     - **`poll`** (default): *"Menurutmu mana yang paling masuk akal? Tulis di komentar, ikuti Sudut Lorong Sunyi — dan masih banyak yang bertanya…"*
     - **`request`**: *"Lorong mana lagi yang belum selesai? Tulis di komentar, ikuti Sudut Lorong Sunyi — dan masih banyak yang bertanya…"*
     - **`kiriman`**: *"Pernah alami hal serupa? Kirim ceritamu, dan ikuti Sudut Lorong Sunyi."*
   - Kalimat ujung *"…dan masih banyak yang bertanya…"* berfungsi sebagai **jembatan loop** yang menyambung mulus ke kalimat Hook di detik `00.0`.

---

## 4. Blok Visual Universal, Atmosfer Horor v3.5 & Safe-Zone

### 5 Blok Visual (`studio/src/components/`)
1. **`photo` (`SceneView.tsx`):** Foto lokasi/berita/arsip dengan 4 preset grading (`mood`: `misteri`, `arsip`, `klimaks`, `natural`) dan `frameStyle` (`cover` atau `archival` untuk foto lanskap agar subjek tidak terpotong).
2. **`video` (`SceneView.tsx`):** Klip video B-roll (`<OffthreadVideo>`) untuk memvariasikan gerak atmosferik selain foto diam.
3. **`map_radar` (`MapRadar.tsx`):** Peta satelit asli (`pipeline/fetch_map.py`, Esri World Imagery + Reference Labels) dengan proyeksi Web Mercator, **rute kurva Bezier beranimasi** (`trail` / `flight`), `labelPos`, target *lock*, dan **Object Reveal Card** otomatis.
4. **`evidence_card` (`EvidenceCard.tsx`):** Kartu dossier investigasi (`docId`, `agency`, `date`, `headline`, `summary`, preview foto, dan `highlight` stabilo beranimasi) untuk laporan KNKT, PVMBG, atau arsip resmi.
5. **`quote_card` (`QuoteCard.tsx`):** Kartu kutipan kesaksian warga / cerita lisan / kiriman penonton dengan label sumber eksplisit agar klaim lisan tidak tertukar dengan fakta.

### Atmosfer Horor v3.5 & Safe-Zone (`HorrorLayers.tsx`, `KaraokeCaptions.tsx`, `theme.ts`)
- **Lapisan atmosfer:** *breathing vignette* yang menjaga tengah frame jernih, *cold archival tint* ringan, partikel debu/abu melayang, kabut rendah, kedip lampu `.flick`, sudut bingkai *case-file viewfinder* `[ ]` + `ARSIP // <ID>`, *film grain* statis ringan, dan *progress bar* `4px` di atas layar. Larangan tetap: tanpa strobe beruntun, tanpa hantu/gore tempelan.
- **Caption Karaoke Sinematik:** Ditampilkan di `bottom: 355px` (`left: 56px, right: 84px`) tanpa kotak berita kaku — teks tebal ber-*stroke* gelap dengan *amber glow* (`#ff8c1a`) pada kata aktif dan pembersihan *orphan word* (`align_captions.py`).
- **Safe-Zone Lintas Platform (1080×1920):**
  - Atas: `top: 96px`
  - Kanan (area tombol Like/Comment/Share Shorts/Reels/TikTok): `rightUiPadding: 136px` untuk elemen bawah (`FactBar`, panel peta, `ClosingPoll`).
  - Bawah (area deskripsi platform): `bottomCaption: 355px`, `bottomFactBar: 505px`.

---

## 5. Standar Audio & Event-Driven SFX

- **Ritme Skrip & Tempo Bicara (`140–160 WPM`):** Tulis kalimat pendek **3–5 kata** menjelang klimaks agar intonasi TTS menekan dan dingin (mis. *"Sembilan Mei. Kabut pekat. Empat puluh lima nyawa hilang."*). Atur `audio.voSpeed` (`1.04–1.08`, diproses lewat FFmpeg `atempo`) bila narasi terasa terlalu lambat (`qa_gate.py` memberi peringatan di `< 125 WPM`).
- **Kamus Pelafalan & Angka (`shared/glossary.json` + `common.py`):** `glossary.json` menormalisasi singkatan/simbol, lalu `int_to_id()` di `common.py` otomatis mengonversi seluruh angka ribuan & tahun ke pelafalan bahasa Indonesia untuk Gemini TTS.
- **Bed Stereo, Tema BGM, Kurva Energi Per-Babak & Mixing Anti-Clipping (`pipeline/mix_audio.py`):**
  - **4 Preset Tema BGM (`audio.bgmPreset`, default `lorong`)** siap pakai (`shared/audio/`, dihasilkan oleh `build_audio_pack.py`):
    - `lorong` (`bed_horror_drone.wav`) — misteri umum / lorong gelap (*sub-bass + bowed cello + investigative pulse*).
    - `alam` (`bgm_alam.wav`) — gunung, hutan, laut, kabut (*D minor pad + angin lembah stereo + suling kayu jauh*).
    - `kolonial` (`bgm_kolonial.wav`) — benteng, gedung tua, arsip sejarah (*C minor chamber strings + detak jam antik + piano kelam*).
    - `legenda` (`bgm_legenda.wav`) — mitos Nusantara, keraton, folklore (*E pelog gelap + gema kempul + gesekan rebab*).
  - **Mode Flagship (Kamis Malam Jumat, `--flagship`):** Menambahkan `"flagship": true`, slot `"audio.bgm": ""` siap isi file instrumental stereo bebas royalti (`.mp3`/`.wav` di `shared/audio/`; bila dibiarkan `""`, otomatis jatuh ke `bgmPreset`), serta pembuka `hook` berbasis klip video B-roll `type: "video"` (`assets/broll-atmosfer.mp4` + `.credit.json`).
  - Silence trimming (`-45 dB`) + jeda antar-scene rapat (`0,22 dtk` normal / `0,48 dtk` pra-klimaks) + *sidechain ducking* + **kurva energi per babak** (`hook` → `context` turun → `beat` menanjak bertahap → dip & swell `climax` → `close` fade-out 1,2 dtk) + **2-pass `loudnorm` stereo ke `-14.5 LUFS / TP -2.5` (bila `enableSfx` aktif)** → `audio/audio_final.wav`.
- **Event-Driven SFX (`SudutLorongSunyi.tsx`):**
  - `sfx_hook_drop.wav` di `t=0`
  - `sfx_cut_pulse.wav` pada perpindahan scene, transisi antar-shot, dan *Object Reveal* peta (`58%`)
  - `sfx_tick_fact.wav` saat `FactBar`, `EvidenceCard`, atau *Target Lock* peta (`52%`) muncul
  - `sfx_riser_climax.wav` `1,1 dtk` menjelang scene klimaks
  - `sfx_stamp_thud.wav` tepat saat stempel label menghantam di klimaks

---

## 6. Standar Riset, Hierarki Sumber Visual & Aturan Label

1. **Label Kategori Wajib (`label` di `episode.json`):**
   - `FAKTA`: setiap klaim kunci tertelusur ke ≥ 2 sumber independen; dilarang penanda ragu (`"konon"`, `"katanya"`, `"warga percaya"`, `"dipercaya"`).
   - `FAKTA × LEGENDA`: kerangka faktual terdokumentasi + lapisan cerita/mitos warga berpagar lisan jelas.
   - `LEGENDA`: cerita rakyat/mitos; dilarang frasa `"kisah nyata"`, `"fakta sejarah"`, atau `"terbukti nyata"`.
   - `KISAH KIRIMAN`: pengalaman penonton belum terverifikasi.
2. **Presisi `FactBar` & Etika:** Angka/tahun wajib menyebut cakupannya persis; dilarang foto korban/gore dan spekulasi tuduhan terhadap orang hidup.
3. **Hierarki Sumber Visual & Kredit Wajib (`.credit.json`):**
   - Prioritas: (1) Foto lokasi **Wikimedia Commons** (PD/CC) → (2) **Foto berita / dokumentasi peristiwa** (`sourceType: "news_archive"`, wajib cantumkan sumber media & tahun) → (3) Komponen native `<MapRadar />` / `<EvidenceCard />` / `<QuoteCard />` → (4) Ilustrasi berlabel (`ILUSTRASI`).
   - Setiap file gambar di `assets/` **wajib** memiliki file pendamping `<namafile>.credit.json`.

---

## 7. QA Gate Otomatis (`pipeline/qa_gate.py`)

Pipeline `render.py` otomatis memblokir render jika ada error pada `qa_gate.py`:
1. Durasi `timings.json` `<= maxDurationSec`.
2. Scene pertama bertipe `hook` (peringatan bila narasi hook belum berbentuk pertanyaan `?`).
3. Uji kata terlarang sesuai label (`LEGENDA` bebas `"kisah nyata"`; `FAKTA` bebas `"konon"`/`"katanya"`).
4. Semua foto di `scene.photo`, `scene.inset.photo`, `scene.shots[]` (`photo`, `map.bgPhoto`, `evidence.photo`, `quote.photo`) ada di `assets/` beserta `.credit.json`.
5. Daftar `sources` di `episode.json` tidak kosong (wajib untuk semua label).
6. Format `uji_legenda` & `malam_demi_malam` memenuhi penanda strukturnya.
7. `closing.options` berisi 2–4 opsi dan `closing.ctaText` menyebut `"Sudut Lorong Sunyi"`.
8. Rasio kata `approx` pada alignment Whisper `<= 25%` (peringatan bila melewati batas).

---

## 8. Standar Paket Output Rilis (`episodes/<id>/out/`)

Setiap episode selesai menghasilkan **paket lengkap siap distribusi** di `episodes/<id>/out/`:

1. **Video Final (`out/<id>-final.mp4`):** `1080×1920`, `30 fps`, H.264 (`yuv420p`, `bt709`, `--crf 22`) + audio AAC 48 kHz stereo `192k` (tersedia mode `--draft` 50% dan `--qc` untuk `out/qc-sheet.jpg`).
2. **Thumbnail Multi-Ukuran (`make_thumbs.py`):**
   - `<nama>-vertical.png` (`1080×1920` full-bleed high-CTR, tanpa bar hitam atas)
   - `thumb-yt-1280x720.png` (`1280×720` full-bleed *Rule-of-Thirds*)
   - `thumb-tiktok-safe.png` (`1080×1920` full-bleed dengan teks di margin aman TikTok/Reels)
3. **Caption Ringkas 4 Platform (`make_release_pack.py` / `--step release`):**
   - `out/captions/youtube.txt` — Judul ≤ 60 karakter + Deskripsi terstruktur (`SUMBER RISET`, `KREDIT VISUAL` terdeduplikasi) + `PINNED COMMENT`.
   - `out/captions/tiktok.txt` — 3 baris ringkas + polling sebaris + maks 3 hashtag (tanpa `#Shorts`).
   - `out/captions/instagram.txt` — 4 baris ringkas + polling sebaris + 4–5 hashtag (tanpa `#Shorts`).
   - `out/captions/facebook.txt` — 3 baris pemicu diskusi + sumber singkat + 3–4 hashtag (tanpa `#Shorts`).
   - `out/paket-rilis.md` & `out/paket-rilis.json` — rangkuman inventaris video, thumbnail, kredit, dan seluruh teks caption 4 platform dalam satu berkas.

---

## 9. Alur Membuat & Memproduksi Episode Baru

1. Buat kerangka episode baru dari `sls-engine/` (tambahkan `--flagship` untuk episode Kamis Malam Jumat):
   ```powershell
   py pipeline/new_episode.py ep08-judul --title "Judul Episode" --format standard --label "FAKTA × LEGENDA" --bgm kolonial --flagship
   ```
   *(Gunakan `python3` saat di VM Linux).*
2. Cari dan unduh foto Wikimedia Commons + `.credit.json` lewat `pipeline/fetch_media.py --search` / `--grab` (atau taruh foto berita di `assets/` lengkap dengan `<namafile>.credit.json`).
3. Lengkapi `episodes/<id>/episode.json` (`sources`, `scenes[].shots[]`, `narration`, `closing`, `thumbnails`, dan `release`).
4. Jalankan produksi penuh:
   ```powershell
   py pipeline/run_episode.py <id> --step all
   ```
   Atau preview dulu di browser sebelum render final:
   ```powershell
   py pipeline/run_episode.py <id> --step preview
   ```
