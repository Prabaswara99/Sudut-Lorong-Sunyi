#!/usr/bin/env python3
"""Mixing audio stereo dinamis & anti-clipping: resample -> trim -> ducking + dip -> 2-pass loudnorm (FFmpeg)."""
import argparse
import array
import json
import math
import pathlib
import wave

from common import find_ffmpeg, get_audio_duration, load_episode, resolve_bgm_path, run_cmd

SR = 48000


def _read_pcm(wav_path: pathlib.Path, expected_channels: int = 1) -> array.array:
    with wave.open(str(wav_path), "rb") as wf:
        if wf.getnchannels() != expected_channels or wf.getsampwidth() != 2 or wf.getframerate() != SR:
            raise ValueError(f"Format WAV harus 48kHz {expected_channels}ch 16-bit: {wav_path}")
        buf = array.array("h")
        buf.frombytes(wf.readframes(wf.getnframes()))
        return buf


def _write_pcm(wav_path: pathlib.Path, samples: array.array, channels: int = 1) -> None:
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(samples.tobytes())


def _trim_silence(src: array.array, threshold_db: float = -45.0, pad_sec: float = 0.04) -> array.array:
    thresh = int(32768 * (10.0 ** (threshold_db / 20.0)))
    n = len(src)
    start = 0
    while start < n and abs(src[start]) <= thresh:
        start += 1
    end = n
    while end > start and abs(src[end - 1]) <= thresh:
        end -= 1
    pad = int(pad_sec * SR)
    start = max(0, start - pad)
    end = min(n, end + pad)
    if end <= start:
        return src
    trimmed = array.array("h", src[start:end])
    # Fade in/out 10ms agar bebas klik
    fade = min(int(0.01 * SR), len(trimmed) // 4)
    for i in range(fade):
        g = i / max(1, fade)
        trimmed[i] = int(trimmed[i] * g)
        trimmed[-1 - i] = int(trimmed[-1 - i] * g)
    return trimmed


def _compress_internal_silence(
    src: array.array,
    max_pause_sec: float,
    threshold_db: float = -44.0,
) -> array.array:
    """Shorten overly long internal TTS pauses to max_pause_sec with a click-free 10ms join crossfade."""
    frame_len = int(0.01 * SR)  # 10ms frame
    max_pause_frames = max(2, int(round(max_pause_sec / 0.01)))
    thresh = int(32768 * (10.0 ** (threshold_db / 20.0)))

    n_frames = len(src) // frame_len
    if n_frames <= max_pause_frames:
        return src

    silent_flags = [
        max((abs(src[k]) for k in range(f * frame_len, (f + 1) * frame_len)), default=0) <= thresh
        for f in range(n_frames)
    ]

    out = array.array("h")
    i = 0
    while i < n_frames:
        if not silent_flags[i]:
            j = i + 1
            while j < n_frames and not silent_flags[j]:
                j += 1
            out.extend(src[i * frame_len : j * frame_len])
            i = j
            continue

        j = i + 1
        while j < n_frames and silent_flags[j]:
            j += 1
        run_len = j - i
        if run_len <= max_pause_frames:
            out.extend(src[i * frame_len : j * frame_len])
        else:
            half = max_pause_frames // 2
            back = max_pause_frames - half
            front_end = (i + half) * frame_len
            back_start = (j - back) * frame_len
            out.extend(src[i * frame_len : front_end])
            tail_part = src[back_start : j * frame_len]
            # 10ms crossfade at splice boundary between quiet front and quiet back frames
            xf = min(frame_len, len(out), len(tail_part))
            if xf > 0:
                base = len(out) - xf
                for k in range(xf):
                    g = k / max(1, xf)
                    out[base + k] = int(out[base + k] * (1.0 - g) + tail_part[k] * g)
                out.extend(tail_part[xf:])
            else:
                out.extend(tail_part)
        i = j

    rem_start = n_frames * frame_len
    if rem_start < len(src):
        out.extend(src[rem_start:])
    return out


def _act_target_gain(t: float, scene_arcs: list[tuple[float, float, str]]) -> float:
    """Compute target BGM energy curve per narrative act (hook -> context -> escalating beat -> climax -> close)."""
    beat_total = sum(1 for _, _, stype in scene_arcs if stype == "beat")
    beat_seen = 0
    for start_s, end_s, stype in scene_arcs:
        if t < end_s or start_s == scene_arcs[-1][0]:
            if stype == "hook":
                return 0.95
            if stype == "context":
                return 0.78
            if stype == "beat":
                if beat_total <= 1:
                    return 0.96
                frac = beat_seen / (beat_total - 1)
                return 0.88 + (1.04 - 0.88) * frac
            if stype == "climax":
                # Dramatic pre-impact dip sekitar awal scene klimaks, lalu naik ke 1.18
                dip_start = max(0.0, start_s - 0.55)
                dip_end = start_s + 0.55
                if dip_start <= t <= dip_end:
                    return 0.48
                return 1.18
            if stype == "close":
                return 0.78
            return 0.90
        if stype == "beat":
            beat_seen += 1
    return 0.78


def _mix_with_ducking_stereo(
    vo: array.array,
    bgm_lr: array.array,
    bgm_vol: float,
    scene_arcs: list[tuple[float, float, str]],
) -> array.array:
    n = len(vo)
    total_sec = n / SR
    out = array.array("h", [0] * (n * 2))
    # Envelope follower 20ms attack / 380ms release untuk sidechain ducking
    atk = math.exp(-1.0 / (0.020 * SR))
    rel = math.exp(-1.0 / (0.380 * SR))
    env = 0.0
    thresh = 0.018

    # Smoother kurva energi BGM per babak (tau ~0.45s) agar transisi mulus tanpa lompatan level
    act_alpha = math.exp(-1.0 / (0.45 * SR))
    act_gain = _act_target_gain(0.0, scene_arcs) if scene_arcs else 1.0

    # Pra-hitung jendela pre-climax dip (mulai 0.55s sebelum klimaks masuk)
    climax_start = next((s for s, _, st in scene_arcs if st == "climax"), None)

    for i in range(n):
        v = vo[i] / 32768.0
        av = abs(v)
        coeff = atk if av > env else rel
        env = coeff * env + (1.0 - coeff) * av

        duck_gain = 1.0
        if env > thresh:
            over = min(1.0, (env - thresh) / 0.08)
            duck_gain = 1.0 - 0.47 * over

        t = i / SR
        target_act = _act_target_gain(t, scene_arcs) if scene_arcs else 1.0
        if climax_start is not None and (climax_start - 0.55) <= t <= (climax_start + 0.55):
            target_act = 0.48
        act_gain = act_alpha * act_gain + (1.0 - act_alpha) * target_act

        # Fade-out 1.2s di ujung episode agar BGM tidak terputus mendadak
        tail_fade = 1.0
        if total_sec > 1.2 and t > (total_sec - 1.2):
            tail_fade = max(0.0, (total_sec - t) / 1.2)

        g = bgm_vol * duck_gain * act_gain * tail_fade
        bl = (bgm_lr[2 * i] / 32768.0) * g
        br = (bgm_lr[2 * i + 1] / 32768.0) * g
        out[2 * i] = int(max(-0.98, min(0.98, v + bl)) * 32767)
        out[2 * i + 1] = int(max(-0.98, min(0.98, v + br)) * 32767)
    return out


def mix_episode_audio(ep_id: str) -> pathlib.Path:
    ffmpeg = find_ffmpeg()
    ep_path, ep = load_episode(ep_id)
    audio_dir = ep_path / "audio"
    vo_dir = audio_dir / "vo"
    audio_dir.mkdir(parents=True, exist_ok=True)

    audio_cfg = ep.get("audio") or {}
    vo_speed = max(0.85, min(1.25, float(audio_cfg.get("voSpeed", 1.0))))
    scenes = ep["scenes"]
    trimmed_arrays: list[array.array] = []
    vo_durs: list[float] = []

    for idx, sc in enumerate(scenes, start=1):
        sid = sc["id"]
        src = vo_dir / f"{idx:02d}_{sid}.wav"
        if not src.exists():
            raise FileNotFoundError(f"File VO belum ada: {src}")
        norm_wav = audio_dir / f"norm_{idx:02d}_{sid}.wav"
        cmd = [ffmpeg, "-y", "-v", "error", "-i", str(src)]
        if abs(vo_speed - 1.0) > 0.005:
            cmd.extend(["-af", f"atempo={vo_speed:.3f}"])
        cmd.extend(["-ar", str(SR), "-ac", "1", str(norm_wav)])
        run_cmd(cmd)
        trimmed = _trim_silence(_read_pcm(norm_wav, expected_channels=1))
        stype = sc.get("type", "")
        max_pause = 0.45 if stype == "climax" else (0.30 if stype == "close" else 0.32)
        trimmed = _compress_internal_silence(trimmed, max_pause_sec=max_pause)
        trim_wav = audio_dir / f"trim_{idx:02d}_{sid}.wav"
        _write_pcm(trim_wav, trimmed, channels=1)
        trimmed_arrays.append(trimmed)
        vo_durs.append(len(trimmed) / SR)

    timings_scenes = []
    cursor = 0.0
    vo_master = array.array("h")
    for idx, sc in enumerate(scenes):
        vo_d = vo_durs[idx]
        is_last = idx == len(scenes) - 1
        next_is_climax = (not is_last) and (scenes[idx + 1]["type"] == "climax")
        default_gap = 0.55 if is_last else (0.48 if next_is_climax else 0.22)
        gap = float(sc.get("gapAfter", default_gap))
        scene_dur = round(vo_d + gap, 3)

        timings_scenes.append({
            "id": sc["id"],
            "startSec": round(cursor, 3),
            "durationSec": scene_dur,
            "voDurationSec": round(vo_d, 3),
        })
        vo_master.extend(trimmed_arrays[idx])
        if gap > 0:
            vo_master.extend([0] * int(round(gap * SR)))
        cursor += scene_dur

    total_sec = round(len(vo_master) / SR, 3)
    timings_data = {"fps": 30, "totalSec": total_sec, "scenes": timings_scenes}
    (ep_path / "timings.json").write_text(json.dumps(timings_data, indent=2), encoding="utf-8")

    vo_master_wav = audio_dir / "vo_master.wav"
    _write_pcm(vo_master_wav, vo_master, channels=1)

    bgm_path = resolve_bgm_path(audio_cfg)
    if not bgm_path.exists():
        raise FileNotFoundError(f"BGM tidak ditemukan: {bgm_path}")

    bgm_wav = audio_dir / "bgm_48k.wav"
    run_cmd([
        ffmpeg, "-y", "-v", "error", "-stream_loop", "-1", "-i", str(bgm_path),
        "-t", str(total_sec + 0.5), "-ar", str(SR), "-ac", "2", str(bgm_wav),
    ])
    bgm_pcm = _read_pcm(bgm_wav, expected_channels=2)
    need_samples = len(vo_master) * 2
    if len(bgm_pcm) < need_samples:
        bgm_pcm.extend([0] * (need_samples - len(bgm_pcm)))

    scene_arcs = [
        (t["startSec"], t["startSec"] + t["durationSec"], s.get("type", ""))
        for t, s in zip(timings_scenes, scenes)
    ]
    bgm_vol = float(audio_cfg.get("bgmVolume", 0.28))

    mixed = _mix_with_ducking_stereo(vo_master, bgm_pcm, bgm_vol, scene_arcs)
    mix_raw = audio_dir / "mix_raw.wav"
    _write_pcm(mix_raw, mixed, channels=2)

    # Sisakan 2.5 dB headroom true-peak bila Remotion menumpuk SFX di atas audio_final.wav
    enable_sfx = bool(audio_cfg.get("enableSfx", True))
    target_i = "-14.5" if enable_sfx else "-14"
    target_tp = "-2.5" if enable_sfx else "-1.0"

    proc = run_cmd([
        ffmpeg, "-i", str(mix_raw),
        "-af", f"loudnorm=I={target_i}:TP={target_tp}:LRA=11:print_format=json",
        "-f", "null", "-",
    ])
    js = proc.stderr[proc.stderr.rfind("{"):proc.stderr.rfind("}") + 1]
    m = json.loads(js)
    ln = (
        f"loudnorm=I={target_i}:TP={target_tp}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
        f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    )
    final_wav = audio_dir / "audio_final.wav"
    run_cmd([
        ffmpeg, "-y", "-v", "error", "-i", str(mix_raw), "-af", ln,
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(final_wav),
    ])
    # Hapus cache transkrip Whisper lama agar align_captions selalu sinkron dengan audio baru
    (audio_dir / "whisper_raw.json").unlink(missing_ok=True)
    final_dur = get_audio_duration(final_wav)
    speed_note = f", voSpeed={vo_speed:.2f}x" if abs(vo_speed - 1.0) > 0.005 else ""
    print(f"[OK] audio_final.wav stereo selesai ({final_dur:.2f}s{speed_note}, bgm={bgm_path.name}, target {target_i} LUFS / TP {target_tp})")
    return final_wav


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", help="ID episode, mis. ep07-gunungsalak")
    args = ap.parse_args()
    mix_episode_audio(args.episode)


if __name__ == "__main__":
    main()
