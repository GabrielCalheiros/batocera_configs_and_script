#!/usr/bin/env python3
"""Converte arquivos .nfo (MediaElch/TMM) em gamelist.xml do EmulationStation sem duplicar imagens."""

from __future__ import annotations

import argparse
import hashlib
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    from PIL import Image, ImageOps
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

VIDEO_EXTS = {".mkv", ".mp4", ".avi", ".webm", ".m4v", ".mov", ".ts", ".m2ts"}
IGNORE_DIRS = {".actors", "extrafanart", "extrathumbs", "trailers", "lost+found"}
DEFAULT_MEDIA_ROOT = Path("/mnt/batocera/Media_Library")
DEFAULT_FOLDERS = ["Movies", "Series", "Animations", "Documentaries"]


def rel_es_path(root: Path, target: Path) -> str:
    return "./" + str(target.relative_to(root)).replace("\\", "/")


def format_es_date(raw: Optional[str]) -> str:
    if not raw:
        return ""
    s = raw.strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return f"{m.group(1)}{m.group(2)}{m.group(3)}T000000"
    m_yr = re.match(r"^(\d{4})$", s)
    if m_yr:
        return f"{m_yr.group(1)}0101T000000"
    return ""


def parse_rating(el: ET.Element) -> str:
    val = el.findtext("rating")
    if not val:
        r_node = el.find("./ratings/rating")
        if r_node is not None:
            val = r_node.findtext("value")
    if not val:
        return ""
    try:
        num = float(val.strip())
        if num > 1.0:
            num = num / 10.0
        return f"{max(0.0, min(1.0, num)):.2f}"
    except ValueError:
        return ""


def parse_nfo(nfo_path: Path) -> Dict[str, str]:
    if not nfo_path.is_file():
        return {}
    try:
        root = ET.parse(nfo_path).getroot()
    except Exception:
        return {}

    genres = [g.text.strip() for g in root.findall("genre") if g.text and g.text.strip()]
    studios = [s.text.strip() for s in root.findall("studio") if s.text and s.text.strip()]
    directors = [d.text.strip() for d in root.findall("director") if d.text and d.text.strip()]
    desc = (root.findtext("plot") or root.findtext("outline") or "").strip()
    date_raw = root.findtext("premiered") or root.findtext("aired") or root.findtext("year")

    return {
        "name": (root.findtext("title") or "").strip(),
        "desc": desc,
        "genre": ", ".join(genres),
        "rating": parse_rating(root),
        "releasedate": format_es_date(date_raw),
        "developer": ", ".join(directors),
        "publisher": ", ".join(studios),
    }


def first_existing(candidates: List[Path]) -> Optional[Path]:
    for c in candidates:
        if c.is_file():
            return c
    return None


def find_movie_artwork(folder: Path, video_stem: str) -> Dict[str, Optional[Path]]:
    poster = first_existing([
        folder / f"{video_stem}-poster.jpg",
        folder / f"{video_stem}-poster.png",
        folder / "poster.jpg",
        folder / "poster.png",
        folder / "folder.jpg",
        folder / "pic.png",
    ])
    fanart = first_existing([
        folder / f"{video_stem}-fanart.jpg",
        folder / f"{video_stem}-fanart.png",
        folder / f"{video_stem}-landscape.jpg",
        folder / f"{video_stem}-landscape.png",
        folder / "fanart.jpg",
        folder / "fanart.png",
        folder / "landscape.jpg",
        folder / "landscape.png",
    ])
    return {
        "image": fanart or poster,
        "thumbnail": poster,
        "marquee": first_existing([
            folder / f"{video_stem}-clearlogo.png",
            folder / "clearlogo.png",
        ]),
    }


CACHE_SPECS: Dict[str, Tuple[Tuple[int, int], str]] = {
    "image": ((1600, 900), "JPEG"),
    "thumbnail": ((800, 1200), "JPEG"),
    "marquee": ((800, 400), "PNG"),
}


def get_cached_art(
    cat_dir: Path,
    src: Path,
    art_tag: str,
    resize: bool = True,
    dry_run: bool = False,
    force_cache: bool = False,
) -> Path:
    if not resize or not HAS_PIL or art_tag not in CACHE_SPECS:
        return src

    max_size, fmt = CACHE_SPECS[art_tag]
    ext = ".jpg" if fmt == "JPEG" else ".png"
    rel_key = str(src.relative_to(cat_dir)).encode("utf-8", errors="ignore")
    digest = hashlib.md5(rel_key).hexdigest()[:10]
    cache_dir = cat_dir / ".es_cache"
    dst = cache_dir / f"{art_tag}_{digest}{ext}"

    if dry_run:
        return dst

    if not force_cache and dst.is_file() and dst.stat().st_mtime >= src.stat().st_mtime:
        return dst

    cache_dir.mkdir(parents=True, exist_ok=True)
    try:
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im)
            if fmt == "JPEG" and im.mode in ("RGBA", "P", "LA"):
                im = im.convert("RGB")
            elif fmt == "JPEG" and im.mode != "RGB":
                im = im.convert("RGB")
            im.thumbnail(max_size, Image.Resampling.LANCZOS)
            if fmt == "JPEG":
                q = 90 if art_tag == "thumbnail" else 88
                im.save(dst, format="JPEG", quality=q, optimize=True)
            else:
                im.save(dst, format="PNG", optimize=True)
        return dst
    except Exception:
        return src


def add_entry(
    parent: ET.Element,
    tag: str,
    root_dir: Path,
    item_path: Path,
    meta: Dict[str, str],
    art: Dict[str, Optional[Path]],
    fallback_name: str,
    resize: bool = True,
    dry_run: bool = False,
    force_cache: bool = False,
) -> None:
    el = ET.SubElement(parent, tag)
    ET.SubElement(el, "path").text = rel_es_path(root_dir, item_path)
    ET.SubElement(el, "name").text = meta.get("name") or fallback_name
    for key in ("desc", "releasedate", "rating", "genre", "developer", "publisher"):
        if meta.get(key):
            ET.SubElement(el, key).text = meta[key]
    for art_tag in ("image", "thumbnail", "marquee"):
        src_art = art.get(art_tag)
        if src_art:
            final_art = get_cached_art(root_dir, src_art, art_tag, resize=resize, dry_run=dry_run, force_cache=force_cache)
            ET.SubElement(el, art_tag).text = rel_es_path(root_dir, final_art)


def list_videos(folder: Path) -> List[Path]:
    return sorted(
        [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTS],
        key=lambda p: p.name.lower(),
    )


def find_season_poster(show_dir: Path, season_dir: Path) -> Optional[Path]:
    m = re.search(r"(\d+)", season_dir.name)
    candidates = [season_dir / "poster.jpg", season_dir / "folder.jpg"]
    if m:
        num = f"{int(m.group(1)):02d}"
        candidates.insert(0, show_dir / f"season{num}-poster.jpg")
        candidates.insert(1, show_dir / f"season{num}-poster.png")
    elif "special" in season_dir.name.lower():
        candidates.insert(0, show_dir / "season-specials-poster.jpg")
    return first_existing(candidates)


def sync_category_folder(cat_dir: Path, dry_run: bool = False, resize: bool = True, force_cache: bool = False) -> int:
    if not cat_dir.is_dir():
        print(f"Skipping missing folder: {cat_dir}")
        return 0

    gamelist_root = ET.Element("gameList")
    count_items = 0

    # Vídeos soltos na raiz da categoria
    for vid in list_videos(cat_dir):
        meta = parse_nfo(vid.with_suffix(".nfo"))
        art = find_movie_artwork(cat_dir, vid.stem)
        add_entry(gamelist_root, "game", cat_dir, vid, meta, art, vid.stem, resize=resize, dry_run=dry_run, force_cache=force_cache)
        count_items += 1

    subdirs = sorted(
        [d for d in cat_dir.iterdir() if d.is_dir() and d.name not in IGNORE_DIRS and not d.name.startswith(".")],
        key=lambda p: p.name.lower(),
    )

    for item_dir in subdirs:
        tvshow_nfo = item_dir / "tvshow.nfo"
        direct_videos = list_videos(item_dir)
        child_dirs = sorted(
            [d for d in item_dir.iterdir() if d.is_dir() and d.name not in IGNORE_DIRS and not d.name.startswith(".")],
            key=lambda p: p.name.lower(),
        )
        is_series = tvshow_nfo.is_file() or len(direct_videos) > 1 or any(
            list_videos(cd) for cd in child_dirs
        )

        if not is_series and len(direct_videos) == 1:
            vid = direct_videos[0]
            nfo = first_existing([vid.with_suffix(".nfo"), item_dir / "movie.nfo"])
            meta = parse_nfo(nfo) if nfo else {}
            art = find_movie_artwork(item_dir, vid.stem)
            add_entry(gamelist_root, "game", cat_dir, vid, meta, art, item_dir.name, resize=resize, dry_run=dry_run, force_cache=force_cache)
            count_items += 1
            continue

        if not direct_videos and not child_dirs:
            continue

        # Série / pasta multi-episódio -> <folder>
        show_meta = parse_nfo(tvshow_nfo)
        show_poster = first_existing([item_dir / "poster.jpg", item_dir / "poster.png", item_dir / "folder.jpg"])
        show_fanart = first_existing([item_dir / "fanart.jpg", item_dir / "fanart.png", item_dir / "landscape.jpg"])
        show_art = {
            "image": show_fanart or show_poster,
            "thumbnail": show_poster,
            "marquee": first_existing([item_dir / "clearlogo.png"]),
        }
        add_entry(gamelist_root, "folder", cat_dir, item_dir, show_meta, show_art, item_dir.name, resize=resize, dry_run=dry_run, force_cache=force_cache)
        count_items += 1

        # Episódios diretos na pasta da série (temporada única)
        for ep in direct_videos:
            ep_meta = parse_nfo(ep.with_suffix(".nfo"))
            ep_thumb = first_existing([ep.with_name(f"{ep.stem}-thumb.jpg"), ep.with_name(f"{ep.stem}-thumb.png")])
            ep_art = {
                "image": ep_thumb or show_art["image"],
                "thumbnail": show_art["thumbnail"],
                "marquee": show_art["marquee"],
            }
            add_entry(gamelist_root, "game", cat_dir, ep, ep_meta, ep_art, ep.stem, resize=resize, dry_run=dry_run, force_cache=force_cache)
            count_items += 1

        # Subpastas de temporadas (Season XX)
        for season_dir in child_dirs:
            season_vids = list_videos(season_dir)
            if not season_vids:
                continue
            s_poster = find_season_poster(item_dir, season_dir) or show_art["thumbnail"]
            add_entry(
                gamelist_root,
                "folder",
                cat_dir,
                season_dir,
                {"name": season_dir.name},
                {"image": show_art["image"], "thumbnail": s_poster, "marquee": show_art["marquee"]},
                season_dir.name,
                resize=resize,
                dry_run=dry_run,
                force_cache=force_cache,
            )
            count_items += 1
            for ep in season_vids:
                ep_meta = parse_nfo(ep.with_suffix(".nfo"))
                ep_thumb = first_existing([ep.with_name(f"{ep.stem}-thumb.jpg"), ep.with_name(f"{ep.stem}-thumb.png")])
                ep_art = {
                    "image": ep_thumb or show_art["image"],
                    "thumbnail": s_poster,
                    "marquee": show_art["marquee"],
                }
                add_entry(gamelist_root, "game", cat_dir, ep, ep_meta, ep_art, ep.stem, resize=resize, dry_run=dry_run, force_cache=force_cache)
                count_items += 1

    out_xml = cat_dir / "gamelist.xml"
    if dry_run:
        print(f"[DRY-RUN] {cat_dir.name}: {count_items} entries -> {out_xml}")
        return count_items

    ET.indent(gamelist_root, space="  ")
    ET.ElementTree(gamelist_root).write(out_xml, encoding="utf-8", xml_declaration=True)
    print(f"Synced {cat_dir.name}: {count_items} entries -> {out_xml}")
    return count_items


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sincroniza .nfo do MediaElch/TMM para gamelist.xml.")
    parser.add_argument("--media-root", type=Path, default=DEFAULT_MEDIA_ROOT, help="Raiz da Media_Library.")
    parser.add_argument("--folders", nargs="*", default=DEFAULT_FOLDERS, help="Subpastas para sincronizar.")
    parser.add_argument("--dry-run", action="store_true", help="Simula sem gravar gamelist.xml.")
    parser.add_argument("--no-resize", action="store_true", help="Usa imagens originais sem gerar cache redimensionado.")
    parser.add_argument("--force-cache", action="store_true", help="Regenera o cache redimensionado mesmo se já existir.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.media_root.is_dir():
        print(f"Error: Media root not found: {args.media_root}")
        return 1
    resize = not args.no_resize
    if resize and not HAS_PIL:
        print("Warning: Pillow (PIL) not found; falling back to original image sizes.")
    for folder_name in args.folders:
        sync_category_folder(args.media_root / folder_name, dry_run=args.dry_run, resize=resize, force_cache=args.force_cache)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
