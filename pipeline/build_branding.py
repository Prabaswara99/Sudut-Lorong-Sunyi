#!/usr/bin/env python3
"""Bangun aset branding final Sudut Lorong Sunyi (logo-sls.png, preview avatar, banner-2560x1440.png)."""
import pathlib
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

from common import SHARED_DIR

BRAND = SHARED_DIR / "branding"
FONTS = SHARED_DIR / "fonts"
PAPER = (244, 241, 234)
ORANGE = (255, 140, 26)
MUTED = (200, 196, 188)


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size)


def build_logo(raw_path: pathlib.Path) -> None:
    img = Image.open(raw_path).convert("RGB")
    w, h = img.size
    # Sedikit zoom-in (86% center crop) agar pintu & berkas cahaya jelas di avatar bulat kecil
    cw, ch = int(w * 0.86), int(h * 0.86)
    x0 = (w - cw) // 2
    y0 = int((h - ch) * 0.44)
    cropped = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((800, 800), Image.Resampling.LANCZOS)
    cropped = ImageEnhance.Contrast(cropped).enhance(1.06)
    cropped.save(BRAND / "logo-sls.png", optimize=True)

    # Preview lingkaran & ukuran kecil (98px, 48px)
    prev = Image.new("RGB", (800, 800), (24, 24, 26))
    mask = Image.new("L", (800, 800), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 800, 800], fill=255)
    prev.paste(cropped, (0, 0), mask)
    prev.save(BRAND / "profile-preview-circle.png")

    sheet = Image.new("RGB", (400, 180), (24, 24, 26))
    for sz, px in ((110, 40), (64, 190), (48, 290)):
        s = cropped.resize((sz, sz), Image.Resampling.LANCZOS)
        m = Image.new("L", (sz, sz), 0)
        ImageDraw.Draw(m).ellipse([0, 0, sz, sz], fill=255)
        sheet.paste(s, (px, (180 - sz) // 2), m)
    sheet.save(BRAND / "profile-preview-small.png")
    print("[OK] logo-sls.png & preview avatar dibuat")


def build_banner(raw_path: pathlib.Path) -> None:
    W, H = 2560, 1440
    img = Image.open(raw_path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    # Gelapkan sedikit sisi kiri agar teks kontras maksimal tanpa mengganggu pintu kanan
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for x in range(1550):
        alpha = int(145 * (1.0 - x / 1550.0) ** 1.3)
        od.line([(x, 0), (x, H)], fill=(8, 10, 12, alpha))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

    d = ImageDraw.Draw(img)
    # YouTube universal mobile/desktop safe-zone: x=507..2053, y=508..931
    tx = 560
    # Eyebrow
    d.rectangle([tx, 560, tx + 14, 574], fill=ORANGE)
    d.text((tx + 26, 551), "DOKUMENTER HOROR & MISTERI INDONESIA", font=_font("BarlowCondensed-SemiBold.ttf", 28), fill=MUTED)

    # Judul utama 1 baris di safe-zone kiri (berhenti jauh sebelum pintu di x~1800)
    f_title = _font("Anton-Regular.ttf", 104)
    part1 = "SUDUT LORONG "
    part2 = "SUNYI"
    d.text((tx, 594), part1, font=f_title, fill=PAPER)
    w1 = d.textlength(part1, font=f_title)
    d.text((tx + w1, 594), part2, font=f_title, fill=ORANGE)

    # Garis aksen oranye
    d.rectangle([tx, 726, tx + 110, 732], fill=ORANGE)

    # Tagline & jadwal
    d.text((tx, 748), "Kisah yang tidak selesai di siang hari.", font=_font("BarlowCondensed-Medium.ttf", 40), fill=PAPER)
    d.text((tx, 804), "SELASA · KAMIS · SABTU · 20.30 WIB", font=_font("BarlowCondensed-Bold.ttf", 28), fill=ORANGE)

    img.save(BRAND / "banner-2560x1440.png", optimize=True)

    # Safe-area preview
    prev = img.copy().convert("RGBA")
    pd = ImageDraw.Draw(prev)
    pd.rectangle([507, 508, 2053, 931], outline=(0, 220, 180, 210), width=4)
    pd.rectangle([0, 508, 2560, 931], outline=(255, 255, 255, 110), width=2)
    prev.convert("RGB").save(BRAND / "banner-preview-safe.png")
    print("[OK] banner-2560x1440.png & banner-preview-safe.png dibuat")


def main() -> None:
    raw_logo = pathlib.Path(r"C:\Users\Kasubid-IT\.gemini\antigravity\brain\9eeb3972-6188-44e6-a1cc-e0d78443473b\logo_raw_1795018991297.jpg")
    raw_banner = pathlib.Path(r"C:\Users\Kasubid-IT\.gemini\antigravity\brain\9eeb3972-6188-44e6-a1cc-e0d78443473b\banner_bg_raw_1795018977203.jpg")
    build_logo(raw_logo)
    build_banner(raw_banner)


if __name__ == "__main__":
    main()
