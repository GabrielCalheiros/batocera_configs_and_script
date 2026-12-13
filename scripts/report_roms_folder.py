#!/usr/bin/env python3
"""Audita pastas de ROMs do Batocera contra `gamelist.xml` e gera relatórios locais."""

from __future__ import annotations

import argparse
import os
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Set

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ROMS_DIR = Path("/mnt/batocera/roms")
DEFAULT_OUTPUT_DIR = REPO_ROOT / "output"

IGNORED_FOLDERS = {"images", "manuals", "videos", "media"}
IGNORED_FILES = {"gamelist.xml", "_info.txt", "gamelist.backup.xml"}

IGNORED_SYSTEMS = {
    "daphne",
    "ps3",  # system with subfolder, check out manually
    "gong",
    "sonic-mania",
    "windows_installers",
    "sonic3-air",
    "ports",
    "arduboy",
    "abuse",
    "cannonball",
    "cavestory",
    "cdogs",
    "ps4",
    "cgenius",
    "coco",
    "corsixth",
    "devilutionx",
    "doom3",
    "dxx-rebirth",
    "ecwolf",
    "steam",
    "superbroswar",
    "sonicretro",
    "systemsp",
    "theforceengine",
    "eduke32",
    "etlegacy",
    "pico",
    "tyrian",
    "reminiscence",
    "pokemini",
    "gamecom",
    "hurrican",
    "fallout1-ce",
    "fallout2-ce",
    "openjazz",
    "prboom",
    "gzdoom",
    "moonlight",
    "mrboom",
    "vitaquake2",
    "o2em",
    "thextech",
    "zc210",
    "fury",
    "openlara",
    "plugnplay",
    "tyrquake",
    "vgmplay",
    "xrick",
    "odcommander",
    "sgb",
    "vpinball",
    "sdlpop",
    "rott",
    "raze",
    "iortcw",
    "hcl",
    "fpinball",
    "jazz2",
    "xash3d_fwgs",
    "quake3",
    "vis",
}

REPORT_COLUMNS = ["ROM File", "Status", "Thumbnail", "Manual", "Image", "Marked for deletion"]
SUMMARY_COLUMNS = [
    "System",
    "Gamelist Status",
    "ROM Files Count",
    "Gamelist Games Count",
    "Thumbnail XML Count",
    "Manual XML Count",
    "Image XML Count",
]


def normalize_path(p_str: Optional[str]) -> str:
    if not p_str:
        return ""
    clean = p_str.replace("\\", "/")
    if clean.startswith("./"):
        clean = clean[2:]
    return clean.strip().lower()


def check_media_status(system_path: Path, media_path_val: Optional[str]) -> str:
    if not media_path_val:
        return "Missing in XML"
    clean_p = media_path_val.replace("\\", "/")
    if clean_p.startswith("./"):
        clean_p = clean_p[2:]
    full_path = system_path / clean_p
    return "Exists" if full_path.is_file() else "Missing File"


def extract_media_statuses(system_path: Path, game_el: ET.Element) -> tuple[str, str, str]:
    """Retorna (thumbnail_status, manual_status, image_status) para um <game>."""
    statuses = []
    for tag in ("thumbnail", "manual", "image"):
        node = game_el.find(tag)
        val = node.text if node is not None else None
        statuses.append(check_media_status(system_path, val))
    return statuses[0], statuses[1], statuses[2]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audita ROMs do Batocera vs gamelist.xml.")
    parser.add_argument("--roms-dir", type=Path, default=DEFAULT_ROMS_DIR, help="Diretório de ROMs.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Diretório de saída.")
    parser.add_argument("--systems", nargs="*", help="Opcional: auditar apenas os sistemas informados.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    roms_dir: Path = args.roms_dir
    output_dir: Path = args.output_dir
    roms_output_dir = output_dir / "roms"
    main_report_path = output_dir / "main_report.xlsx"

    if not roms_dir.is_dir():
        print(f"Error: ROM directory {roms_dir} does not exist.")
        return 1

    output_dir.mkdir(parents=True, exist_ok=True)
    roms_output_dir.mkdir(parents=True, exist_ok=True)

    filter_set: Optional[Set[str]] = set(args.systems) if args.systems else None
    system_folders = sorted(
        [
            f
            for f in roms_dir.iterdir()
            if f.is_dir()
            and f.name not in IGNORED_SYSTEMS
            and (filter_set is None or f.name in filter_set)
        ],
        key=lambda x: x.name.lower(),
    )

    systems_summary: List[Dict[str, object]] = []

    for sys_dir in system_folders:
        sys_name = sys_dir.name
        print(f"Processing system: {sys_name}...")

        gamelist_path = sys_dir / "gamelist.xml"
        has_gamelist = gamelist_path.exists()
        gamelist_status = "gamelist included" if has_gamelist else "no gamelist file"

        disk_files: Dict[str, Path] = {}
        for root, dirs, files in os.walk(sys_dir):
            dirs[:] = [d for d in dirs if d not in IGNORED_FOLDERS]
            for file in files:
                if file in IGNORED_FILES:
                    continue
                full_path = Path(root) / file
                rel_path = str(full_path.relative_to(sys_dir)).replace("\\", "/")
                disk_files[normalize_path(rel_path)] = full_path

        games_by_path: Dict[str, ET.Element] = {}
        gamelist_games_count = 0
        thumb_xml_count = 0
        manual_xml_count = 0
        image_xml_count = 0

        if has_gamelist:
            try:
                tree = ET.parse(gamelist_path)
                games = tree.getroot().findall("game")
                gamelist_games_count = len(games)
                for game in games:
                    path_node = game.find("path")
                    if path_node is not None and path_node.text:
                        games_by_path[normalize_path(path_node.text)] = game
                        if (n := game.find("thumbnail")) is not None and n.text:
                            thumb_xml_count += 1
                        if (n := game.find("manual")) is not None and n.text:
                            manual_xml_count += 1
                        if (n := game.find("image")) is not None and n.text:
                            image_xml_count += 1
            except Exception as exc:
                print(f"  Error parsing gamelist.xml for {sys_name}: {exc}")
                gamelist_status = "error parsing gamelist"

        system_rows: List[Dict[str, str]] = []
        for norm_path in set(disk_files) | set(games_by_path):
            if norm_path in disk_files:
                rom_file_path = str(disk_files[norm_path])
            else:
                path_val = games_by_path[norm_path].find("path").text or ""
                clean_p = path_val.replace("\\", "/").removeprefix("./")
                rom_file_path = str(sys_dir / clean_p)

            if not has_gamelist:
                status = "not in gamelist file"
                thumb_status = manual_status = image_status = "no gamelist file"
            elif norm_path in disk_files and norm_path in games_by_path:
                status = "gamelist included"
                thumb_status, manual_status, image_status = extract_media_statuses(sys_dir, games_by_path[norm_path])
            elif norm_path in disk_files:
                status = "not in gamelist file"
                thumb_status = manual_status = image_status = "N/A"
            else:
                status = "missing file on disk"
                thumb_status, manual_status, image_status = extract_media_statuses(sys_dir, games_by_path[norm_path])

            marked_for_deletion = "No" if (thumb_status == "Exists" and image_status == "Exists") else "Yes"
            system_rows.append(
                {
                    "ROM File": rom_file_path,
                    "Status": status,
                    "Manual": manual_status,
                    "Thumbnail": thumb_status,
                    "Image": image_status,
                    "Marked for deletion": marked_for_deletion,
                }
            )

        system_rows.sort(key=lambda r: r["ROM File"].lower())
        sys_df = pd.DataFrame(system_rows, columns=REPORT_COLUMNS)
        sys_excel_path = roms_output_dir / f"{sys_name}.xlsx"
        try:
            sys_df.to_excel(sys_excel_path, index=False)
        except Exception as exc:
            print(f"  Error writing Excel for {sys_name}: {exc}")

        delete_list = [row["ROM File"] for row in system_rows if row["Marked for deletion"] == "Yes"]
        delete_txt_path = roms_output_dir / f"{sys_name}_to_delete.txt"
        try:
            if delete_list:
                delete_txt_path.write_text("\n".join(delete_list) + "\n", encoding="utf-8")
            elif delete_txt_path.exists():
                delete_txt_path.unlink()
        except Exception as exc:
            print(f"  Error writing deletion list for {sys_name}: {exc}")

        systems_summary.append(
            {
                "System": sys_name,
                "Gamelist Status": gamelist_status,
                "ROM Files Count": len(disk_files),
                "Gamelist Games Count": gamelist_games_count,
                "Thumbnail XML Count": thumb_xml_count,
                "Manual XML Count": manual_xml_count,
                "Image XML Count": image_xml_count,
            }
        )

    main_df = pd.DataFrame(systems_summary, columns=SUMMARY_COLUMNS)
    try:
        main_df.to_excel(main_report_path, index=False)
        print(f"\nSuccessfully generated main report at {main_report_path}")
    except Exception as exc:
        print(f"Error writing main report: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
