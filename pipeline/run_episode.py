#!/usr/bin/env python3
"""Orkestrator utama Sudut Lorong Sunyi v2 (Windows & Linux VM)."""
import argparse
import sys

from align_captions import build_captions
from fetch_map import generate_episode_maps
from fetch_media import verify_episode_assets
from generate_vo import generate_episode_vo
from make_release_pack import generate_release_pack
from make_thumbs import generate_thumbnails
from mix_audio import mix_episode_audio
from qa_gate import run_qa
from render import generate_qc_sheet, render_episode


def main() -> None:
    ap = argparse.ArgumentParser(description="Pipeline Produksi Video Sudut Lorong Sunyi (Remotion)")
    ap.add_argument("episode", help="Nama folder episode di episodes/, mis. ep07-gunungsalak")
    ap.add_argument(
        "--step",
        choices=["all", "assets", "vo", "mix", "captions", "qa", "thumbs", "preview", "render", "qc", "release"],
        default="all",
        help="Tahap yang ingin dijalankan",
    )
    ap.add_argument("--force", action="store_true", help="Paksa regenerasi VO / Whisper")
    ap.add_argument("--skip-qa", action="store_true", help="Lewati QA Gate saat render")
    ap.add_argument("--draft", action="store_true", help="Render cepat resolusi 50%% (out/<id>-draft.mp4)")
    args = ap.parse_args()

    ep = args.episode
    step = args.step

    if step == "assets":
        generate_episode_maps(ep, force=args.force)
        verify_episode_assets(ep)
    elif step == "vo":
        generate_episode_vo(ep, force=args.force)
    elif step == "mix":
        mix_episode_audio(ep)
    elif step == "captions":
        build_captions(ep, force_whisper=args.force)
    elif step == "qa":
        if not run_qa(ep):
            sys.exit(1)
    elif step == "thumbs":
        generate_thumbnails(ep)
    elif step == "preview":
        render_episode(ep, preview=True)
    elif step == "render":
        render_episode(ep, skip_qa=args.skip_qa, draft=args.draft)
    elif step == "qc":
        generate_qc_sheet(ep)
    elif step == "release":
        generate_release_pack(ep)
    elif step == "all":
        generate_episode_maps(ep, force=args.force)
        verify_episode_assets(ep)
        generate_episode_vo(ep, force=args.force)
        mix_episode_audio(ep)
        build_captions(ep, force_whisper=args.force)
        generate_thumbnails(ep)
        render_episode(ep, skip_qa=args.skip_qa)
        generate_release_pack(ep)


if __name__ == "__main__":
    main()
