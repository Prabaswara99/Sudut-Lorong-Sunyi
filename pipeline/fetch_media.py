#!/usr/bin/env python3
"""Cari atau unduh foto Wikimedia Commons beserta sidecar .credit.json."""
import argparse
import json
import pathlib
import re
import time
import urllib.parse
import urllib.request

from common import load_episode

HEADERS = {"User-Agent": "SudutLorongSunyiBot/2.0 (https://commons.wikimedia.org; media-research)"}


def _api(params: dict, tries: int = 6) -> dict:
    params = {**params, "format": "json"}
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=40) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            print(f"  [retry {attempt}/{tries}] API error: {exc}", flush=True)
            time.sleep(min(15, attempt * 3))
    raise RuntimeError("Wikimedia Commons API gagal setelah beberapa kali percobaan")


def search_commons(query: str, limit: int = 12) -> None:
    data = _api({
        "action": "query",
        "generator": "search",
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|size",
    })
    pages = (data.get("query") or {}).get("pages", {})
    for pg in pages.values():
        ii = pg.get("imageinfo", [{}])[0]
        em = ii.get("extmetadata", {})
        clean = lambda k: re.sub(r"<[^>]+>", "", (em.get(k, {}).get("value") or "")).strip()
        print(f"  {ii.get('width')}x{ii.get('height')} | {clean('LicenseShortName')} | {clean('Artist')[:40]} | {pg['title']}")


def grab_file(title: str, dest: pathlib.Path, width: int = 2560) -> None:
    data = _api({
        "action": "query",
        "titles": title,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|size",
    })
    pages = data["query"]["pages"]
    pg = next(iter(pages.values()))
    ii = pg["imageinfo"][0]
    em = ii.get("extmetadata", {})
    clean = lambda k: re.sub(r"<[^>]+>", "", (em.get(k, {}).get("value") or "")).strip()
    meta = {
        "file": dest.name,
        "source": "Wikimedia Commons",
        "title": title,
        "artist": clean("Artist"),
        "license": clean("LicenseShortName"),
        "page": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
        "url": ii["url"],
    }
    fname = title.split(":", 1)[1]
    dl_url = ii["url"]
    if width and ii.get("width") and ii["width"] > width:
        dl_url = f"https://commons.wikimedia.org/wiki/Special:FilePath/{urllib.parse.quote(fname)}?width={width}"
    for attempt in range(1, 6):
        try:
            req = urllib.request.Request(dl_url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=120) as resp:
                dest.write_bytes(resp.read())
            break
        except Exception as exc:
            print(f"  [dl retry {attempt}/5] {dest.name}: {exc}", flush=True)
            if attempt == 5:
                raise
            time.sleep(attempt * 5)
    (dest.parent / f"{dest.name}.credit.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[OK] {dest.name} ({meta['license']})")


def verify_episode_assets(ep_id: str) -> None:
    ep_path, ep = load_episode(ep_id)
    assets_dir = ep_path / "assets"
    missing = []
    for sc in ep.get("scenes", []):
        candidates = [sc.get("photo"), (sc.get("inset") or {}).get("photo")]
        for sh in sc.get("shots") or []:
            m = sh.get("map") or {}
            candidates.extend([
                sh.get("photo"),
                sh.get("video"),
                m.get("image"),
                m.get("bgPhoto"),
                m.get("revealPhoto"),
                (sh.get("evidence") or {}).get("photo"),
                (sh.get("quote") or {}).get("photo"),
            ])
        for key in candidates:
            if not key:
                continue
            p = assets_dir / key
            c = assets_dir / f"{key}.credit.json"
            if not p.exists() or not c.exists():
                missing.append((key, p.exists(), c.exists()))
    if missing:
        for name, has_img, has_cred in missing:
            print(f"[MISSING] {name}: image={has_img}, credit={has_cred}")
        raise SystemExit(1)
    print(f"[OK] Semua foto & .credit.json untuk {ep_id} lengkap.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", help="Verifikasi aset milik episode tertentu")
    ap.add_argument("--search", help="Kata kunci pencarian Wikimedia Commons")
    ap.add_argument("--grab", nargs=2, metavar=("COMMONS_TITLE", "DEST_PATH"), help="Unduh file spesifik")
    args = ap.parse_args()

    if args.search:
        search_commons(args.search)
    if args.grab:
        grab_file(args.grab[0], pathlib.Path(args.grab[1]))
    if args.episode:
        verify_episode_assets(args.episode)


if __name__ == "__main__":
    main()
