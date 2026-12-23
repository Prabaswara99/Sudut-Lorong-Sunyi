#!/usr/bin/env python3
"""Transkrip audio_final.m4a via whisper.cpp (Remotion) + alignment kata ke naskah tampilan."""
import argparse
import difflib
import json
import os
import pathlib
import re

from common import STUDIO_DIR, find_ffmpeg, load_env, load_episode, run_cmd


def _norm(tok: str) -> str:
    return re.sub(r"[^0-9a-zà-ÿ']", "", tok.lower())


def _crosses_scene_boundary(a_end_ms: int, b_start_ms: int, bounds_ms: list[int]) -> bool:
    return any(a_end_ms <= b <= b_start_ms or abs(b_start_ms - b) < 120 for b in bounds_ms)


def _merge_orphan_pages(pages: list[list[dict]], bounds_ms: list[int]) -> list[list[dict]]:
    """Gabungkan halaman 1-kata yatim ke halaman tetangga bila jeda dan durasi aman."""
    if len(pages) <= 1:
        return pages
    merged: list[list[dict]] = []
    i = 0
    while i < len(pages):
        p = pages[i]
        if len(p) == 1:
            if merged:
                prev = merged[-1]
                if (
                    len(prev) + 1 <= 5
                    and p[0]["startMs"] - prev[-1]["endMs"] < 450
                    and p[0]["endMs"] - prev[0]["startMs"] <= 2200
                    and not _crosses_scene_boundary(prev[-1]["endMs"], p[0]["startMs"], bounds_ms)
                ):
                    merged[-1] = prev + p
                    i += 1
                    continue
            if i + 1 < len(pages):
                nxt = pages[i + 1]
                if (
                    len(nxt) + 1 <= 5
                    and nxt[0]["startMs"] - p[-1]["endMs"] < 450
                    and nxt[-1]["endMs"] - p[0]["startMs"] <= 2200
                    and not _crosses_scene_boundary(p[-1]["endMs"], nxt[0]["startMs"], bounds_ms)
                ):
                    pages[i + 1] = p + nxt
                    i += 1
                    continue
        merged.append(p)
        i += 1
    return merged


def _srt_time(ms: int) -> str:
    return f"{ms // 3600000:02d}:{(ms // 60000) % 60:02d}:{(ms // 1000) % 60:02d},{ms % 1000:03d}"


def build_captions(ep_id: str, max_words: int = 4, max_dur_ms: int = 1750, force_whisper: bool = False) -> dict:
    load_env()
    ep_path, ep = load_episode(ep_id)
    audio_file = ep_path / "audio" / "audio_final.wav"
    if not audio_file.exists():
        raise FileNotFoundError(f"audio_final.wav belum ada di {audio_file}")

    whisper_json = ep_path / "audio" / "whisper_raw.json"
    stale = (not whisper_json.exists()) or (audio_file.stat().st_mtime > whisper_json.stat().st_mtime)
    if force_whisper or stale:
        ffmpeg = find_ffmpeg()
        wav_16k = ep_path / "audio" / "audio_16k.wav"
        run_cmd([ffmpeg, "-y", "-v", "error", "-i", str(audio_file), "-ar", "16000", "-ac", "1", str(wav_16k)])
        model = os.environ.get("SLS_WHISPER_MODEL", "small")
        run_cmd(
            ["node", str(STUDIO_DIR / "scripts" / "transcribe.mjs"), str(wav_16k), str(whisper_json), model],
            cwd=STUDIO_DIR,
        )

    wdata = json.loads(whisper_json.read_text(encoding="utf-8"))
    wtokens = []
    for cap in wdata.get("captions", []):
        txt = (cap.get("text") or "").strip()
        if txt:
            wtokens.append({
                "text": txt,
                "startMs": int(cap["startMs"]),
                "endMs": max(int(cap["endMs"]), int(cap["startMs"]) + 80),
            })

    # Gabungkan narasi dari semua scene
    script_words = []
    for sc in ep["scenes"]:
        script_words.extend(sc["narration"].split())

    sm = difflib.SequenceMatcher(
        a=[_norm(w["text"]) for w in wtokens],
        b=[_norm(s) for s in script_words],
        autojunk=False,
    )
    timed = [None] * len(script_words)
    approx_flags = [False] * len(script_words)
    exact = 0

    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal" or (tag == "replace" and (i2 - i1) == (j2 - j1)):
            for k in range(j2 - j1):
                timed[j1 + k] = (wtokens[i1 + k]["startMs"], wtokens[i1 + k]["endMs"])
                exact += 1
        elif tag in ("replace", "insert", "delete") and j2 > j1:
            for j in range(j1, j2):
                approx_flags[j] = True
            if i2 > i1:
                t0, t1 = wtokens[i1]["startMs"], wtokens[i2 - 1]["endMs"]
            elif i1 < len(wtokens):
                t0 = t1 = wtokens[i1]["startMs"]
            else:
                t0 = t1 = wtokens[-1]["endMs"] if wtokens else 0
            total_ch = sum(len(script_words[j]) for j in range(j1, j2)) or 1
            cur = float(t0)
            for j in range(j1, j2):
                share = (t1 - t0) * len(script_words[j]) / total_ch
                timed[j] = (int(round(cur)), int(round(cur + share)))
                cur += share

    for j, t in enumerate(timed):
        if t is None:
            prev = timed[j - 1][1] if j and timed[j - 1] else 0
            timed[j] = (prev, prev + 300)
            approx_flags[j] = True

    words = [
        {
            "text": script_words[j],
            "startMs": timed[j][0],
            "endMs": max(timed[j][1], timed[j][0] + 90),
            "approx": approx_flags[j],
        }
        for j in range(len(script_words))
    ]

    # Batas scene dari timings.json
    timings_file = ep_path / "timings.json"
    bounds_ms = []
    if timings_file.exists():
        tdata = json.loads(timings_file.read_text(encoding="utf-8"))
        bounds_ms = [int(round(sc["startSec"] * 1000)) for sc in tdata["scenes"][1:]]

    pages, cur = [], []
    for w in words:
        brk = False
        if cur:
            if any(abs(w["startMs"] - b) < 450 and w["startMs"] >= b - 50 for b in bounds_ms) and (
                w["startMs"] > cur[0]["startMs"] + 300
            ):
                brk = True
            if len(cur) >= max_words:
                brk = True
            if w["endMs"] - cur[0]["startMs"] > max_dur_ms:
                brk = True
            if w["startMs"] - cur[-1]["endMs"] > 450:
                brk = True
            if cur[-1]["text"].rstrip().endswith((".", "!", "?", "—")):
                brk = True
        if brk:
            pages.append(cur)
            cur = []
        cur.append(w)
    if cur:
        pages.append(cur)

    pages = _merge_orphan_pages(pages, bounds_ms)

    out_pages = []
    for idx, p in enumerate(pages):
        end_ms = p[-1]["endMs"] + 120
        if idx + 1 < len(pages):
            end_ms = min(end_ms, pages[idx + 1][0]["startMs"] - 30)
        out_pages.append({
            "startMs": p[0]["startMs"],
            "endMs": max(p[0]["startMs"] + 150, end_ms),
            "text": " ".join(w["text"] for w in p),
            "words": p,
        })

    exact_pct = round(exact * 100 / max(len(script_words), 1), 1)
    (ep_path / "captions.json").write_text(
        json.dumps(out_pages, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    srt_lines = []
    for idx, p in enumerate(out_pages, 1):
        srt_lines.append(f"{idx}\n{_srt_time(p['startMs'])} --> {_srt_time(p['endMs'])}\n{p['text']}\n")
    (ep_path / "captions.srt").write_text("\n".join(srt_lines), encoding="utf-8")

    stats = {"totalWords": len(script_words), "exactWords": exact, "exactPct": exact_pct, "pages": len(out_pages)}
    print(f"[OK] Captions: {len(out_pages)} halaman | exact align {exact}/{len(script_words)} ({exact_pct}%)")
    return stats


def main() -> None:
    assert _merge_orphan_pages(
        [
            [{"text": "a", "startMs": 0, "endMs": 200}, {"text": "b", "startMs": 220, "endMs": 450}],
            [{"text": "c", "startMs": 500, "endMs": 700}],
        ],
        [],
    ) == [[{"text": "a", "startMs": 0, "endMs": 200}, {"text": "b", "startMs": 220, "endMs": 450}, {"text": "c", "startMs": 500, "endMs": 700}]]
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", help="ID episode, mis. ep07-gunungsalak")
    ap.add_argument("--force", action="store_true", help="Jalankan ulang Whisper walau whisper_raw.json sudah ada")
    args = ap.parse_args()
    build_captions(args.episode, force_whisper=args.force)


if __name__ == "__main__":
    main()
