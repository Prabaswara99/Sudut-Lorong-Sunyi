#!/usr/bin/env python3
"""Stage aset ke studio/public, bangun props.json, jalankan QA Gate, lalu render/preview/QC via Remotion."""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

from common import SHARED_DIR, STUDIO_DIR, find_ffmpeg, load_env, load_episode, run_cmd
from qa_gate import run_qa


def _remotion_bin() -> str:
    exe = "remotion.cmd" if os.name == "nt" else "remotion"
    local = STUDIO_DIR / "node_modules" / ".bin" / exe
    if local.exists():
        return str(local)
    return shutil.which("remotion") or str(local)


def stage_public_assets(ep_path: pathlib.Path) -> None:
    pub = STUDIO_DIR / "public"
    pub_shared = pub / "shared"
    pub_ep = pub / "episode"

    if pub_shared.exists():
        shutil.rmtree(pub_shared)
    if pub_ep.exists():
        shutil.rmtree(pub_ep)

    shutil.copytree(SHARED_DIR / "fonts", pub_shared / "fonts")
    shutil.copytree(SHARED_DIR / "branding", pub_shared / "branding")
    if (SHARED_DIR / "audio").exists():
        shutil.copytree(SHARED_DIR / "audio", pub_shared / "audio")
    shutil.copytree(ep_path / "assets", pub_ep)

    audio_src = ep_path / "audio" / "audio_final.wav"
    if audio_src.exists():
        shutil.copy2(audio_src, pub_ep / "audio_final.wav")


def build_props(ep_path: pathlib.Path, ep: dict) -> pathlib.Path:
    timings_file = ep_path / "timings.json"
    captions_file = ep_path / "captions.json"
    if not timings_file.exists():
        raise FileNotFoundError(f"timings.json belum ada di {ep_path}")
    timings = json.loads(timings_file.read_text(encoding="utf-8"))
    captions = json.loads(captions_file.read_text(encoding="utf-8")) if captions_file.exists() else []

    props = {
        "id": ep["id"],
        "title": ep["title"],
        "format": ep.get("format", "standard"),
        "label": ep["label"],
        "maxDurationSec": ep.get("maxDurationSec", 75),
        "audio": {
            "voice": (ep.get("audio") or {}).get("voice", "Algenib"),
            "model": (ep.get("audio") or {}).get("model", "gemini-3.1-flash-tts-preview"),
            "finalAudioPath": "episode/audio_final.wav" if (ep_path / "audio" / "audio_final.wav").exists() else "",
            "enableSfx": (ep.get("audio") or {}).get("enableSfx", True),
        },
        "sources": ep.get("sources", []),
        "scenes": ep["scenes"],
        "closing": ep["closing"],
        "timings": timings,
        "captions": captions,
    }
    out_dir = ep_path / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    props_path = out_dir / "props.json"
    props_path.write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    return props_path


def generate_qc_sheet(ep_id: str, mp4_path: pathlib.Path | None = None) -> pathlib.Path:
    """Ekstrak frame representatif tiap scene/shot dari MP4 menjadi grid 3 kolom (out/qc-sheet.jpg)."""
    ep_path, ep = load_episode(ep_id)
    out_dir = ep_path / "out"
    if mp4_path is None:
        final_mp4 = out_dir / f"{ep['id']}-final.mp4"
        draft_mp4 = out_dir / f"{ep['id']}-draft.mp4"
        mp4_path = final_mp4 if final_mp4.exists() else draft_mp4
    if not mp4_path.exists():
        raise FileNotFoundError(f"File video tidak ditemukan untuk QC: {mp4_path}")

    timings_file = ep_path / "timings.json"
    if not timings_file.exists():
        raise FileNotFoundError(f"timings.json belum ada di {ep_path}")
    timings = json.loads(timings_file.read_text(encoding="utf-8"))
    tmap = {s["id"]: s for s in timings.get("scenes", [])}
    total_sec = float(timings.get("totalSec", 0))

    samples: list[tuple[str, float]] = []
    for sc in ep.get("scenes") or []:
        t = tmap.get(sc["id"])
        if not t:
            continue
        s0 = float(t["startSec"])
        dur = float(t["durationSec"])
        shots = sc.get("shots") or []
        if len(shots) <= 1:
            samples.append((sc["id"], round(s0 + dur * 0.5, 2)))
        else:
            ratios = [float(sh.get("durationRatio") or (1.0 / len(shots))) for sh in shots]
            rsum = sum(ratios) or 1.0
            cur = s0
            for idx, r in enumerate(ratios, start=1):
                sd = dur * (r / rsum)
                samples.append((f"{sc['id']}#{idx}", round(cur + sd * 0.5, 2)))
                cur += sd

    # Batasi maksimal 12 sampel yang merata agar grid ringkas
    if len(samples) > 12:
        step = len(samples) / 12.0
        samples = [samples[int(i * step)] for i in range(12)]
    samples = [(lbl, max(0.1, min(total_sec - 0.1, ts))) for lbl, ts in samples]

    ffmpeg = find_ffmpeg()
    tile_w, tile_h = 360, 640
    cols = 3
    rows = max(1, (len(samples) + cols - 1) // cols)
    pad = 16
    sheet = Image.new("RGB", (cols * tile_w + (cols + 1) * pad, rows * tile_h + (rows + 1) * pad), (12, 14, 17))
    font_path = SHARED_DIR / "fonts" / "BarlowCondensed-SemiBold.ttf"
    font = ImageFont.truetype(str(font_path), 24) if font_path.exists() else ImageFont.load_default()

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        for idx, (lbl, ts) in enumerate(samples):
            frame_jpg = tmp / f"f_{idx:02d}.jpg"
            run_cmd([ffmpeg, "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(mp4_path), "-frames:v", "1", str(frame_jpg)])
            if not frame_jpg.exists():
                continue
            tile = Image.open(frame_jpg).convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
            d = ImageDraw.Draw(tile)
            d.rectangle([0, 0, tile_w, 34], fill=(8, 10, 12))
            d.rectangle([0, 34, tile_w, 37], fill=(255, 140, 26))
            d.text((10, 5), f"{lbl.upper()} · {ts:.1f}s", font=font, fill=(244, 241, 234))
            r_idx, c_idx = divmod(idx, cols)
            sheet.paste(tile, (pad + c_idx * (tile_w + pad), pad + r_idx * (tile_h + pad)))

    qc_path = out_dir / "qc-sheet.jpg"
    sheet.save(qc_path, format="JPEG", quality=88)
    print(f"[OK] QC contact sheet tersimpan: {qc_path} ({len(samples)} frame)")
    return qc_path


def render_episode(
    ep_id: str,
    skip_qa: bool = False,
    preview: bool = False,
    draft: bool = False,
) -> pathlib.Path | None:
    load_env()
    ep_path, ep = load_episode(ep_id)
    if not skip_qa and not preview:
        if not run_qa(ep_id):
            raise SystemExit("Render dibatalkan karena QA Gate gagal.")

    stage_public_assets(ep_path)
    props_path = build_props(ep_path, ep)
    remotion = _remotion_bin()

    if preview:
        print(f"[PREVIEW] Membuka Remotion Studio untuk {ep_id}...")
        subprocess.run(
            [remotion, "studio", "src/index.ts", "--props", str(props_path)],
            cwd=str(STUDIO_DIR),
            check=True,
        )
        return None

    suffix = "draft" if draft else "final"
    out_mp4 = ep_path / "out" / f"{ep['id']}-{suffix}.mp4"
    concurrency = os.environ.get("SLS_RENDER_CONCURRENCY", "2")
    crf = "26" if draft else os.environ.get("SLS_RENDER_CRF", "22")
    cmd = [
        remotion,
        "render",
        "src/index.ts",
        "SudutLorongSunyi",
        str(out_mp4),
        "--props",
        str(props_path),
        "--concurrency",
        str(concurrency),
        "--crf",
        str(crf),
        "--pixel-format",
        "yuv420p",
        "--color-space",
        "bt709",
        "--audio-bitrate",
        "192k",
    ]
    if draft:
        cmd.extend(["--scale", "0.5"])

    print(f"[RENDER] {ep_id} -> {out_mp4.name} (mode={suffix}, concurrency={concurrency}, crf={crf})")
    subprocess.run(cmd, cwd=str(STUDIO_DIR), check=True)
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[DONE] Video {suffix}: {out_mp4} ({size_mb:.1f} MB)")
    return out_mp4


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", help="ID episode, mis. ep07-gunungsalak")
    ap.add_argument("--skip-qa", action="store_true")
    ap.add_argument("--preview", action="store_true", help="Buka Remotion Studio di browser")
    ap.add_argument("--draft", action="store_true", help="Render cepat resolusi 50%% (out/<id>-draft.mp4)")
    ap.add_argument("--qc", action="store_true", help="Buat out/qc-sheet.jpg dari MP4 hasil render")
    args = ap.parse_args()
    mp4 = None
    if args.draft or args.preview or not args.qc:
        mp4 = render_episode(args.episode, skip_qa=args.skip_qa, preview=args.preview, draft=args.draft)
    if args.qc:
        generate_qc_sheet(args.episode, mp4_path=mp4)


if __name__ == "__main__":
    main()
