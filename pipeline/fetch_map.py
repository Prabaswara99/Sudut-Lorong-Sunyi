#!/usr/bin/env python3
"""Generator peta satelit/topografi & label gelap (Web Mercator 256px) untuk Remotion MapRadar."""
import argparse
import io
import json
import math
import pathlib
import time
import urllib.request

from PIL import Image, ImageEnhance

from common import load_episode

HEADERS = {"User-Agent": "SudutLorongSunyiBot/3.0 (https://sudutlorongsunyi.local; map-stitcher)"}
TILE_SIZE = 256


def latlon_to_world_px(lat: float, lon: float, zoom: int) -> tuple[float, float]:
    """Proyeksi Web Mercator standar (256px * 2^zoom)."""
    lat_c = max(-85.05112878, min(85.05112878, lat))
    world = TILE_SIZE * (2 ** zoom)
    x = ((lon + 180.0) / 360.0) * world
    rad = math.radians(lat_c)
    y = (1.0 - math.log(math.tan(rad) + 1.0 / math.cos(rad)) / math.pi) / 2.0 * world
    return x, y


def world_px_to_canvas(
    lat: float,
    lon: float,
    center_lat: float,
    center_lon: float,
    zoom: int,
    width: int = 1080,
    height: int = 1920,
) -> tuple[float, float]:
    """Konversi koordinat ke piksel lokal kanvas width x height berpusat di (center_lat, center_lon)."""
    cx, cy = latlon_to_world_px(center_lat, center_lon, zoom)
    px, py = latlon_to_world_px(lat, lon, zoom)
    return (px - cx) + width / 2.0, (py - cy) + height / 2.0


def _fetch_tile(url: str, mode: str = "RGB", tries: int = 4) -> Image.Image:
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=20) as resp:
                return Image.open(io.BytesIO(resp.read())).convert(mode)
        except Exception as exc:
            if attempt == tries:
                raise RuntimeError(f"Gagal unduh tile {url}: {exc}") from exc
            time.sleep(attempt * 1.5)
    raise RuntimeError(f"Gagal unduh tile {url}")


def _grade_satellite(img: Image.Image) -> Image.Image:
    """Redupkan citra satelit agar relief gunung tetap tajam namun teks/rute oranye menonjol."""
    img = ImageEnhance.Brightness(img).enhance(0.58)
    img = ImageEnhance.Color(img).enhance(0.48)
    img = ImageEnhance.Contrast(img).enhance(1.18)
    r, g, b = img.split()
    r = r.point(lambda v: int(v * 0.88))
    b = b.point(lambda v: min(255, int(v * 1.12)))
    return Image.merge("RGB", (r, g, b))


def fetch_map_image(
    center_lat: float,
    center_lon: float,
    zoom: int,
    dest_path: pathlib.Path,
    style: str = "satellite",
    width: int = 1080,
    height: int = 1920,
) -> pathlib.Path:
    """Jahit tile Web Mercator menjadi JPEG width x height dan tulis sidecar .credit.json."""
    cx, cy = latlon_to_world_px(center_lat, center_lon, zoom)
    x0 = int(round(cx - width / 2.0))
    y0 = int(round(cy - height / 2.0))

    tx0 = math.floor(x0 / TILE_SIZE)
    tx1 = math.floor((x0 + width - 1) / TILE_SIZE)
    ty0 = math.floor(y0 / TILE_SIZE)
    ty1 = math.floor((y0 + height - 1) / TILE_SIZE)
    n_tiles = 2 ** zoom

    canvas_w = (tx1 - tx0 + 1) * TILE_SIZE
    canvas_h = (ty1 - ty0 + 1) * TILE_SIZE
    base_canvas = Image.new("RGB", (canvas_w, canvas_h), (8, 10, 12))
    label_canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))

    for ty in range(ty0, ty1 + 1):
        if ty < 0 or ty >= n_tiles:
            continue
        for tx in range(tx0, tx1 + 1):
            wx = tx % n_tiles
            ox = (tx - tx0) * TILE_SIZE
            oy = (ty - ty0) * TILE_SIZE
            if style == "dark":
                url = (
                    "https://services.arcgisonline.com/ArcGIS/rest/services/"
                    f"Canvas/World_Dark_Gray_Base/MapServer/tile/{zoom}/{ty}/{wx}"
                )
                lbl_url = (
                    "https://services.arcgisonline.com/ArcGIS/rest/services/"
                    f"Canvas/World_Dark_Gray_Reference/MapServer/tile/{zoom}/{ty}/{wx}"
                )
                base_canvas.paste(_fetch_tile(url, "RGB"), (ox, oy))
                lbl_tile = _fetch_tile(lbl_url, "RGBA")
                label_canvas.paste(lbl_tile, (ox, oy), lbl_tile)
            else:
                sat_url = (
                    "https://server.arcgisonline.com/ArcGIS/rest/services/"
                    f"World_Imagery/MapServer/tile/{zoom}/{ty}/{wx}"
                )
                lbl_url = (
                    "https://services.arcgisonline.com/ArcGIS/rest/services/"
                    f"Reference/World_Boundaries_and_Places/MapServer/tile/{zoom}/{ty}/{wx}"
                )
                base_canvas.paste(_fetch_tile(sat_url, "RGB"), (ox, oy))
                lbl_tile = _fetch_tile(lbl_url, "RGBA")
                label_canvas.paste(lbl_tile, (ox, oy), lbl_tile)

    crop_x = x0 - tx0 * TILE_SIZE
    crop_y = y0 - ty0 * TILE_SIZE
    cropped = base_canvas.crop((crop_x, crop_y, crop_x + width, crop_y + height))

    if style != "dark":
        cropped = _grade_satellite(cropped)
    cropped = cropped.convert("RGBA")
    lbl_crop = label_canvas.crop((crop_x, crop_y, crop_x + width, crop_y + height))
    cropped = Image.alpha_composite(cropped, lbl_crop).convert("RGB")

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    cropped.save(dest_path, format="JPEG", quality=90)

    credit = {
        "file": dest_path.name,
        "source": "Esri World Imagery & Reference Labels",
        "title": f"Peta Satelit ({center_lat:.4f}, {center_lon:.4f}, z{zoom})",
        "artist": "Esri, Maxar, Earthstar Geographics, and the GIS User Community",
        "license": "Esri World Imagery / Attribution",
        "page": "https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9",
    }
    (dest_path.parent / f"{dest_path.name}.credit.json").write_text(
        json.dumps(credit, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[OK] Peta {dest_path.name} ({width}x{height}, z{zoom}, {style}) selesai.")
    return dest_path


def generate_episode_maps(ep_id: str, force: bool = False) -> list[pathlib.Path]:
    """Scan episode.json dan bangun semua aset peta map_radar yang memiliki map.geo."""
    ep_path, ep = load_episode(ep_id)
    assets_dir = ep_path / "assets"
    built: list[pathlib.Path] = []
    seen: set[str] = set()

    for sc in ep.get("scenes") or []:
        for sh in sc.get("shots") or []:
            if sh.get("type") != "map_radar":
                continue
            m = sh.get("map") or {}
            geo = m.get("geo")
            img_name = m.get("image")
            if not geo or not img_name or img_name in seen:
                continue
            seen.add(img_name)
            dest = assets_dir / img_name
            cred = assets_dir / f"{img_name}.credit.json"
            if dest.exists() and cred.exists() and not force:
                continue
            built.append(
                fetch_map_image(
                    center_lat=float(geo["centerLat"]),
                    center_lon=float(geo["centerLon"]),
                    zoom=int(geo["zoom"]),
                    dest_path=dest,
                    style=str(geo.get("style", "satellite")),
                )
            )
    return built


def _self_check() -> None:
    """Validasi round-trip proyeksi pusat Web Mercator tepat ke (540, 960)."""
    px, py = world_px_to_canvas(-6.68, 106.76, -6.68, 106.76, 11)
    assert abs(px - 540.0) < 1e-6 and abs(py - 960.0) < 1e-6, f"Pusat meleset: {(px, py)}"


def main() -> None:
    _self_check()
    ap = argparse.ArgumentParser(description="Bangun aset peta satelit + label untuk MapRadar.")
    ap.add_argument("episode", help="ID episode, mis. ep07-gunungsalak")
    ap.add_argument("--force", action="store_true", help="Bangun ulang walau file peta sudah ada")
    args = ap.parse_args()
    built = generate_episode_maps(args.episode, force=args.force)
    if not built:
        print(f"[INFO] Semua peta {args.episode} sudah tersedia (pakai --force untuk regenerasi).")


if __name__ == "__main__":
    main()
