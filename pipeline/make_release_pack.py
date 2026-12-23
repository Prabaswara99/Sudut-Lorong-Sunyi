#!/usr/bin/env python3
"""Generator paket rilis multiplatform (Video + Thumbnail + Caption ringkas YT/TikTok/IG/FB)."""
import argparse
import json
import pathlib

from common import load_episode

DISCLAIMER_TEXT = (
    "Konten legenda/mitos disajikan sebagai cerita rakyat dan hiburan, bukan klaim kebenaran."
)
DEFAULT_HASHTAGS = [
    "#SudutLorongSunyi",
    "#HororIndonesia",
    "#MisteriIndonesia",
    "#FaktaMisteri",
    "#Shorts",
    "#KisahMisteri",
]
DEFAULT_SCHEDULE = "Selasa, Kamis & Sabtu pukul 20.30 WIB"
MAP_CREDIT_SOURCE = "Esri World Imagery & Reference Labels"


def _collect_credits(ep_path: pathlib.Path, ep: dict) -> list[dict]:
    """Kumpulkan & deduplikasi metadata kredit visual dari .credit.json sesuai urutan kemunculan."""
    assets_dir = ep_path / "assets"
    seen: set[str] = set()
    seen_map_credit = False
    credits: list[dict] = []

    for sc in ep.get("scenes") or []:
        candidates = [sc.get("photo"), (sc.get("inset") or {}).get("photo")]
        for sh in sc.get("shots") or []:
            m = sh.get("map") or {}
            candidates.extend([
                sh.get("photo"),
                sh.get("video"),
                m.get("image"),
                m.get("bgPhoto"),
                m.get("revealPhoto"),
                (sh.get("evidence") or {}).get("photo"),
                (sh.get("quote") or {}).get("photo"),
            ])
        for fname in candidates:
            if not fname or fname in seen:
                continue
            seen.add(fname)
            cred_file = assets_dir / f"{fname}.credit.json"
            if cred_file.exists():
                data = json.loads(cred_file.read_text(encoding="utf-8"))
                if data.get("source") == MAP_CREDIT_SOURCE:
                    if seen_map_credit:
                        continue
                    seen_map_credit = True
                    credits.append({
                        "file": fname,
                        "source": MAP_CREDIT_SOURCE,
                        "title": "Peta Satelit",
                        "artist": "Esri, Maxar, Earthstar Geographics",
                        "license": MAP_CREDIT_SOURCE,
                    })
                    continue
                credits.append(data)
            else:
                credits.append({"file": fname, "source": "Lokal", "title": fname, "artist": "-", "license": "-"})
    return credits


def _normalize_tags(tags: list[str] | None, fallback: list[str]) -> list[str]:
    src = tags if tags else fallback
    out: list[str] = []
    for raw in src:
        t = raw.strip()
        if not t:
            continue
        if not t.startswith("#"):
            t = f"#{t}"
        if t not in out:
            out.append(t)
    return out


def _short_caption(ep: dict) -> str:
    rel = ep.get("release") or {}
    explicit = (rel.get("shortCaption") or "").strip()
    if explicit:
        return explicit
    summary = (rel.get("summary") or "").strip()
    if not summary:
        scenes = ep.get("scenes") or []
        summary = (scenes[0].get("narration") or ep.get("title") or "").strip() if scenes else ep.get("title", "")
    first = summary.split(". ")[0].strip()
    if not first.endswith((".", "!", "?")):
        first += "."
    if len(first) > 120:
        first = first[:117].rstrip() + "..."
    return first


def _format_poll_lines(closing: dict) -> list[str]:
    opts = closing.get("options") or []
    return [f"{idx}. {opt}" for idx, opt in enumerate(opts, start=1)]


def _format_poll_inline(closing: dict) -> str:
    opts = closing.get("options") or []
    return " · ".join(f"{idx}. {opt}" for idx, opt in enumerate(opts, start=1))


def _format_credit_line(c: dict) -> str:
    title = (c.get("title") or c.get("file") or "").replace("File:", "").strip()
    artist = (c.get("artist") or "-").strip()
    lic = (c.get("license") or "-").strip()
    source = (c.get("source") or "Arsip").strip()
    if source == MAP_CREDIT_SOURCE:
        return f"- {title} — {artist} ({MAP_CREDIT_SOURCE})"
    page = (c.get("page") or "").strip()
    base = f"- {title} — {artist} ({lic}, {source})"
    return f"{base} | {page}" if page else base


def _build_platform_texts(ep: dict, credits: list[dict]) -> dict[str, str]:
    rel = ep.get("release") or {}
    title = rel.get("publishTitle") or f"{ep['title']} | Sudut Lorong Sunyi"
    short_cap = _short_caption(ep)
    summary = (rel.get("summary") or short_cap).strip()
    schedule = rel.get("schedule") or DEFAULT_SCHEDULE

    hashtags = _normalize_tags(rel.get("hashtags"), DEFAULT_HASHTAGS)
    non_shorts = [t for t in hashtags if t.lower() != "#shorts"]
    tiktok_tags = _normalize_tags(rel.get("tiktokHashtags"), non_shorts)[:3]  # Keras: maks 3 hashtag di TikTok
    tiktok_tags = [t for t in tiktok_tags if t.lower() != "#shorts"][:3]
    yt_tags = hashtags[:6]
    ig_base = non_shorts or [t for t in DEFAULT_HASHTAGS if t.lower() != "#shorts"]
    ig_tags = (ig_base + ["#ReelsHoror"])[:5] if len(ig_base) < 4 else ig_base[:5]
    fb_tags = (non_shorts or [t for t in DEFAULT_HASHTAGS if t.lower() != "#shorts"])[:4]

    label = ep.get("label", "FAKTA × LEGENDA")
    sources = ep.get("sources") or []
    closing = ep.get("closing") or {}
    q_full = f"{closing.get('question', '')} {closing.get('questionAccent', '')}".strip()
    poll_lines = _format_poll_lines(closing)
    inline_poll = _format_poll_inline(closing)
    cta_text = closing.get("ctaText") or "Pilih nomornya di komentar."

    # 1. YouTube Shorts (Deskripsi terstruktur untuk sumber/kredit + Pinned Comment ringkas)
    sources_block = "\n".join(f"- {s}" for s in sources) if sources else "- (Belum ada sumber tercatat)"
    credits_block = "\n".join(_format_credit_line(c) for c in credits) if credits else "- -"
    yt_desc = "\n".join([
        summary,
        "",
        f"Label: {label}",
        "",
        "SUMBER RISET:",
        sources_block,
        "",
        "KREDIT VISUAL:",
        credits_block,
        "",
        f"DISCLAIMER: {DISCLAIMER_TEXT}",
        f"Tayang: {schedule} · @SudutLorongSunyi",
        "",
        " ".join(yt_tags),
    ])
    yt_pin = "\n".join([q_full, *poll_lines, cta_text])
    youtube_txt = "\n".join([
        "=== JUDUL YOUTUBE ===",
        title,
        "",
        "=== DESKRIPSI YOUTUBE ===",
        yt_desc,
        "",
        "=== PINNED COMMENT (POLLING) ===",
        yt_pin,
    ])

    # 2. TikTok (3 baris ringkas + maks 3 hashtag)
    tiktok_txt = "\n".join([
        short_cap,
        f"{q_full} {inline_poll} — pilih nomornya 👇",
        " ".join(tiktok_tags),
    ])

    # 3. Instagram Reels (maks 4 baris simpel)
    ig_lines = [
        short_cap,
        f"{q_full} {inline_poll} — tulis nomornya 👇",
    ]
    if "LEGENDA" in label.upper() or "KISAH" in label.upper():
        ig_lines.append("Catatan: bagian mitos disajikan sebagai cerita rakyat.")
    ig_lines.append(" ".join(ig_tags))
    instagram_txt = "\n".join(ig_lines)

    # 4. Facebook Reels / Page (3 baris diskusi langsung)
    short_sources = ", ".join(s.split("—")[0].strip() for s in sources[:3]) if sources else "Arsip riset"
    facebook_txt = "\n".join([
        f"{q_full} {inline_poll} — tulis di komentar.",
        f"Sumber resmi: {short_sources}.",
        " ".join(fb_tags),
    ])

    return {
        "title": title,
        "youtube": youtube_txt,
        "tiktok": tiktok_txt,
        "instagram": instagram_txt,
        "facebook": facebook_txt,
        "tiktok_hashtags": tiktok_tags,
    }


def generate_release_pack(ep_id: str) -> pathlib.Path:
    ep_path, ep = load_episode(ep_id)
    out_dir = ep_path / "out"
    cap_dir = out_dir / "captions"
    cap_dir.mkdir(parents=True, exist_ok=True)

    timings_file = ep_path / "timings.json"
    duration_sec = None
    if timings_file.exists():
        timings = json.loads(timings_file.read_text(encoding="utf-8"))
        duration_sec = timings.get("totalSec")

    credits = _collect_credits(ep_path, ep)
    texts = _build_platform_texts(ep, credits)

    for plat in ("youtube", "tiktok", "instagram", "facebook"):
        (cap_dir / f"{plat}.txt").write_text(texts[plat] + "\n", encoding="utf-8")

    # Inventaris file output video & thumbnail
    video_file = out_dir / f"{ep['id']}-final.mp4"
    video_info = (
        f"{video_file.name} ({video_file.stat().st_size / (1024 * 1024):.1f} MiB)"
        if video_file.exists()
        else f"{video_file.name} (belum dirender)"
    )
    thumbs = sorted(p.name for p in out_dir.glob("*.png"))

    md_lines = [
        f"# Paket Rilis — {ep['title']} (`{ep['id']}`)",
        "",
        f"- **Label:** `{ep.get('label', '-')}`",
        f"- **Durasi:** `{duration_sec} detik`" if duration_sec is not None else "- **Durasi:** `(timings.json belum tersedia)`",
        f"- **Video Final:** `{video_info}`",
        f"- **Thumbnail ({len(thumbs)} file):** " + (", ".join(f"`{t}`" for t in thumbs) if thumbs else "`(belum dibuat)`"),
        "- **File Caption Terpisah:** `out/captions/youtube.txt`, `tiktok.txt`, `instagram.txt`, `facebook.txt`",
        "",
        "---",
        "",
        "## 1. YouTube Shorts",
        "```text",
        texts["youtube"],
        "```",
        "",
        "## 2. TikTok (Maks 3 Hashtag)",
        "```text",
        texts["tiktok"],
        "```",
        "",
        "## 3. Instagram Reels",
        "```text",
        texts["instagram"],
        "```",
        "",
        "## 4. Facebook Reels / Page",
        "```text",
        texts["facebook"],
        "```",
        "",
    ]
    paket_md = out_dir / "paket-rilis.md"
    paket_md.write_text("\n".join(md_lines), encoding="utf-8")

    paket_json = out_dir / "paket-rilis.json"
    manifest = {
        "episodeId": ep["id"],
        "title": ep["title"],
        "publishTitle": texts["title"],
        "label": ep.get("label"),
        "durationSec": duration_sec,
        "video": str(video_file.name) if video_file.exists() else None,
        "thumbnails": thumbs,
        "sources": ep.get("sources") or [],
        "credits": credits,
        "captions": {
            "youtube": texts["youtube"],
            "tiktok": texts["tiktok"],
            "instagram": texts["instagram"],
            "facebook": texts["facebook"],
        },
    }
    paket_json.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Paket rilis & caption 4 platform tersimpan di: {out_dir}")
    return paket_md


def main() -> None:
    ap = argparse.ArgumentParser(description="Buat paket output rilis (video info, thumbnail, caption 4 platform)")
    ap.add_argument("episode", help="ID episode, mis. ep07-gunungsalak")
    args = ap.parse_args()
    generate_release_pack(args.episode)


if __name__ == "__main__":
    main()
