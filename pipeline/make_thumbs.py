#!/usr/bin/env python3
"""Generator thumbnail high-CTR full-bleed untuk Sudut Lorong Sunyi (1080x1920, 1280x720 Rule-of-Thirds, tiktok-safe)."""
import argparse
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from common import SHARED_DIR, load_episode

ORANGE = (255, 140, 26)
PAPER = (244, 241, 234)


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    p = SHARED_DIR / "fonts" / name
    if not p.exists():
        raise FileNotFoundError(f"Font tidak ditemukan: {p}")
    return ImageFont.truetype(str(p), size)


def _grade(img: Image.Image, bright: float = 0.74, sat: float = 0.78) -> Image.Image:
    img = img.convert("RGB")
    img = ImageEnhance.Brightness(img).enhance(bright)
    img = ImageEnhance.Color(img).enhance(sat)
    img = ImageEnhance.Contrast(img).enhance(1.16)
    return img


def _vignette(img: Image.Image, strength: int = 120) -> Image.Image:
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse([-w * 0.22, -h * 0.16, w * 1.22, h * 1.16], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(105))
    black = Image.new("RGB", (w, h), (4, 5, 7))
    return Image.composite(img, black, mask.point(lambda v: 255 - int((255 - v) * strength / 255)))


def _bottom_scrim(img: Image.Image, start_ratio: float = 0.45, max_alpha: int = 215) -> Image.Image:
    w, h = img.size
    scrim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(scrim)
    y0 = int(h * start_ratio)
    for y in range(y0, h):
        t = (y - y0) / max(1, h - y0)
        alpha = int(max_alpha * (t ** 1.15))
        d.line([(0, y), (w, y)], fill=(5, 7, 9, alpha))
    return Image.alpha_composite(img.convert("RGBA"), scrim).convert("RGB")


def _left_scrim(img: Image.Image, end_ratio: float = 0.62, max_alpha: int = 225) -> Image.Image:
    """Gradasi gelap di sisi kiri untuk komposisi Rule-of-Thirds 16:9."""
    w, h = img.size
    scrim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(scrim)
    x_end = int(w * end_ratio)
    for x in range(0, x_end):
        t = 1.0 - (x / max(1, x_end))
        alpha = int(max_alpha * (t ** 1.1))
        d.line([(x, 0), (x, h)], fill=(5, 7, 9, alpha))
    return Image.alpha_composite(img.convert("RGBA"), scrim).convert("RGB")


def _cover(img: Image.Image, w: int, h: int, fx: float = 0.5, fy: float = 0.45) -> Image.Image:
    iw, ih = img.size
    s = max(w / iw, h / ih)
    img = img.resize((int(iw * s) + 1, int(ih * s) + 1), Image.Resampling.LANCZOS)
    x = int((img.size[0] - w) * fx)
    y = int((img.size[1] - h) * fy)
    return img.crop((x, y, x + w, y + h))


def _brand_tag(img: Image.Image, x: int = 44, y: int = 44) -> Image.Image:
    """Tag brand semi-transparan halus di pojok kiri atas tanpa bar hitam penuh."""
    rgba = img.convert("RGBA")
    overlay = Image.new("RGBA", rgba.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    f = _font("BarlowCondensed-SemiBold.ttf", 28)
    txt = "SUDUT LORONG SUNYI"
    tw = int(d.textlength(txt, font=f))
    d.rectangle([x, y, x + tw + 34, y + 44], fill=(6, 8, 10, 170))
    d.rectangle([x, y, x + 6, y + 44], fill=(*ORANGE, 240))
    d.text((x + 18, y + 7), txt, font=f, fill=(*PAPER, 235))
    return Image.alpha_composite(rgba, overlay).convert("RGB")


def _draw_badge(d: ImageDraw.ImageDraw, cx: float, y: int, badge: str, align: str = "center", scale: float = 1.0) -> int:
    f = _font("BarlowCondensed-Bold.ttf", int(34 * scale))
    tw = d.textlength(badge, font=f)
    pad_x = int(20 * scale)
    bh = int(48 * scale)
    bw = int(tw + pad_x * 2)
    x1 = cx - bw / 2 if align == "center" else cx
    d.rectangle([x1, y, x1 + bw, y + bh], fill=ORANGE)
    d.text((x1 + pad_x, y + int(6 * scale)), badge, font=f, fill=(8, 10, 12))
    return y + bh + int(18 * scale)


def _headline(
    d: ImageDraw.ImageDraw,
    w: int,
    y: int,
    lines: list[dict],
    maxw: int | None = None,
    scale: float = 1.0,
    align: str = "center",
    left_x: int = 56,
    badge: str | None = None,
) -> None:
    if badge:
        cx = (w / 2) if align == "center" else left_x
        y = _draw_badge(d, cx, y, badge, align=align, scale=scale)

    limit_w = maxw or (w - 88)
    for item in lines:
        txt = item["text"]
        size = int(item.get("size", 112) * scale)
        color = ORANGE if item.get("accent") else PAPER
        while size > 32 and d.textlength(txt, font=_font("Anton-Regular.ttf", size)) > limit_w:
            size -= 4
        f = _font("Anton-Regular.ttf", size)
        tw = d.textlength(txt, font=f)
        tx = ((w - tw) / 2) if align == "center" else left_x
        d.text((tx + 4, y + 5), txt, font=f, fill=(4, 5, 7))
        d.text((tx, y), txt, font=f, fill=color)
        y += int(size * 1.06)


def generate_thumbnails(ep_id: str) -> None:
    ep_path, ep = load_episode(ep_id)
    out_dir = ep_path / "out"
    out_dir.mkdir(parents=True, exist_ok=True)

    thumbs = (ep.get("thumbnails") or {}).get("variants") or []
    if not thumbs:
        hook = ep["scenes"][0]
        thumbs = [{
            "name": "thumb-a",
            "photo": hook["photo"],
            "bright": 0.74,
            "lines": hook.get("headline", [{"text": ep["title"].upper(), "accent": True, "size": 112}]),
        }]

    primary_var = thumbs[0]
    for var in thumbs:
        raw = Image.open(ep_path / "assets" / var["photo"])
        fx, fy = (var.get("focus") or [0.5, 0.45])[:2]
        img = _cover(raw, 1080, 1920, fx=float(fx), fy=float(fy))
        img = _bottom_scrim(_vignette(_grade(img, bright=float(var.get("bright", 0.74)))))
        img = _brand_tag(img, x=48, y=56)
        d = ImageDraw.Draw(img)
        _headline(
            d,
            1080,
            int(1920 * 0.56),
            var["lines"],
            badge=var.get("badge"),
        )
        dest = out_dir / f"{var['name']}-vertical.png"
        img.save(dest, quality=92)
        print(f"[OK] {dest.name}")

    # 1280x720 YouTube: Rule-of-Thirds (teks raksasa di kiri atas gradasi gelap, subjek di kanan)
    raw_primary = Image.open(ep_path / "assets" / primary_var["photo"])
    fx_p, fy_p = (primary_var.get("focus") or [0.65, 0.45])[:2]
    yt = _cover(raw_primary, 1280, 720, fx=float(fx_p), fy=float(fy_p))
    yt = _left_scrim(_vignette(_grade(yt, bright=float(primary_var.get("bright", 0.76))), strength=110))
    yt = _brand_tag(yt, x=52, y=42)
    d_yt = ImageDraw.Draw(yt)
    _headline(
        d_yt,
        1280,
        210,
        primary_var["lines"],
        maxw=640,
        scale=0.92,
        align="left",
        left_x=52,
        badge=primary_var.get("badge"),
    )
    yt.save(out_dir / "thumb-yt-1280x720.png", quality=92)

    # 1080x1920 full-bleed TikTok/Reels safe frame (teks masuk margin aman)
    tt = _cover(raw_primary, 1080, 1920, fx=float(fx_p), fy=float(fy_p))
    tt = _bottom_scrim(_vignette(_grade(tt, bright=float(primary_var.get("bright", 0.74)))))
    tt = _brand_tag(tt, x=92, y=135)
    d_tt = ImageDraw.Draw(tt)
    _headline(
        d_tt,
        1080,
        int(1920 * 0.56),
        primary_var["lines"],
        maxw=800,
        scale=0.90,
        badge=primary_var.get("badge"),
    )
    tt.save(out_dir / "thumb-tiktok-safe.png", quality=92)
    print("[OK] thumb-yt-1280x720.png & thumb-tiktok-safe.png (full-bleed)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", help="ID episode")
    args = ap.parse_args()
    generate_thumbnails(args.episode)


if __name__ == "__main__":
    main()
