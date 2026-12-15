#!/usr/bin/env python3
"""Audita pastas de ROMs do Batocera contra `gamelist.xml`, detecta jogos em pasta e outliers de capa."""

from __future__ import annotations

import argparse
import os
import statistics
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import pandas as pd
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ROMS_DIR = Path("/mnt/batocera/roms")
DEFAULT_OUTPUT_DIR = REPO_ROOT / "output"
DEFAULT_SYSTEMS_XLSX = REPO_ROOT / "data" / "BAtocera Systems.xlsx"

IGNORED_FOLDERS = {"images", "manuals", "videos", "media", "downloaded_images"}
IGNORED_FILES = {"gamelist.xml", "_info.txt", "gamelist.backup.xml", "gamelist.xml.old"}
IGNORED_SUFFIXES = {".keys"}

# Sistemas onde jogos frequentemente ficam em subpastas (ex: .pc, .wine, pastas de jogo)
FOLDER_GAME_SYSTEMS = {"windows", "ps3", "scummvm", "dos", "mugen", "daphne", "singe", "pygame", "ports"}
FOLDER_GAME_SUFFIXES = (".pc", ".wine", ".ps3", ".scummvm", ".dos")

IGNORED_SYSTEMS = {
    "daphne",
    "ps3",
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

REPORT_COLUMNS = [
    "ROM File",
    "ROM Type",
    "Needs Review",
    "Status",
    "Thumbnail",
    "Manual",
    "Image",
    "Cover Dimensions",
    "Cover Orientation",
    "Cover Outlier",
    "Marked for deletion",
]

SUMMARY_COLUMNS = [
    "System short name",
    "Rom folder name",
    "Full name/alternative names",
    "Release period",
    "Generation",
    "Category",
    "Manufacturer",
    "Has Games",
    "Gamelist Status",
    "ROM Files Count",
    "Folder Games Count",
    "WSquashFS Count",
    "Gamelist Games Count",
    "Thumbnail XML Count",
    "Manual XML Count",
    "Image XML Count",
    "Dominant Cover Orientation",
    "Cover Outliers Count",
]


def normalize_path(p_str: Optional[str]) -> str:
    if not p_str:
        return ""
    clean = p_str.replace("\\", "/")
    if clean.startswith("./"):
        clean = clean[2:]
    return clean.strip().lower()


def resolve_media_file(system_path: Path, media_path_val: Optional[str]) -> Tuple[str, Optional[Path]]:
    if not media_path_val:
        return "Missing in XML", None
    clean_p = media_path_val.replace("\\", "/").removeprefix("./")
    full_path = system_path / clean_p
    if full_path.is_file():
        return "Exists", full_path
    return "Missing File", None


def extract_media_info(system_path: Path, game_el: ET.Element) -> Tuple[str, str, str, Optional[Path]]:
    """Retorna (thumbnail_status, manual_status, image_status, image_path)."""
    thumb_node = game_el.find("thumbnail")
    manual_node = game_el.find("manual")
    image_node = game_el.find("image")

    thumb_status, _ = resolve_media_file(system_path, thumb_node.text if thumb_node is not None else None)
    manual_status, _ = resolve_media_file(system_path, manual_node.text if manual_node is not None else None)
    image_status, image_path = resolve_media_file(system_path, image_node.text if image_node is not None else None)
    return thumb_status, manual_status, image_status, image_path


def get_image_metrics(image_path: Optional[Path]) -> Tuple[str, str, Optional[float]]:
    """Lê dimensões da capa e classifica orientação (Landscape/Portrait/Square)."""
    if not image_path:
        return "-", "-", None
    try:
        with Image.open(image_path) as img:
            w, h = img.size
        if w <= 0 or h <= 0:
            return "-", "-", None
        ratio = w / h
        if ratio > 1.08:
            orient = "Landscape"
        elif ratio < 0.92:
            orient = "Portrait"
        else:
            orient = "Square"
        return f"{w}x{h}", orient, ratio
    except Exception:
        return "Error", "Error", None


def classify_rom_entry(sys_name: str, entry_path: Path, exists_on_disk: bool) -> Tuple[str, str]:
    """Classifica tipo de ROM e se precisa revisão (ex.: pasta -> .wsquashfs)."""
    if not exists_on_disk:
        return "Missing on Disk", "No"
    name_low = entry_path.name.lower()
    if entry_path.is_dir():
        if sys_name == "windows":
            return f"Folder ({entry_path.suffix or 'dir'})", "Convert Folder -> .wsquashfs"
        return f"Folder ({entry_path.suffix or 'dir'})", "Folder Game (Verify)"
    if name_low.endswith(".wsquashfs"):
        return "SquashFS (.wsquashfs)", "No"
    ext = entry_path.suffix.lower() or "no-ext"
    return f"File ({ext})", "No"


def scan_disk_entries(sys_dir: Path, sys_name: str) -> Dict[str, Path]:
    """Lista ROMs no disco tratando jogos em pasta como entradas únicas."""
    disk_entries: Dict[str, Path] = {}
    for root, dirs, files in os.walk(sys_dir):
        root_path = Path(root)
        # Poda pastas de mídia e pastas-jogo para não listar arquivos internos (.dll/.exe)
        kept_dirs = []
        for d in dirs:
            d_low = d.lower()
            if d_low in IGNORED_FOLDERS:
                continue
            d_path = root_path / d
            is_game_dir = d_low.endswith(FOLDER_GAME_SUFFIXES) or (
                sys_name in FOLDER_GAME_SYSTEMS and root_path == sys_dir
            )
            if is_game_dir:
                rel = str(d_path.relative_to(sys_dir)).replace("\\", "/")
                disk_entries[normalize_path(rel)] = d_path
            else:
                kept_dirs.append(d)
        dirs[:] = kept_dirs

        for file in files:
            if file in IGNORED_FILES or Path(file).suffix.lower() in IGNORED_SUFFIXES:
                continue
            full_path = root_path / file
            rel = str(full_path.relative_to(sys_dir)).replace("\\", "/")
            disk_entries[normalize_path(rel)] = full_path
    return disk_entries


def load_systems_metadata(xlsx_path: Path) -> Dict[str, Dict[str, str]]:
    """Carrega metadados de BAtocera Systems.xlsx indexados por short name / folder name."""
    if not xlsx_path.is_file():
        return {}
    df = pd.read_excel(xlsx_path)
    meta: Dict[str, Dict[str, str]] = {}
    for _, row in df.iterrows():
        def clean(col: str) -> str:
            val = row.get(col)
            if pd.isna(val):
                return ""
            s = str(val).strip()
            return "" if s.lower() == "nan" else s

        short = clean("System short name")
        folder = clean("Rom folder name")
        gen_menu = clean("Generation (For Batocera Menu)") or clean("Generation")
        record = {
            "System short name": short or folder,
            "Rom folder name": folder or short,
            "Full name/alternative names": clean("Full name/alternative names"),
            "Release period": clean("Release period"),
            "Generation": gen_menu,
            "Category": clean("Category"),
            "Manufacturer": clean("Manufacturer"),
        }
        if short:
            meta[short.lower()] = record
        if folder:
            meta[folder.lower()] = record
    return meta


def render_markdown_report(
    md_path: Path,
    systems_details: List[Dict[str, object]],
) -> None:
    """Gera relatório Markdown verboso por sistema com To-Do List agrupada no início."""
    todo_lines: List[str] = []
    empty_systems: List[str] = []

    for item in systems_details:
        summary = item["summary"]
        rows: List[Dict[str, str]] = item["rows"]
        sys_name = str(summary["Rom folder name"] or summary["System short name"])

        if summary["Has Games"] == "No" and summary["Gamelist Games Count"] == 0:
            empty_systems.append(sys_name)
            continue

        gamelist_status = str(summary["Gamelist Status"])
        if gamelist_status == "no gamelist file" and int(summary["ROM Files Count"]) > 0:
            todo_lines.append(
                f"- [ ] **{sys_name}**: Create/scrape `gamelist.xml` ({summary['ROM Files Count']} ROM(s) on disk without gamelist)"
            )
        elif gamelist_status == "error parsing gamelist":
            todo_lines.append(f"- [ ] **{sys_name}**: Fix malformed `gamelist.xml` (parse error)")

        not_in_gamelist = sum(1 for r in rows if r["Status"] == "not in gamelist file")
        missing_on_disk = sum(1 for r in rows if r["Status"] == "missing file on disk")
        missing_thumb = sum(1 for r in rows if r["Thumbnail"] in {"Missing in XML", "Missing File"})
        missing_image = sum(1 for r in rows if r["Image"] in {"Missing in XML", "Missing File"})
        folder_review = sum(1 for r in rows if r["Needs Review"] != "No")
        cover_outliers = sum(1 for r in rows if str(r["Cover Outlier"]).startswith("Yes"))
        dominant_orient = str(summary["Dominant Cover Orientation"])

        if gamelist_status == "gamelist included" and not_in_gamelist > 0:
            todo_lines.append(
                f"- [ ] **{sys_name}**: {not_in_gamelist} ROM(s) on disk not in `gamelist.xml` — scrape or delete"
            )
        if missing_on_disk > 0:
            todo_lines.append(
                f"- [ ] **{sys_name}**: {missing_on_disk} orphan entry(ies) in `gamelist.xml` (missing file on disk) — clean XML or restore ROM"
            )
        if missing_thumb > 0:
            todo_lines.append(
                f"- [ ] **{sys_name}**: {missing_thumb} game(s) without Thumbnail — scrape or delete"
            )
        if missing_image > 0:
            todo_lines.append(
                f"- [ ] **{sys_name}**: {missing_image} game(s) without Image — scrape or delete"
            )
        if folder_review > 0:
            action = "convert `.pc`/folder to `.wsquashfs` (case-by-case)" if sys_name == "windows" else "verify folder-based game(s)"
            todo_lines.append(f"- [ ] **{sys_name}**: {folder_review} folder game(s) — {action}")
        if cover_outliers > 0:
            dom_label = dominant_orient.split(" ")[0]
            todo_lines.append(
                f"- [ ] **{sys_name}**: {cover_outliers} cover(s) with mismatched orientation/ratio (vs {dom_label}) — re-scrape or replace"
            )
        if dominant_orient.startswith("Mixed"):
            todo_lines.append(
                f"- [ ] **{sys_name}**: Standardize mixed cover orientations ({dominant_orient})"
            )

    if empty_systems:
        todo_lines.append(
            f"- [ ] **Empty systems ({len(empty_systems)})**: Populate or ignore — {', '.join(f'`{s}`' for s in empty_systems)}"
        )

    lines: List[str] = [
        "# Batocera ROMs Library Report",
        "",
        f"Total systems audited: **{len(systems_details)}**",
        "",
        "## Library Perfection To-Do List (Grouped by System)",
        "",
    ]
    if todo_lines:
        lines.extend(todo_lines)
    else:
        lines.append("- [x] No library issues detected across audited systems!")
    lines.extend(["", "---", ""])

    for item in systems_details:
        summary = item["summary"]
        rows: List[Dict[str, str]] = item["rows"]
        sys_name = str(summary["Rom folder name"] or summary["System short name"])
        full_name = str(summary["Full name/alternative names"] or "")
        heading = f"## {sys_name}" + (f" — {full_name}" if full_name and full_name.lower() != sys_name.lower() else "")

        lines.append(heading)
        lines.append("")
        lines.append("### System Metadata")
        lines.append(f"- **System short name:** `{summary['System short name']}`")
        lines.append(f"- **ROM folder name:** `{summary['Rom folder name']}`")
        if full_name:
            lines.append(f"- **Full / alternative names:** {full_name}")
        if summary["Release period"]:
            lines.append(f"- **Release period:** {summary['Release period']}")
        if summary["Generation"]:
            lines.append(f"- **Generation:** {summary['Generation']}")
        if summary["Category"]:
            lines.append(f"- **Category:** {summary['Category']}")
        if summary["Manufacturer"]:
            lines.append(f"- **Manufacturer:** {summary['Manufacturer']}")
        lines.append("")

        lines.append("### Library & Audit Summary")
        lines.append(f"- **Has Games:** {summary['Has Games']}")
        lines.append(f"- **Gamelist Status:** {summary['Gamelist Status']}")
        lines.append(f"- **ROM Files Count:** {summary['ROM Files Count']}")
        lines.append(f"- **Folder Games Count:** {summary['Folder Games Count']}")
        lines.append(f"- **WSquashFS Count:** {summary['WSquashFS Count']}")
        lines.append(f"- **Gamelist Games Count:** {summary['Gamelist Games Count']}")
        lines.append(f"- **Thumbnail XML Count:** {summary['Thumbnail XML Count']}")
        lines.append(f"- **Manual XML Count:** {summary['Manual XML Count']}")
        lines.append(f"- **Image XML Count:** {summary['Image XML Count']}")
        lines.append(f"- **Dominant Cover Orientation:** {summary['Dominant Cover Orientation']}")
        lines.append(f"- **Cover Outliers Count:** {summary['Cover Outliers Count']}")

        not_in_gamelist = [r for r in rows if r["Status"] == "not in gamelist file"]
        missing_on_disk = [r for r in rows if r["Status"] == "missing file on disk"]
        marked_delete = [r for r in rows if r["Marked for deletion"] == "Yes"]
        folder_review = [r for r in rows if r["Needs Review"] != "No"]
        cover_outliers = [r for r in rows if str(r["Cover Outlier"]).startswith("Yes")]

        lines.append(f"- **Not in `gamelist.xml`:** {len(not_in_gamelist)}")
        lines.append(f"- **Missing file on disk (orphan XML entries):** {len(missing_on_disk)}")
        lines.append(f"- **Marked for deletion (missing Thumbnail or Image):** {len(marked_delete)}")
        lines.append("")

        if folder_review:
            lines.append("### Folder Games Needing Review")
            for r in folder_review:
                lines.append(f"- `{r['ROM File']}` — **{r['ROM Type']}** ({r['Needs Review']})")
            lines.append("")

        if cover_outliers:
            lines.append("### Cover Format / Orientation Outliers")
            for r in cover_outliers:
                lines.append(
                    f"- `{r['ROM File']}` — {r['Cover Dimensions']} ({r['Cover Orientation']}) — {r['Cover Outlier']}"
                )
            lines.append("")

        if not_in_gamelist:
            lines.append("### Files Not in `gamelist.xml`")
            for r in not_in_gamelist:
                lines.append(f"- `{r['ROM File']}` ({r['ROM Type']})")
            lines.append("")

        if missing_on_disk:
            lines.append("### Missing Files on Disk (Present in `gamelist.xml`)")
            for r in missing_on_disk:
                lines.append(f"- `{r['ROM File']}`")
            lines.append("")

        lines.append("---")
        lines.append("")

    md_path.write_text("\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audita ROMs do Batocera vs gamelist.xml.")
    parser.add_argument("--roms-dir", type=Path, default=DEFAULT_ROMS_DIR, help="Diretório de ROMs.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Diretório de saída.")
    parser.add_argument("--systems-xlsx", type=Path, default=DEFAULT_SYSTEMS_XLSX, help="Planilha BAtocera Systems.xlsx.")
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
    systems_meta = load_systems_metadata(args.systems_xlsx)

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
    systems_details: List[Dict[str, object]] = []
    total_systems = len(system_folders)

    for idx, sys_dir in enumerate(system_folders, start=1):
        sys_name = sys_dir.name
        print(f"\n[{idx}/{total_systems}] Processing system: {sys_name}", flush=True)

        gamelist_path = sys_dir / "gamelist.xml"
        has_gamelist = gamelist_path.exists()
        gamelist_status = "gamelist included" if has_gamelist else "no gamelist file"

        print(f"  -> [1/5] Scanning disk files in {sys_dir}...", flush=True)
        disk_entries = scan_disk_entries(sys_dir, sys_name)
        print(f"     Found {len(disk_entries)} entries on disk.", flush=True)

        games_by_path: Dict[str, ET.Element] = {}
        gamelist_games_count = thumb_xml_count = manual_xml_count = image_xml_count = 0

        print("  -> [2/5] Parsing gamelist.xml...", flush=True)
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
                print(f"     Error parsing gamelist.xml for {sys_name}: {exc}", flush=True)
                gamelist_status = "error parsing gamelist"

        raw_rows: List[Tuple[Dict[str, str], Optional[float]]] = []
        ratios: List[float] = []
        orient_counter: Counter[str] = Counter()
        folder_count = 0
        wsquashfs_count = 0

        all_paths = set(disk_entries) | set(games_by_path)
        total_entries = len(all_paths)
        print(f"  -> [3/5] Auditing {total_entries} entries & checking cover dimensions...", flush=True)
        for entry_idx, norm_path in enumerate(all_paths, start=1):
            if total_entries >= 100 and entry_idx % 100 == 0:
                print(f"     ... checked {entry_idx}/{total_entries} entries", flush=True)
            exists_on_disk = norm_path in disk_entries
            if exists_on_disk:
                entry_path = disk_entries[norm_path]
                rom_file_path = str(entry_path)
            else:
                path_val = games_by_path[norm_path].find("path").text or ""
                clean_p = path_val.replace("\\", "/").removeprefix("./")
                entry_path = sys_dir / clean_p
                rom_file_path = str(entry_path)

            rom_type, needs_review = classify_rom_entry(sys_name, entry_path, exists_on_disk)
            if rom_type.startswith("Folder"):
                folder_count += 1
            elif rom_type == "SquashFS (.wsquashfs)":
                wsquashfs_count += 1

            image_path: Optional[Path] = None
            if not has_gamelist:
                status = "not in gamelist file"
                thumb_status = manual_status = image_status = "no gamelist file"
            elif exists_on_disk and norm_path in games_by_path:
                status = "gamelist included"
                thumb_status, manual_status, image_status, image_path = extract_media_info(
                    sys_dir, games_by_path[norm_path]
                )
            elif exists_on_disk:
                status = "not in gamelist file"
                thumb_status = manual_status = image_status = "N/A"
            else:
                status = "missing file on disk"
                thumb_status, manual_status, image_status, image_path = extract_media_info(
                    sys_dir, games_by_path[norm_path]
                )

            dims_str, orient_str, ratio = get_image_metrics(image_path)
            if ratio is not None:
                ratios.append(ratio)
                orient_counter[orient_str] += 1

            marked_for_deletion = "No" if (thumb_status == "Exists" and image_status == "Exists") else "Yes"
            raw_rows.append(
                (
                    {
                        "ROM File": rom_file_path,
                        "ROM Type": rom_type,
                        "Needs Review": needs_review,
                        "Status": status,
                        "Manual": manual_status,
                        "Thumbnail": thumb_status,
                        "Image": image_status,
                        "Cover Dimensions": dims_str,
                        "Cover Orientation": orient_str,
                        "Cover Outlier": "-",
                        "Marked for deletion": marked_for_deletion,
                    },
                    ratio,
                )
            )

        # Detectar outliers de orientação/proporção de capa no sistema
        print("  -> [4/5] Detecting cover outliers and sorting...", flush=True)
        dominant_orient = "-"
        median_ratio: Optional[float] = None
        if orient_counter:
            dominant_orient, dom_count = orient_counter.most_common(1)[0]
            total_covers = sum(orient_counter.values())
            if dom_count / total_covers < 0.6:
                dominant_orient = f"Mixed ({dominant_orient} {dom_count}/{total_covers})"
            median_ratio = statistics.median(ratios)

        outliers_count = 0
        system_rows: List[Dict[str, str]] = []
        dom_base = dominant_orient.split(" ")[0]
        for row, ratio in raw_rows:
            orient = row["Cover Orientation"]
            if ratio is not None and median_ratio is not None and not dominant_orient.startswith("Mixed"):
                rel_diff = abs(ratio - median_ratio) / median_ratio
                if orient != dom_base or rel_diff > 0.35:
                    row["Cover Outlier"] = f"Yes (vs {dom_base})"
                    outliers_count += 1
                else:
                    row["Cover Outlier"] = "No"
            elif ratio is not None:
                row["Cover Outlier"] = "Check (Mixed)"
            system_rows.append(row)

        system_rows.sort(key=lambda r: r["ROM File"].lower())
        print(f"  -> [5/5] Writing {sys_name}.xlsx and deletion list...", flush=True)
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

        meta = systems_meta.get(sys_name.lower(), {})
        summary_row = {
            "System short name": meta.get("System short name", sys_name),
            "Rom folder name": meta.get("Rom folder name", sys_name),
            "Full name/alternative names": meta.get("Full name/alternative names", ""),
            "Release period": meta.get("Release period", ""),
            "Generation": meta.get("Generation", ""),
            "Category": meta.get("Category", ""),
            "Manufacturer": meta.get("Manufacturer", ""),
            "Has Games": "Yes" if disk_entries else "No",
            "Gamelist Status": gamelist_status,
            "ROM Files Count": len(disk_entries),
            "Folder Games Count": folder_count,
            "WSquashFS Count": wsquashfs_count,
            "Gamelist Games Count": gamelist_games_count,
            "Thumbnail XML Count": thumb_xml_count,
            "Manual XML Count": manual_xml_count,
            "Image XML Count": image_xml_count,
            "Dominant Cover Orientation": dominant_orient,
            "Cover Outliers Count": outliers_count,
        }
        systems_summary.append(summary_row)
        systems_details.append({"summary": summary_row, "rows": system_rows})

    main_md_path = output_dir / "main_report.md"
    print(f"\nWriting {main_report_path} and {main_md_path}...", flush=True)
    main_df = pd.DataFrame(systems_summary, columns=SUMMARY_COLUMNS)
    try:
        main_df.to_excel(main_report_path, index=False)
        render_markdown_report(main_md_path, systems_details)
        print(f"Successfully generated main report at {main_report_path} and {main_md_path}", flush=True)
    except Exception as exc:
        print(f"Error writing main report: {exc}", flush=True)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
