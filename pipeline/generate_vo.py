#!/usr/bin/env python3
"""Generate Voiceover per scene memakai Gemini TTS REST API (1 model & 1 voice per episode)."""
import argparse
import base64
import json
import os
import pathlib
import time
import urllib.error
import urllib.request
import wave

from common import find_ffmpeg, load_env, load_episode, normalize_tts_text, run_cmd

DEFAULT_STYLE = (
    "Narator dokumenter misteri berbahasa Indonesia: pertahankan satu karakter suara bariton rendah "
    "yang tenang, dingin, datar terkendali, dan konsisten di seluruh segmen (~145 kata/menit), "
    "tanpa nada penyiar berita heboh dan tanpa dramatisasi berlebihan."
)

SCENE_STYLE_PRESETS = {
    "hook": (
        f"{DEFAULT_STYLE} Buka lugas dan langsung pada pertanyaan misteri dengan penekanan halus, "
        "tanpa menaikkan nada terlalu tinggi."
    ),
    "context": (
        f"{DEFAULT_STYLE} Sampaikan lokasi dan data awal dengan ritme mantap serta jeda antarkalimat singkat."
    ),
    "beat": (
        f"{DEFAULT_STYLE} Sampaikan kronologi dan detail angka secara jernih dan mengalir stabil, tidak teatrikal."
    ),
    "climax": (
        f"{DEFAULT_STYLE} Sedikit lebih tegas dan tertahan pada fakta puncak, tetap pada tempo stabil "
        "tanpa melambatkan ucapan secara ekstrem."
    ),
    "close": (
        f"{DEFAULT_STYLE} Tutup singkat dan menyatu dengan nada sebelumnya, tanpa berubah menjadi nada pengumuman."
    ),
}


def resolve_scene_style(sc: dict, global_style: str | None) -> str:
    """Resolve vocal acting style with precedence: scene.voStyle > global + preset > preset."""
    if sc.get("voStyle"):
        return str(sc["voStyle"])
    preset = SCENE_STYLE_PRESETS.get(sc.get("type", ""), DEFAULT_STYLE)
    if global_style:
        return f"{global_style} {preset}"
    return preset


def _write_pcm_wav(pcm_bytes: bytes, dest_wav: pathlib.Path, rate: int = 24000) -> None:
    with wave.open(str(dest_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(pcm_bytes)


def _call_gemini_tts(text: str, style: str, model: str, voice: str, api_key: str) -> tuple[bytes, str]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    prompt = f"{style}\n\nTeks narasi:\n{text}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {"voiceName": voice}
                }
            },
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        body = json.loads(resp.read().decode("utf-8"))

    candidates = body.get("candidates") or []
    for cand in candidates:
        for part in (cand.get("content") or {}).get("parts") or []:
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                raw = base64.b64decode(inline["data"])
                mime = inline.get("mimeType") or inline.get("mime_type") or "audio/L16;rate=24000"
                return raw, mime
    raise RuntimeError(f"Respon Gemini TTS tidak berisi audio: {json.dumps(body)[:400]}")


def _save_audio_from_response(raw: bytes, mime: str, dest_wav: pathlib.Path) -> None:
    if "l16" in mime.lower() or "pcm" in mime.lower():
        rate = 24000
        if "rate=" in mime:
            try:
                rate = int(mime.split("rate=")[1].split(";")[0])
            except ValueError:
                pass
        _write_pcm_wav(raw, dest_wav, rate=rate)
        return
    tmp = dest_wav.with_suffix(".raw_audio")
    tmp.write_bytes(raw)
    ffmpeg = find_ffmpeg()
    run_cmd([ffmpeg, "-y", "-v", "error", "-i", str(tmp), "-ar", "48000", "-ac", "1", str(dest_wav)])
    tmp.unlink(missing_ok=True)


def generate_episode_vo(ep_id: str, force: bool = False, retry_wait: int = 45, max_retries: int = 6) -> None:
    load_env()
    ep_path, ep = load_episode(ep_id)
    vo_dir = ep_path / "audio" / "vo"
    vo_dir.mkdir(parents=True, exist_ok=True)

    audio_cfg = ep.get("audio") or {}
    model = audio_cfg.get("model") or os.environ.get("SLS_TTS_MODEL", "gemini-3.1-flash-tts-preview")
    voice = audio_cfg.get("voice") or os.environ.get("SLS_TTS_VOICE", "Algenib")
    global_style = audio_cfg.get("style")

    keys = [k for k in [os.environ.get("GEMINI_API_KEY", ""), os.environ.get("GEMINI_API_KEY_BACKUP", "")] if k]
    if not keys:
        raise RuntimeError(
            "GEMINI_API_KEY belum diisi. Salin .env.example menjadi .env lalu isi GEMINI_API_KEY."
        )

    for idx, sc in enumerate(ep["scenes"], start=1):
        sid = sc["id"]
        stype = sc.get("type", "default")
        style = resolve_scene_style(sc, global_style)
        out_wav = vo_dir / f"{idx:02d}_{sid}.wav"
        txt_file = vo_dir / f"{idx:02d}_{sid}.txt"
        tts_text = sc.get("ttsText") or normalize_tts_text(sc["narration"])
        txt_file.write_text(tts_text, encoding="utf-8")

        if out_wav.exists() and out_wav.stat().st_size > 1000 and not force:
            print(f"[SKIP] {out_wav.name} sudah ada")
            continue

        print(f"[TTS] {out_wav.name} (type={stype}, model={model}, voice={voice}) -> {tts_text[:70]}...")
        ok = False
        for attempt in range(1, max_retries + 1):
            key = keys[(attempt - 1) % len(keys)]
            try:
                raw, mime = _call_gemini_tts(tts_text, style, model, voice, key)
                _save_audio_from_response(raw, mime, out_wav)
                print(f"[OK] {out_wav.name} ({out_wav.stat().st_size // 1024} KB)")
                ok = True
                break
            except urllib.error.HTTPError as err:
                msg = err.read().decode("utf-8", errors="ignore")[:250]
                print(f"  [attempt {attempt}/{max_retries}] HTTP {err.code}: {msg}")
            except Exception as exc:
                print(f"  [attempt {attempt}/{max_retries}] Error: {exc}")
            if attempt < max_retries:
                time.sleep(retry_wait)

        if not ok:
            raise RuntimeError(f"Gagal menghasilkan VO untuk scene '{sid}' setelah {max_retries} percobaan.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", help="ID episode, mis. ep07-gunungsalak")
    ap.add_argument("--force", action="store_true", help="Rekam ulang walaupun file sudah ada")
    args = ap.parse_args()
    generate_episode_vo(args.episode, force=args.force)


if __name__ == "__main__":
    main()
