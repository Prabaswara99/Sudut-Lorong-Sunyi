#!/usr/bin/env python3
"""QA Gate otomatis sesuai standar produksi Sudut Lorong Sunyi v3.5."""
import argparse
import json
import re
import sys

from PIL import Image

from common import load_episode, resolve_bgm_path

PLACEHOLDER_SOURCE_MARKERS = ("isi url", "todo", "tba", "sumber 1", "sumber 2", "ganti dengan")
VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv"}


def _norm_word(w: str) -> str:
    return re.sub(r"[^0-9a-zà-ÿ']", "", w.lower())


def _phrase_in_words(phrase: str, words: list[dict]) -> bool:
    target = [_norm_word(t) for t in phrase.split() if _norm_word(t)]
    if not target or len(words) < len(target):
        return False
    normed = [_norm_word(w.get("text", "")) for w in words]
    for i in range(len(normed) - len(target) + 1):
        if normed[i : i + len(target)] == target:
            return True
    return False


def run_qa(ep_id: str) -> bool:
    ep_path, ep = load_episode(ep_id)
    errors: list[str] = []
    warnings: list[str] = []

    label = ep.get("label", "")
    max_dur = float(ep.get("maxDurationSec", 75))
    scenes = ep.get("scenes", [])
    sources = ep.get("sources", [])

    # 1. Cek durasi dari timings.json
    timings_path = ep_path / "timings.json"
    timings_by_id: dict[str, dict] = {}
    timings_scenes_list: list[dict] = []
    total_sec = 0.0
    if not timings_path.exists():
        errors.append("timings.json belum ada (jalankan mix_audio.py dulu).")
    else:
        timings = json.loads(timings_path.read_text(encoding="utf-8"))
        timings_scenes_list = timings.get("scenes", [])
        timings_by_id = {s["id"]: s for s in timings_scenes_list}
        total_sec = float(timings.get("totalSec", 0))
        if total_sec > max_dur:
            errors.append(f"Durasi {total_sec:.2f}s melewati gerbang keras {max_dur}s.")
        elif total_sec < 45:
            warnings.append(f"Durasi {total_sec:.2f}s sangat pendek (<45s) untuk target 60-85s.")

    # 2. Cek struktur hook, jumlah kata, & tempo bicara (WPM)
    if not scenes or scenes[0].get("type") != "hook":
        errors.append("Scene pertama wajib bertipe 'hook'.")
    else:
        hook_text = scenes[0].get("narration", "").strip()
        if not hook_text.endswith("?"):
            warnings.append("Hook disarankan berbentuk kalimat pertanyaan misteri (berakhir '?').")

    total_words = sum(len(sc.get("narration", "").split()) for sc in scenes)
    if total_words > 260:
        warnings.append(f"Total kata ({total_words}) cukup padat (ideal 140-220 kata untuk 60-90s).")
    vo_total = sum(float(s.get("voDurationSec", 0)) for s in timings_scenes_list)
    if vo_total > 0:
        wpm = total_words / (vo_total / 60.0)
        if wpm < 125:
            warnings.append(
                f"Tempo VO cukup lambat ({wpm:.0f} WPM < 125); pertimbangkan audio.voSpeed 1.05-1.08 atau perketat ritme skrip."
            )
        elif wpm > 180:
            warnings.append(f"Tempo VO terlalu cepat ({wpm:.0f} WPM > 180); berisiko kurang jelas.")

    # 3. Cek label vs kata terlarang + badge bebas istilah skrip ("BEAT 1/2")
    all_narration = " ".join(sc.get("narration", "") for sc in scenes).lower()
    if label == "LEGENDA":
        for bad in ("kisah nyata", "fakta sejarah", "terbukti nyata"):
            if bad in all_narration:
                errors.append(f"Label LEGENDA dilarang mengandung frasa '{bad}'.")
    elif label == "FAKTA":
        for hedge in ("konon", "katanya", "warga percaya", "dipercaya"):
            if re.search(rf"\b{re.escape(hedge)}\b", all_narration):
                errors.append(f"Label FAKTA murni dilarang memakai penanda ragu '{hedge}'.")

    for sc in scenes:
        badge = sc.get("badge") or ""
        if re.search(r"\bBEAT\s*\d+\b", badge, flags=re.IGNORECASE):
            errors.append(f"Badge scene '{sc.get('id')}' masih mengandung istilah skrip '{badge}' (hapus 'BEAT N').")

    # 4. Cek aset foto + .credit.json + resolusi & rasio aspek
    assets_dir = ep_path / "assets"
    checked_photos: set[str] = set()
    photo_dims: dict[str, tuple[int, int]] = {}
    for sc in scenes:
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
        for asset_key in candidates:
            if not asset_key or asset_key in checked_photos:
                continue
            checked_photos.add(asset_key)
            asset_file = assets_dir / asset_key
            cred = assets_dir / f"{asset_key}.credit.json"
            if not asset_file.exists():
                errors.append(f"Aset hilang: assets/{asset_key}")
            elif asset_file.suffix.lower() not in VIDEO_EXTS:
                try:
                    with Image.open(asset_file) as im:
                        w, h = im.size
                        photo_dims[asset_key] = (w, h)
                        if w < 800:
                            warnings.append(f"Resolusi foto rendah ({w}x{h}): assets/{asset_key} (<800px).")
                except Exception as exc:
                    errors.append(f"Gagal membaca gambar assets/{asset_key}: {exc}")
            if not cred.exists():
                errors.append(f"Kredit lisensi hilang: assets/{asset_key}.credit.json")

        for sh_idx, sh in enumerate(sc.get("shots") or [], start=1):
            if sh.get("type") == "photo":
                pkey = sh.get("photo") or sc.get("photo")
                fstyle = sh.get("frameStyle", "cover")
                if pkey and pkey in photo_dims and fstyle == "cover":
                    w, h = photo_dims[pkey]
                    if h > 0 and (w / h) > 1.45 and not (sh.get("photoPos") or sc.get("photoPos")):
                        warnings.append(
                            f"Shot {sc.get('id')}#{sh_idx} memakai foto lanskap ({w}x{h}) dengan cover tanpa photoPos — pertimbangkan frameStyle='archival'."
                        )

    # 5. Cek audio.bgmPreset / file BGM & daftar sumber
    try:
        bgm_path = resolve_bgm_path(ep.get("audio"))
        if not bgm_path.exists():
            errors.append(f"File BGM tidak ditemukan: {bgm_path}")
    except ValueError as exc:
        errors.append(str(exc))

    if not sources:
        errors.append("Daftar 'sources' di episode.json kosong (wajib diisi untuk semua label).")
    else:
        for src in sources:
            low = src.lower()
            if any(marker in low for marker in PLACEHOLDER_SOURCE_MARKERS):
                errors.append(f"Daftar 'sources' masih berisi placeholder: '{src}'.")

    # 6. Cek panjang judul YouTube & closing CTA
    pub_title = ((ep.get("release") or {}).get("publishTitle") or "").strip()
    if len(pub_title) > 65:
        warnings.append(f"Judul YouTube terlalu panjang ({len(pub_title)} karakter > 65); berisiko terpotong di HP.")

    closing = ep.get("closing") or {}
    opts = closing.get("options") or []
    if len(opts) < 2 or len(opts) > 4:
        errors.append("Closing options harus berisi 2-4 pilihan.")
    if "sudut lorong sunyi" not in (closing.get("ctaText") or "").lower():
        errors.append("CTA closing wajib menyebut 'Sudut Lorong Sunyi'.")

    # 7. Cek format khusus adaptasi (Uji Legenda & Malam-demi-Malam)
    fmt = ep.get("format", "standard")
    badges = " ".join((sc.get("badge") or "").upper() for sc in scenes)
    if fmt == "uji_legenda":
        for step_tag in ("KLAIM", "CERITA", "CATATAN"):
            if step_tag not in badges:
                warnings.append(f"Format uji_legenda disarankan memiliki badge anak tangga '{step_tag}'.")
    elif fmt == "malam_demi_malam":
        if "MALAM" not in badges or "malam" not in all_narration:
            errors.append("Format malam_demi_malam wajib mencantumkan penanda MALAM di badge dan narasi.")

    # 8. Cek alignment captions & validasi startPhrase
    cap_path = ep_path / "captions.json"
    if cap_path.exists():
        pages = json.loads(cap_path.read_text(encoding="utf-8"))
        words = [w for p in pages for w in p.get("words", [])]
        approx = sum(1 for w in words if w.get("approx"))
        if words and (approx / len(words)) > 0.25:
            warnings.append(f"Rasio kata approx di caption cukup tinggi: {approx}/{len(words)}.")

        if pages and total_sec > 0:
            last_cap_sec = max(int(p.get("endMs", 0)) for p in pages) / 1000.0
            if last_cap_sec > total_sec + 0.6 or (total_sec - last_cap_sec) > 2.5:
                errors.append(
                    f"captions.json tidak sinkron dengan audio/timings.json (caption akhir {last_cap_sec:.2f}s vs audio {total_sec:.2f}s) — jalankan align_captions.py --force."
                )

        for sc in scenes:
            sid = sc.get("id", "")
            t = timings_by_id.get(sid)
            if not t:
                continue
            s_ms = float(t["startSec"]) * 1000.0 - 150.0
            e_ms = (float(t["startSec"]) + float(t["durationSec"])) * 1000.0 - 200.0
            scene_words = [w for w in words if w["endMs"] >= s_ms and w["startMs"] <= e_ms]
            for sh_idx, sh in enumerate(sc.get("shots") or [], start=1):
                if sh_idx == 1:
                    continue
                phrase = (sh.get("startPhrase") or "").strip()
                if phrase and not _phrase_in_words(phrase, scene_words):
                    errors.append(
                        f"startPhrase '{phrase}' pada {sid}#{sh_idx} tidak ditemukan di captions.json dalam rentang scene."
                    )

    print(f"=== QA REPORT: {ep_id} ({label}) ===")
    for w in warnings:
        print(f"  [WARN] {w}")
    for e in errors:
        print(f"  [FAIL] {e}")

    if errors:
        print(f"QA RESULT: FAIL ({len(errors)} error, {len(warnings)} warning)")
        return False
    print(f"QA RESULT: PASS (0 error, {len(warnings)} warning)")
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", help="ID episode, mis. ep07-gunungsalak")
    args = ap.parse_args()
    if not run_qa(args.episode):
        sys.exit(1)


if __name__ == "__main__":
    main()
