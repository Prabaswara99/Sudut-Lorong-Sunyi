#!/usr/bin/env python3
"""Utilitas bersama lintas-platform untuk pipeline Sudut Lorong Sunyi."""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

PIPELINE_DIR = pathlib.Path(__file__).resolve().parent
ROOT_DIR = PIPELINE_DIR.parent
SHARED_DIR = ROOT_DIR / "shared"
STUDIO_DIR = ROOT_DIR / "studio"
EPISODES_DIR = ROOT_DIR / "episodes"

BGM_PRESETS: dict[str, str] = {
    "lorong": "shared/audio/bed_horror_drone.wav",
    "alam": "shared/audio/bgm_alam.wav",
    "kolonial": "shared/audio/bgm_kolonial.wav",
    "legenda": "shared/audio/bgm_legenda.wav",
}


def resolve_bgm_path(audio_cfg: dict | None) -> pathlib.Path:
    """Resolve BGM file path: explicit audio.bgm overrides audio.bgmPreset (default 'lorong')."""
    cfg = audio_cfg or {}
    explicit = (cfg.get("bgm") or "").strip()
    if explicit:
        return ROOT_DIR / explicit
    preset = (cfg.get("bgmPreset") or "lorong").strip().lower()
    if preset not in BGM_PRESETS:
        valid = ", ".join(BGM_PRESETS.keys())
        raise ValueError(f"bgmPreset tidak dikenal: '{preset}'. Pilihan valid: {valid}")
    return ROOT_DIR / BGM_PRESETS[preset]


def load_env(env_path: pathlib.Path | None = None) -> dict[str, str]:
    """Muat file .env ke os.environ tanpa dependensi eksternal."""
    target = env_path or (ROOT_DIR / ".env")
    loaded: dict[str, str] = {}
    if not target.exists():
        return loaded
    for raw in target.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v
        loaded[k] = v
    return loaded


def _find_remotion_binary(name: str) -> str | None:
    exe = f"{name}.exe" if os.name == "nt" else name
    found = shutil.which(name) or shutil.which(exe)
    if found:
        return found
    nm = STUDIO_DIR / "node_modules" / "@remotion"
    if nm.exists():
        for p in nm.glob(f"compositor-*/{exe}"):
            if p.is_file():
                return str(p)
        for p in nm.glob(f"compositor-*/**/{exe}"):
            if p.is_file():
                return str(p)
    return None


def find_ffmpeg() -> str:
    path = _find_remotion_binary("ffmpeg")
    if not path:
        raise FileNotFoundError(
            "ffmpeg tidak ditemukan di PATH maupun di studio/node_modules/@remotion/compositor-*."
        )
    return path


def find_ffprobe() -> str:
    path = _find_remotion_binary("ffprobe")
    if not path:
        raise FileNotFoundError(
            "ffprobe tidak ditemukan di PATH maupun di studio/node_modules/@remotion/compositor-*."
        )
    return path


def run_cmd(cmd: list[str], cwd: pathlib.Path | None = None) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(f"[CMD FAIL] {' '.join(cmd[:6])}...\n{proc.stderr[-1000:]}\n")
        raise RuntimeError(f"Command gagal (exit={proc.returncode}): {cmd[0]}")
    return proc


def get_audio_duration(audio_path: pathlib.Path) -> float:
    ffprobe = find_ffprobe()
    proc = run_cmd([
        ffprobe, "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", str(audio_path),
    ])
    return float(proc.stdout.strip())


def episode_dir(ep_id: str) -> pathlib.Path:
    d = EPISODES_DIR / ep_id
    if not d.exists():
        raise FileNotFoundError(f"Folder episode tidak ditemukan: {d}")
    return d


def load_episode(ep_id: str) -> tuple[pathlib.Path, dict]:
    ep_path = episode_dir(ep_id)
    cfg_file = ep_path / "episode.json"
    if not cfg_file.exists():
        raise FileNotFoundError(f"episode.json tidak ditemukan di {ep_path}")
    return ep_path, json.loads(cfg_file.read_text(encoding="utf-8"))


_ONES = ("", "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan")


def int_to_id(n: int) -> str:
    """Konversi bilangan bulat 0..999.999.999 menjadi kata bahasa Indonesia alami."""
    if n < 0:
        return "minus " + int_to_id(-n)
    if n == 0:
        return "nol"
    if n < 10:
        return _ONES[n]
    if n == 10:
        return "sepuluh"
    if n == 11:
        return "sebelas"
    if n < 20:
        return f"{_ONES[n - 10]} belas"
    if n < 100:
        q, r = divmod(n, 10)
        return f"{_ONES[q]} puluh" + (f" {int_to_id(r)}" if r else "")
    if n < 200:
        r = n - 100
        return "seratus" + (f" {int_to_id(r)}" if r else "")
    if n < 1000:
        q, r = divmod(n, 100)
        return f"{_ONES[q]} ratus" + (f" {int_to_id(r)}" if r else "")
    if n < 2000:
        r = n - 1000
        return "seribu" + (f" {int_to_id(r)}" if r else "")
    if n < 1_000_000:
        q, r = divmod(n, 1000)
        return f"{int_to_id(q)} ribu" + (f" {int_to_id(r)}" if r else "")
    if n < 1_000_000_000:
        q, r = divmod(n, 1_000_000)
        return f"{int_to_id(q)} juta" + (f" {int_to_id(r)}" if r else "")
    return str(n)


def normalize_tts_text(text: str, glossary_path: pathlib.Path | None = None) -> str:
    """Normalisasi singkatan/angka memakai shared/glossary.json + konverter angka Indonesia otomatis."""
    gpath = glossary_path or (SHARED_DIR / "glossary.json")
    out = text
    if gpath.exists():
        data = json.loads(gpath.read_text(encoding="utf-8"))
        replacements: dict[str, str] = data.get("replacements", {})
        # Urutkan dari kunci terpanjang agar frasa utuh diganti sebelum bagiannya
        for src in sorted(replacements.keys(), key=len, reverse=True):
            dst = replacements[src]
            pattern = r"(?<!\w)" + re.escape(src) + r"(?!\w)"
            out = re.sub(pattern, dst, out)

    # Konversi otomatis angka bertitik ribuan (mis. 2.211) lalu bilangan bulat tersisa (mis. 1938, 45)
    out = re.sub(r"\b\d{1,3}(?:\.\d{3})+\b", lambda m: int_to_id(int(m.group(0).replace(".", ""))), out)
    out = re.sub(r"\b\d+\b", lambda m: int_to_id(int(m.group(0))), out)
    return out
