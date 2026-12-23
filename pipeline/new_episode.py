#!/usr/bin/env python3
"""Scaffolding episode baru Sudut Lorong Sunyi v3.5 (standard / uji_legenda / malam_demi_malam)."""
import argparse
import json
import pathlib

from common import BGM_PRESETS, EPISODES_DIR


def _map_shot_template() -> dict:
    return {
        "type": "map_radar",
        "durationRatio": 0.45,
        "map": {
            "title": "NAMA LOKASI",
            "coords": "00°00'S 000°00'E",
            "elevation": "KOTA · PROVINSI",
            "image": "map-lokasi.jpg",
            "geo": {
                "centerLat": -6.65,
                "centerLon": 106.76,
                "zoom": 12,
                "style": "satellite",
            },
            "routeMode": "trail",
            "route": [
                {"label": "TITIK AWAL", "lat": -6.60, "lon": 106.80},
                {"label": "LOKASI TARGET", "lat": -6.71, "lon": 106.73},
            ],
            "revealPhoto": "lokasi.jpg",
            "revealCaption": "NAMA LOKASI",
            "revealSubline": "KETERANGAN SINGKAT OBJEK",
        },
    }


def _base_scenes(fmt: str) -> list[dict]:
    if fmt == "uji_legenda":
        return [
            {
                "id": "hook",
                "type": "hook",
                "photo": "hero.jpg",
                "flicker": True,
                "shots": [
                    {
                        "type": "photo",
                        "durationRatio": 0.5,
                        "photo": "hero.jpg",
                        "headline": [
                            {"text": "KLAIM ANGKER TERKENAL", "accent": False, "size": 92},
                            {"text": "BENARKAH FAKTA?", "accent": True, "size": 92},
                        ],
                    },
                    {
                        "type": "photo",
                        "durationRatio": 0.5,
                        "photo": "hero2.jpg",
                        "transition": "cut_flash",
                        "headline": [
                            {"text": "KITA UJI LAPIS DEMI LAPIS.", "accent": True, "size": 84},
                        ],
                    },
                ],
                "narration": "Hook pertanyaan misteri — sebut detail paling aneh tanpa menyebut nama tempat dulu?",
            },
            {
                "id": "klaim",
                "type": "context",
                "photo": "lokasi.jpg",
                "badge": "KLAIM POPULER · LOKASI",
                "shots": [
                    _map_shot_template(),
                    {
                        "type": "photo",
                        "durationRatio": 0.55,
                        "startPhrase": "klaim populer",
                        "photo": "lokasi.jpg",
                        "photoPos": "50% 45%",
                        "factBar": {"value": "TAHUN", "label": "FAKTA RINGKAS BERSUMBER"},
                    },
                ],
                "narration": "Ini [Nama Tempat] di [Kota]. Menurut klaim populer yang beredar...",
            },
            {
                "id": "cerita",
                "type": "beat",
                "photo": "lokasi.jpg",
                "badge": "CERITA WARGA",
                "shots": [
                    {
                        "type": "quote_card",
                        "durationRatio": 1.0,
                        "quote": {
                            "sourceLabel": "KESAKSIAN WARGA / CERITA LISAN",
                            "quote": "Inti cerita warga atau kesaksian dengan penanda lisan.",
                            "attribution": "Tradisi Lisan Setempat",
                            "photo": "lokasi.jpg",
                        },
                    }
                ],
                "narration": "Menurut cerita warga, ... (wajib penanda lisan di kalimatnya).",
            },
            {
                "id": "catatan",
                "type": "beat",
                "photo": "arsip.jpg",
                "badge": "CATATAN RESMI",
                "shots": [
                    {
                        "type": "evidence_card",
                        "durationRatio": 1.0,
                        "evidence": {
                            "docId": "ARSIP RESMI",
                            "agency": "INSTANSI / MEDIA ARUS UTAMA",
                            "date": "TAHUN",
                            "headline": "TEMUAN DOKUMEN",
                            "summary": "Ringkasan padat catatan resmi yang menguji klaim.",
                            "photo": "arsip.jpg",
                        },
                    }
                ],
                "narration": "Namun catatan resmi menunjukkan fakta yang berbeda...",
            },
            {
                "id": "climax",
                "type": "climax",
                "photo": "klimaks.jpg",
                "blackoutBefore": True,
                "shots": [
                    {
                        "type": "photo",
                        "durationRatio": 1.0,
                        "photo": "klimaks.jpg",
                        "frameStyle": "archival",
                        "mood": "klimaks",
                        "headline": [
                            {"text": "PENJELASAN LAIN", "accent": False, "size": 92},
                            {"text": "DAN YANG TERSISA.", "accent": True, "size": 86},
                        ],
                    }
                ],
                "narration": "Penjelasan alternatif yang masuk akal dan bagian yang tetap belum terjelaskan.",
            },
            {
                "id": "close",
                "type": "close",
                "photo": "lokasi.jpg",
                "narration": "Menurutmu mana yang paling masuk akal? Tulis di komentar, dan ikuti Sudut Lorong Sunyi.",
            },
        ]

    if fmt == "malam_demi_malam":
        return [
            {
                "id": "hook",
                "type": "hook",
                "photo": "hero.jpg",
                "flicker": True,
                "headline": [
                    {"text": "MALAM PERTAMA", "accent": False, "size": 98},
                    {"text": "MASIH BISA DIJELASKAN.", "accent": True, "size": 86},
                ],
                "narration": "Hook pertanyaan tentang kejadian berulang dari malam pertama?",
            },
            {
                "id": "malam1",
                "type": "context",
                "photo": "malam1.jpg",
                "badge": "MALAM 1",
                "shots": [
                    _map_shot_template(),
                    {
                        "type": "photo",
                        "durationRatio": 0.55,
                        "startPhrase": "malam pertama",
                        "photo": "malam1.jpg",
                        "photoPos": "50% 45%",
                    },
                ],
                "narration": "Di [Lokasi], pada malam pertama gangguan masih terdengar wajar...",
            },
            {
                "id": "malam2",
                "type": "beat",
                "photo": "malam2.jpg",
                "badge": "MALAM 2",
                "narration": "Namun di malam kedua, polanya berulang dan penjelasan masuk akal mulai gagal...",
            },
            {
                "id": "climax",
                "type": "climax",
                "photo": "malam3.jpg",
                "badge": "MALAM TERAKHIR",
                "blackoutBefore": True,
                "narration": "Di malam terakhir, kejadiannya mencapai puncak...",
            },
            {
                "id": "close",
                "type": "close",
                "photo": "hero.jpg",
                "narration": "Pernah alami hal serupa? Kirim ceritamu, dan ikuti Sudut Lorong Sunyi.",
            },
        ]

    # Default: standard (v3.5)
    return [
        {
            "id": "hook",
            "type": "hook",
            "photo": "hero.jpg",
            "flicker": True,
            "shots": [
                {
                    "type": "photo",
                    "durationRatio": 0.5,
                    "photo": "hero.jpg",
                    "photoPos": "50% 45%",
                    "headline": [
                        {"text": "BARIS HOOK 1", "accent": False, "size": 98},
                        {"text": "BARIS HOOK 2", "accent": True, "size": 98},
                    ],
                },
                {
                    "type": "photo",
                    "durationRatio": 0.5,
                    "photo": "hero2.jpg",
                    "photoPos": "50% 45%",
                    "transition": "cut_flash",
                    "headline": [
                        {"text": "KONTRAS MISTERI", "accent": True, "size": 92},
                    ],
                },
            ],
            "narration": "Hook pertanyaan misteri tanpa menyebut nama tempat dulu?",
        },
        {
            "id": "ctx",
            "type": "context",
            "photo": "lokasi.jpg",
            "badge": "KOTA · PROVINSI",
            "shots": [
                _map_shot_template(),
                {
                    "type": "photo",
                    "durationRatio": 0.55,
                    "startPhrase": "berdiri sejak",
                    "photo": "lokasi.jpg",
                    "photoPos": "50% 45%",
                    "factBar": {"value": "TAHUN", "label": "FAKTA KUNCI BERSUMBER"},
                },
            ],
            "narration": "Ini [Nama Tempat] di [Lokasi] yang berdiri sejak [Tahun]...",
        },
        {
            "id": "beat1",
            "type": "beat",
            "photo": "beat1.jpg",
            "badge": "FAKTA AWAL",
            "shots": [
                {
                    "type": "photo",
                    "durationRatio": 0.5,
                    "photo": "beat1.jpg",
                    "frameStyle": "archival",
                    "mood": "arsip",
                },
                {
                    "type": "evidence_card",
                    "durationRatio": 0.5,
                    "startPhrase": "catatan resmi",
                    "evidence": {
                        "docId": "ARSIP // TAHUN",
                        "agency": "NAMA INSTANSI / SUMBER",
                        "date": "TANGGAL",
                        "headline": "TEMUAN UTAMA",
                        "summary": "Ringkasan padat 1 kalimat dari dokumen resmi.",
                        "photo": "beat1.jpg",
                    },
                },
            ],
            "narration": "Fakta awal sebelum catatan resmi mengungkap kejanggalan berikutnya...",
        },
        {
            "id": "climax",
            "type": "climax",
            "photo": "klimaks.jpg",
            "blackoutBefore": True,
            "shots": [
                {
                    "type": "photo",
                    "durationRatio": 1.0,
                    "photo": "klimaks.jpg",
                    "frameStyle": "archival",
                    "mood": "klimaks",
                    "microShake": True,
                }
            ],
            "narration": "Tanggal kejadian. Kondisi mencekam. Fakta puncak yang hingga kini belum terjelaskan.",
        },
        {
            "id": "close",
            "type": "close",
            "photo": "lokasi.jpg",
            "narration": "Menurutmu mana yang paling masuk akal? Tulis di komentar, dan ikuti Sudut Lorong Sunyi.",
        },
    ]


def _template_scenes(fmt: str, flagship: bool = False) -> list[dict]:
    scenes = _base_scenes(fmt)
    if flagship and scenes:
        hook = scenes[0]
        if hook.get("shots"):
            first = hook["shots"][0]
            first["type"] = "video"
            first.pop("photo", None)
            first.pop("photoPos", None)
            first["video"] = "broll-atmosfer.mp4"
            first["mood"] = "misteri"
        else:
            headline = hook.pop("headline", [])
            hook["shots"] = [
                {
                    "type": "video",
                    "durationRatio": 0.5,
                    "video": "broll-atmosfer.mp4",
                    "mood": "misteri",
                    "headline": headline,
                },
                {
                    "type": "photo",
                    "durationRatio": 0.5,
                    "photo": hook.get("photo", "hero.jpg"),
                    "photoPos": "50% 45%",
                    "transition": "cut_flash",
                },
            ]
    return scenes


def create_episode(
    ep_id: str,
    title: str,
    fmt: str,
    label: str,
    bgm_preset: str = "lorong",
    flagship: bool = False,
) -> pathlib.Path:
    ep_dir = EPISODES_DIR / ep_id
    if ep_dir.exists():
        raise FileExistsError(f"Episode sudah ada: {ep_dir}")
    (ep_dir / "assets").mkdir(parents=True)
    (ep_dir / "audio").mkdir()
    (ep_dir / "out").mkdir()

    audio_cfg: dict[str, object] = {
        "voice": "Algenib",
        "model": "gemini-3.1-flash-tts-preview",
        "voSpeed": 1.06,
        "bgmPreset": bgm_preset,
    }
    if flagship:
        audio_cfg["bgm"] = ""
    audio_cfg["bgmVolume"] = 0.28
    audio_cfg["enableSfx"] = True

    data: dict[str, object] = {
        "id": ep_id,
        "title": title,
        "format": fmt,
        "label": label,
        "maxDurationSec": 110 if fmt == "uji_legenda" else 85,
    }
    if flagship:
        data["flagship"] = True
    data.update({
        "audio": audio_cfg,
        "sources": [
            "Ganti dengan referensi sumber resmi 1 (Instansi / Buku / Laporan)",
            "Ganti dengan referensi sumber resmi 2 (Media arus utama / Arsip)",
        ],
        "scenes": _template_scenes(fmt, flagship=flagship),
        "closing": {
            "mode": "poll",
            "question": "PERTANYAAN POLLING",
            "questionAccent": "YANG MEMICU KOMENTAR?",
            "options": ["Opsi 1", "Opsi 2", "Opsi 3", "Opsi 4"],
            "ctaText": "Pilih nomornya di komentar, dan ikuti Sudut Lorong Sunyi.",
        },
        "thumbnails": {
            "variants": [
                {
                    "name": f"{ep_id.split('-')[0]}-thumb-a",
                    "photo": "hero.jpg",
                    "bright": 0.76,
                    "focus": [0.65, 0.45],
                    "badge": f"{title.upper()} · ARSIP",
                    "lines": [
                        {"text": "2–4 KATA", "accent": False, "size": 128},
                        {"text": "HOOK KONTRAS.", "accent": True, "size": 118},
                    ],
                },
                {
                    "name": f"{ep_id.split('-')[0]}-thumb-b",
                    "photo": "klimaks.jpg",
                    "bright": 0.76,
                    "badge": "FAKTA × ARSIP",
                    "lines": [
                        {"text": "ANGKA / FAKTA", "accent": False, "size": 124},
                        {"text": "YANG MENGEJUTKAN.", "accent": True, "size": 110},
                    ],
                },
            ]
        },
        "release": {
            "publishTitle": f"Hook Singkat <= 60 Karakter | {title}",
            "shortCaption": "1 kalimat ringkas pemicu rasa penasaran untuk TikTok/IG (<= 120 karakter).",
            "summary": "Ringkasan 1-2 kalimat misteri episode ini untuk deskripsi YouTube.",
            "hashtags": [
                "#SudutLorongSunyi",
                "#HororIndonesia",
                "#MisteriIndonesia",
                "#FaktaMisteri",
                "#Shorts",
                "#KisahMisteri",
            ],
            "tiktokHashtags": [
                "#MisteriIndonesia",
                "#HororIndonesia",
                "#SudutLorongSunyi",
            ],
        },
    })
    cfg = ep_dir / "episode.json"
    cfg.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    flag_tag = " [FLAGSHIP]" if flagship else ""
    print(f"[OK] Kerangka episode '{ep_id}' ({fmt}, {label}{flag_tag}) dibuat di: {ep_dir}")
    return ep_dir


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode_id", help="Mis. ep08-benteng-vastenburg")
    ap.add_argument("--title", default="Judul Episode Baru")
    ap.add_argument("--format", choices=["standard", "uji_legenda", "malam_demi_malam"], default="standard")
    ap.add_argument("--label", choices=["FAKTA", "FAKTA × LEGENDA", "LEGENDA", "KISAH KIRIMAN"], default="FAKTA × LEGENDA")
    ap.add_argument("--bgm", choices=list(BGM_PRESETS.keys()), default="lorong", help="Tema BGM default: lorong | alam | kolonial | legenda")
    ap.add_argument("--flagship", action="store_true", help="Aktifkan kerangka episode flagship (slot audio.bgm kustom + shot B-roll video)")
    args = ap.parse_args()
    create_episode(args.episode_id, args.title, args.format, args.label, bgm_preset=args.bgm, flagship=args.flagship)


if __name__ == "__main__":
    main()
