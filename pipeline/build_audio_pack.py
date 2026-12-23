#!/usr/bin/env python3
"""Generator stem BGM horor stereo & micro-SFX sintetis (100% bebas vokal, 48kHz PCM)."""
import array
import math
import pathlib
import random
import wave

from common import SHARED_DIR

SR = 48000


def _write_wav(path: pathlib.Path, samples: list[float], peak: float = 0.85, channels: int = 1) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    mx = max((abs(x) for x in samples), default=1.0) or 1.0
    scale = (32767.0 * peak) / mx if mx > peak else 32767.0
    pcm = array.array("h", (max(-32768, min(32767, int(x * scale))) for x in samples))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def _finalize_stereo_loop(
    left: list[float],
    right: list[float],
    dest: pathlib.Path,
    peak: float = 0.72,
    crossfade_sec: float = 1.5,
) -> None:
    """Apply seamless stereo crossfade at loop seam and write 48kHz 2ch WAV."""
    n = len(left)
    xf = int(crossfade_sec * SR)
    out_samples: list[float] = []
    for k in range(n - xf):
        if k < xf:
            g = k / xf
            l_val = left[k] * g + left[n - xf + k] * (1.0 - g)
            r_val = right[k] * g + right[n - xf + k] * (1.0 - g)
        else:
            l_val = left[k]
            r_val = right[k]
        out_samples.extend((l_val, r_val))
    _write_wav(dest, out_samples, peak=peak, channels=2)


def _bowed_cello_sample(t: float, freq: float, vibrato_phase: float) -> float:
    """Synthesize a soft band-limited bowed string voice with slow vibrato."""
    vib = 1.0 + 0.0028 * math.sin(vibrato_phase)
    f = freq * vib
    return (
        0.52 * math.sin(2 * math.pi * f * t)
        + 0.28 * math.sin(2 * math.pi * 2.0 * f * t + 0.3)
        + 0.14 * math.sin(2 * math.pi * 3.0 * f * t + 0.8)
        + 0.06 * math.sin(2 * math.pi * 4.0 * f * t + 1.4)
    )


def build_horror_drone(dest: pathlib.Path, dur_sec: float = 40.0) -> None:
    """Stereo dark documentary bed: sub-bass + detuned pad + bowed cello + pulse + corridor wind."""
    n = int(dur_sec * SR)
    rng_l = random.Random(101)
    rng_r = random.Random(202)
    lp1_l = lp2_l = 0.0
    lp1_r = lp2_r = 0.0
    cello_lp_l = cello_lp_r = 0.0
    left = [0.0] * n
    right = [0.0] * n

    for i in range(n):
        t = i / SR
        lfo_slow = 0.5 + 0.5 * math.sin(2 * math.pi * (2.0 / dur_sec) * t)
        lfo_mid = 0.5 + 0.5 * math.sin(2 * math.pi * (5.0 / dur_sec) * t + 1.1)
        lfo_cello = 0.5 + 0.5 * math.sin(2 * math.pi * (3.0 / dur_sec) * t + 0.5)

        # Pulse investigatif halus tiap 1.25 dtk (32 siklus genap dalam 40 dtk agar loop mulus)
        pulse_phase = (t * 0.8) % 1.0
        inv_pulse = math.exp(-pulse_phase * 9.0) * 0.22 * math.sin(2 * math.pi * 65.41 * t)

        # Fundamental A1 (55Hz) + detuned stereo fifth & minor tension pad
        sub = 0.34 * math.sin(2 * math.pi * 55.0 * t)
        beat_l = 0.20 * math.sin(2 * math.pi * 55.22 * t)
        beat_r = 0.20 * math.sin(2 * math.pi * 54.78 * t + 0.4)
        fifth_l = 0.13 * (0.4 + 0.6 * lfo_slow) * math.sin(2 * math.pi * 82.5 * t)
        fifth_r = 0.13 * (0.4 + 0.6 * lfo_slow) * math.sin(2 * math.pi * 82.7 * t + 0.7)
        tension_l = 0.06 * (lfo_mid ** 1.8) * math.sin(2 * math.pi * 116.54 * t)
        tension_r = 0.06 * (lfo_mid ** 1.8) * math.sin(2 * math.pi * 116.84 * t + 0.9)
        eerie_hi = 0.028 * (lfo_slow ** 2.2) * math.sin(2 * math.pi * 233.08 * t)

        # Lapisan bowed cello hangat (A1 55Hz, C2 65.41Hz, E2 82.41Hz) dengan vibrato & panning lembut
        vib_a = 2 * math.pi * 4.2 * t
        vib_b = 2 * math.pi * 3.8 * t + 1.2
        raw_c_l = (
            0.50 * _bowed_cello_sample(t, 55.0, vib_a)
            + 0.30 * (0.35 + 0.65 * lfo_cello) * _bowed_cello_sample(t, 65.41, vib_b)
            + 0.20 * (0.25 + 0.75 * lfo_slow) * _bowed_cello_sample(t, 82.41, vib_a + 0.6)
        )
        raw_c_r = (
            0.50 * _bowed_cello_sample(t, 55.0, vib_a + 0.4)
            + 0.30 * (0.35 + 0.65 * (1.0 - lfo_cello)) * _bowed_cello_sample(t, 65.41, vib_b + 0.5)
            + 0.20 * (0.25 + 0.75 * lfo_slow) * _bowed_cello_sample(t, 82.41, vib_a + 1.1)
        )
        # Soft low-pass agar timbre cello hangat tidak menabrak vokal narator
        cello_lp_l = 0.96 * cello_lp_l + 0.04 * raw_c_l
        cello_lp_r = 0.96 * cello_lp_r + 0.04 * raw_c_r
        cello_l = 0.26 * (0.6 + 0.4 * lfo_slow) * cello_lp_l
        cello_r = 0.26 * (0.6 + 0.4 * lfo_slow) * cello_lp_r

        # Angin lorong stereo terpisah L/R
        lp1_l = 0.985 * lp1_l + 0.015 * rng_l.uniform(-1.0, 1.0)
        lp2_l = 0.992 * lp2_l + 0.008 * lp1_l
        lp1_r = 0.985 * lp1_r + 0.015 * rng_r.uniform(-1.0, 1.0)
        lp2_r = 0.992 * lp2_r + 0.008 * lp1_r
        wind_l = 0.46 * lp2_l * (0.65 + 0.35 * lfo_mid)
        wind_r = 0.46 * lp2_r * (0.65 + 0.35 * lfo_mid)

        left[i] = sub + inv_pulse + beat_l + fifth_l + tension_l + eerie_hi + cello_l + wind_l
        right[i] = sub + inv_pulse + beat_r + fifth_r + tension_r - eerie_hi + cello_r + wind_r

    _finalize_stereo_loop(left, right, dest, peak=0.72)


def build_bgm_alam(dest: pathlib.Path, dur_sec: float = 40.0) -> None:
    """Tema alam (gunung, hutan, laut, kabut): D minor pad + angin lembah stereo + suling kayu jauh + pulse tanah lambat."""
    n = int(dur_sec * SR)
    rng_l = random.Random(701)
    rng_r = random.Random(702)
    lp1_l = lp2_l = lp1_r = lp2_r = 0.0
    flute_lp_l = flute_lp_r = 0.0
    left = [0.0] * n
    right = [0.0] * n

    for i in range(n):
        t = i / SR
        lfo_slow = 0.5 + 0.5 * math.sin(2 * math.pi * (2.0 / dur_sec) * t)
        lfo_wind = 0.5 + 0.5 * math.sin(2 * math.pi * (3.0 / dur_sec) * t + 0.8)

        # Pulse tanah lambat tiap 2.0 detik (D2 73.42Hz)
        pulse_phase = (t * 0.5) % 1.0
        earth_pulse = math.exp(-pulse_phase * 7.0) * 0.24 * math.sin(2 * math.pi * 73.42 * t)

        # Pad D minor (D2 73.42Hz, F2 87.31Hz, A2 110.0Hz) dengan detune lembut
        sub = 0.34 * math.sin(2 * math.pi * 73.42 * t)
        pad_l = (
            0.16 * math.sin(2 * math.pi * 109.85 * t)
            + 0.12 * (0.3 + 0.7 * lfo_slow) * math.sin(2 * math.pi * 87.31 * t)
        )
        pad_r = (
            0.16 * math.sin(2 * math.pi * 110.15 * t + 0.5)
            + 0.12 * (0.3 + 0.7 * lfo_slow) * math.sin(2 * math.pi * 87.55 * t + 0.9)
        )

        # Suling kayu jauh bernapas lambat setiap 8 detik (D4 293.66Hz <-> A3 220Hz)
        breath_cycle = (t % 8.0) / 8.0
        breath_env = (math.sin(math.pi * breath_cycle) ** 2.6) if breath_cycle < 0.75 else 0.0
        flute_f = 293.66 if int(t // 8.0) % 2 == 0 else 220.0
        vib = 1.0 + 0.004 * math.sin(2 * math.pi * 4.5 * t)
        raw_flute = breath_env * (
            0.70 * math.sin(2 * math.pi * flute_f * vib * t)
            + 0.22 * math.sin(2 * math.pi * 2.0 * flute_f * vib * t + 0.4)
        )
        flute_lp_l = 0.92 * flute_lp_l + 0.08 * raw_flute
        flute_lp_r = 0.92 * flute_lp_r + 0.08 * raw_flute
        flute_l = 0.16 * (0.4 + 0.6 * lfo_wind) * flute_lp_l
        flute_r = 0.16 * (0.4 + 0.6 * (1.0 - lfo_wind)) * flute_lp_r

        # Angin kabut lembah stereo lebar
        lp1_l = 0.980 * lp1_l + 0.020 * rng_l.uniform(-1.0, 1.0)
        lp2_l = 0.990 * lp2_l + 0.010 * lp1_l
        lp1_r = 0.980 * lp1_r + 0.020 * rng_r.uniform(-1.0, 1.0)
        lp2_r = 0.990 * lp2_r + 0.010 * lp1_r
        wind_l = 0.58 * lp2_l * (0.55 + 0.45 * lfo_wind)
        wind_r = 0.58 * lp2_r * (0.55 + 0.45 * (1.0 - lfo_wind * 0.6))

        left[i] = sub + earth_pulse + pad_l + flute_l + wind_l
        right[i] = sub + earth_pulse + pad_r + flute_r + wind_r

    _finalize_stereo_loop(left, right, dest, peak=0.72)


def build_bgm_kolonial(dest: pathlib.Path, dur_sec: float = 40.0) -> None:
    """Tema kolonial (benteng, gedung tua, arsip): C minor chamber strings + detak jam antik + denting piano kelam."""
    n = int(dur_sec * SR)
    rng_l = random.Random(801)
    rng_r = random.Random(802)
    lp_l = lp_r = str_lp_l = str_lp_r = 0.0
    left = [0.0] * n
    right = [0.0] * n

    piano_notes = (130.81, 155.56, 196.00, 146.83)  # C3, Eb3, G3, D3

    for i in range(n):
        t = i / SR
        lfo_slow = 0.5 + 0.5 * math.sin(2 * math.pi * (2.0 / dur_sec) * t)

        # Sub C2 (65.41Hz) + dark chamber bowed strings (C2, Eb2 77.78Hz, G2 98Hz)
        sub = 0.30 * math.sin(2 * math.pi * 65.41 * t)
        vib = 2 * math.pi * 4.0 * t
        raw_s_l = (
            0.55 * _bowed_cello_sample(t, 65.41, vib)
            + 0.25 * (0.4 + 0.6 * lfo_slow) * _bowed_cello_sample(t, 77.78, vib + 0.5)
            + 0.20 * _bowed_cello_sample(t, 98.00, vib + 1.0)
        )
        raw_s_r = (
            0.55 * _bowed_cello_sample(t, 65.41, vib + 0.4)
            + 0.25 * (0.4 + 0.6 * (1.0 - lfo_slow)) * _bowed_cello_sample(t, 77.78, vib + 0.9)
            + 0.20 * _bowed_cello_sample(t, 98.00, vib + 1.4)
        )
        str_lp_l = 0.955 * str_lp_l + 0.045 * raw_s_l
        str_lp_r = 0.955 * str_lp_r + 0.045 * raw_s_r

        # Detak jam/pendulum antik lembut tiap 1.0 detik, bergantian L/R
        sec_idx = int(t)
        tick_t = t - sec_idx
        tick = math.exp(-tick_t * 68.0) * 0.14 * (
            0.65 * math.sin(2 * math.pi * 520.0 * tick_t) + 0.35 * math.sin(2 * math.pi * 880.0 * tick_t)
        )
        tick_l = tick * (0.78 if sec_idx % 2 == 0 else 0.32)
        tick_r = tick * (0.32 if sec_idx % 2 == 0 else 0.78)

        # Nada piano kelam / lonceng arsip renggang tiap 5.0 detik
        p_idx = int(t // 5.0)
        p_t = t - p_idx * 5.0
        pf = piano_notes[p_idx % len(piano_notes)]
        p_env = min(1.0, p_t / 0.015) * math.exp(-p_t * 1.15)
        piano = 0.18 * p_env * (
            0.72 * math.sin(2 * math.pi * pf * p_t)
            + 0.22 * math.sin(2 * math.pi * 2.0 * pf * p_t)
            + 0.06 * math.sin(2 * math.pi * 3.0 * pf * p_t)
        )

        # Ruang batu sunyi halus
        lp_l = 0.990 * lp_l + 0.010 * rng_l.uniform(-1.0, 1.0)
        lp_r = 0.990 * lp_r + 0.010 * rng_r.uniform(-1.0, 1.0)

        left[i] = sub + 0.34 * str_lp_l + tick_l + piano * 0.9 + 0.28 * lp_l
        right[i] = sub + 0.34 * str_lp_r + tick_r + piano * 1.0 + 0.28 * lp_r

    _finalize_stereo_loop(left, right, dest, peak=0.72)


def build_bgm_legenda(dest: pathlib.Path, dur_sec: float = 40.0) -> None:
    """Tema legenda Nusantara (keraton, folklore, mitos): E minor/pelog gelap + gema kempul lembut + gesekan rebab."""
    n = int(dur_sec * SR)
    rng_l = random.Random(901)
    rng_r = random.Random(902)
    lp_l = lp_r = rebab_lp_l = rebab_lp_r = 0.0
    left = [0.0] * n
    right = [0.0] * n

    for i in range(n):
        t = i / SR
        lfo_slow = 0.5 + 0.5 * math.sin(2 * math.pi * (2.0 / dur_sec) * t)
        lfo_mystic = 0.5 + 0.5 * math.sin(2 * math.pi * (3.0 / dur_sec) * t + 1.0)

        # Fundamental E1 (41.20Hz) + E2 (82.41Hz) + F2 (87.31Hz interval pelog gelap) + B2 (123.47Hz)
        sub = 0.32 * math.sin(2 * math.pi * 41.20 * t) + 0.16 * math.sin(2 * math.pi * 82.41 * t)
        pelog_l = 0.11 * (lfo_mystic ** 1.5) * math.sin(2 * math.pi * 87.31 * t)
        pelog_r = 0.11 * (lfo_mystic ** 1.5) * math.sin(2 * math.pi * 87.61 * t + 0.8)

        # Resonansi kempul/gong dalam setiap 8.0 detik (5 siklus dalam 40s)
        g_t = t % 8.0
        g_env = min(1.0, g_t / 0.06) * math.exp(-g_t * 0.48)
        gong_l = 0.24 * g_env * (
            0.70 * math.sin(2 * math.pi * 61.74 * g_t)
            + 0.25 * math.sin(2 * math.pi * 123.47 * g_t + 0.2)
            + 0.10 * math.sin(2 * math.pi * 185.00 * g_t + 0.7)
        )
        gong_r = 0.24 * g_env * (
            0.70 * math.sin(2 * math.pi * 61.85 * g_t + 0.3)
            + 0.25 * math.sin(2 * math.pi * 123.80 * g_t + 0.6)
            + 0.10 * math.sin(2 * math.pi * 185.60 * g_t + 1.0)
        )

        # Gesekan string/rebab kelam lambat bernada E2 & G2 (98Hz)
        vib = 2 * math.pi * 3.6 * t
        raw_r_l = (
            0.52 * _bowed_cello_sample(t, 82.41, vib)
            + 0.35 * (0.3 + 0.7 * lfo_slow) * _bowed_cello_sample(t, 123.47, vib + 0.7)
        )
        raw_r_r = (
            0.52 * _bowed_cello_sample(t, 82.41, vib + 0.5)
            + 0.35 * (0.3 + 0.7 * (1.0 - lfo_slow)) * _bowed_cello_sample(t, 123.47, vib + 1.2)
        )
        rebab_lp_l = 0.955 * rebab_lp_l + 0.045 * raw_r_l
        rebab_lp_r = 0.955 * rebab_lp_r + 0.045 * raw_r_r

        # Kabut malam tipis
        lp_l = 0.988 * lp_l + 0.012 * rng_l.uniform(-1.0, 1.0)
        lp_r = 0.988 * lp_r + 0.012 * rng_r.uniform(-1.0, 1.0)

        left[i] = sub + pelog_l + gong_l + 0.28 * rebab_lp_l + 0.32 * lp_l
        right[i] = sub + pelog_r + gong_r + 0.28 * rebab_lp_r + 0.32 * lp_r

    _finalize_stereo_loop(left, right, dest, peak=0.72)


def build_hook_drop(dest: pathlib.Path) -> None:
    dur = 1.1
    n = int(dur * SR)
    rng = random.Random(202)
    lp = 0.0
    phase = 0.0
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        freq = 32.0 + 78.0 * math.exp(-t * 7.5)
        phase += 2 * math.pi * freq / SR
        env = min(1.0, t / 0.012) * math.exp(-t * 3.4)
        lp = 0.94 * lp + 0.06 * rng.uniform(-1.0, 1.0)
        buf[i] = env * (0.75 * math.sin(phase) + 0.35 * lp)
    _write_wav(dest, buf, peak=0.82)


def build_cut_pulse(dest: pathlib.Path) -> None:
    dur = 0.32
    n = int(dur * SR)
    rng = random.Random(303)
    lp = 0.0
    hp_prev = 0.0
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        env = math.sin(math.pi * (t / dur)) ** 1.6
        wn = rng.uniform(-1.0, 1.0)
        lp = 0.88 * lp + 0.12 * wn
        bp = lp - 0.96 * hp_prev
        hp_prev = lp
        buf[i] = env * bp * 1.8
    _write_wav(dest, buf, peak=0.45)


def build_tick_fact(dest: pathlib.Path) -> None:
    dur = 0.14
    n = int(dur * SR)
    rng = random.Random(404)
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        click = math.exp(-t * 140.0) * rng.uniform(-0.8, 0.8)
        ping = math.exp(-t * 42.0) * (
            0.5 * math.sin(2 * math.pi * 920.0 * t) + 0.25 * math.sin(2 * math.pi * 1480.0 * t)
        )
        buf[i] = click + ping
    _write_wav(dest, buf, peak=0.60)


def build_riser_climax(dest: pathlib.Path) -> None:
    dur = 1.25
    n = int(dur * SR)
    rng = random.Random(505)
    lp = 0.0
    phase = 0.0
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        prog = t / dur
        freq = 120.0 + 210.0 * (prog ** 2)
        phase += 2 * math.pi * freq / SR
        env = (prog ** 1.8) * (1.0 if prog < 0.94 else (1.0 - prog) / 0.06)
        lp = 0.86 * lp + 0.14 * rng.uniform(-1.0, 1.0)
        buf[i] = env * (0.55 * math.sin(phase) + 0.55 * lp)
    _write_wav(dest, buf, peak=0.70)


def build_stamp_thud(dest: pathlib.Path) -> None:
    dur = 0.75
    n = int(dur * SR)
    rng = random.Random(606)
    phase = 0.0
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        freq = 34.0 + 68.0 * math.exp(-t * 14.0)
        phase += 2 * math.pi * freq / SR
        boom = math.exp(-t * 5.2) * math.sin(phase)
        snap = math.exp(-t * 95.0) * rng.uniform(-0.9, 0.9)
        buf[i] = 0.85 * boom + 0.45 * snap
    _write_wav(dest, buf, peak=0.88)


def main() -> None:
    aud = SHARED_DIR / "audio"
    aud.mkdir(parents=True, exist_ok=True)
    build_horror_drone(aud / "bed_horror_drone.wav")
    build_bgm_alam(aud / "bgm_alam.wav")
    build_bgm_kolonial(aud / "bgm_kolonial.wav")
    build_bgm_legenda(aud / "bgm_legenda.wav")
    build_hook_drop(aud / "sfx_hook_drop.wav")
    build_cut_pulse(aud / "sfx_cut_pulse.wav")
    build_tick_fact(aud / "sfx_tick_fact.wav")
    build_riser_climax(aud / "sfx_riser_climax.wav")
    build_stamp_thud(aud / "sfx_stamp_thud.wav")
    print("[OK] Paket audio horor sintetis bebas vokal dibuat di:", aud)


if __name__ == "__main__":
    main()
