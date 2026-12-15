#!/usr/bin/env python3
"""Gera arquivos `system-info.svg` para o tema RetroMenu a partir da planilha de sistemas."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_XLSX = REPO_ROOT / "data" / "BAtocera Systems.xlsx"
DEFAULT_THEME_ROOT = Path("/mnt/batocera/themes/Retromenu")
DEFAULT_LOG = REPO_ROOT / "output" / "system_info_output.txt"


def clean_cell(value: object) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    return "" if text.lower() == "nan" else text


def build_svg(
    full_name: str,
    release: str,
    generation: str,
    category: str,
    manufacturer: str,
    installation: str = "",
) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     width="1200"
     height="305">

    <rect width="100%" height="100%" fill="none"/>

    <text x="0" y="45"
          font-family="Red Hat Display"
          font-size="42"
          fill="white">{escape(full_name)}
    </text>

    <text x="0" y="95"
          font-family="Red Hat Display"
          font-size="28"
          fill="white">
        Release: {escape(release)}
    </text>

    <text x="0" y="140"
          font-family="Red Hat Display"
          font-size="28"
          fill="white">
        Generation: {escape(generation)}
    </text>

    <text x="0" y="185"
          font-family="Red Hat Display"
          font-size="28"
          fill="white">
        Category: {escape(category)}
    </text>

    <text x="0" y="230"
          font-family="Red Hat Display"
          font-size="28"
          fill="white">
        Manufacturer: {escape(manufacturer)}
    </text>

    <text x="0" y="275"
          font-family="Red Hat Display"
          font-size="28"
          fill="white">
        Installation: {escape(installation)}
    </text>

</svg>
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gera system-info.svg para o tema RetroMenu.")
    parser.add_argument("--xlsx", type=Path, default=DEFAULT_XLSX, help="Planilha de sistemas.")
    parser.add_argument("--theme-root", type=Path, default=DEFAULT_THEME_ROOT, help="Diretório raiz do tema.")
    parser.add_argument("--log-file", type=Path, default=DEFAULT_LOG, help="Arquivo de log de saída.")
    parser.add_argument("--dry-run", action="store_true", help="Simula sem gravar SVGs nem chamar Inkscape.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.xlsx.is_file():
        print(f"Error: XLSX file not found: {args.xlsx}")
        return 1
    if not args.theme_root.is_dir():
        print(f"Error: Theme directory not found: {args.theme_root}")
        return 1

    df = pd.read_excel(args.xlsx)
    xlsx_systems = {}
    for _, row in df.iterrows():
        short_name = clean_cell(row.get("System short name"))
        if short_name:
            xlsx_systems[short_name] = row

    theme_folders = {folder.name: folder for folder in args.theme_root.iterdir() if folder.is_dir()}

    generated = []
    missing_folder = []
    missing_xlsx = [name for name in sorted(theme_folders) if name not in xlsx_systems]
    conversion_errors = []

    skip_custom_media = {"movies", "series", "animations", "documentaries"}
    for short_name, row in xlsx_systems.items():
        if short_name in skip_custom_media:
            continue
        if short_name not in theme_folders:
            missing_folder.append(short_name)
            continue

        full_name = clean_cell(row.get("Full name/alternative names"))
        release = clean_cell(row.get("Release period"))
        generation = clean_cell(row.get("Generation (For Batocera Menu)")) or clean_cell(row.get("Generation"))
        category = clean_cell(row.get("Category"))
        manufacturer = clean_cell(row.get("Manufacturer"))
        installation = clean_cell(row.get("Installation")) or "Batocera"

        if args.dry_run:
            generated.append(short_name)
            continue

        inc_folder = theme_folders[short_name] / "_inc"
        inc_folder.mkdir(exist_ok=True)
        svg_file = inc_folder / "system-info.svg"
        svg_file.write_text(build_svg(full_name, release, generation, category, manufacturer, installation), encoding="utf-8")

        try:
            print(f"Running Inkscape for {full_name}...")
            subprocess.run(
                [
                    "inkscape",
                    str(svg_file),
                    "--actions",
                    f"select-all;object-to-path;export-overwrite;export-filename:{svg_file};export-do",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            generated.append(short_name)
        except Exception as exc:
            conversion_errors.append(f"{short_name}: {exc}")

    args.log_file.parent.mkdir(parents=True, exist_ok=True)
    with args.log_file.open("w", encoding="utf-8") as fh:
        fh.write("\n=== FOLDERS WITHOUT XLSX ENTRY ===\n\n")
        fh.writelines(f"{item}\n" for item in sorted(missing_xlsx))
        fh.write("\n=== XLSX ENTRIES WITHOUT FOLDER ===\n\n")
        fh.writelines(f"{item}\n" for item in sorted(missing_folder))
        fh.write("\n=== SVG CONVERSION ERRORS ===\n\n")
        fh.writelines(f"{item}\n" for item in conversion_errors)

    prefix = "[DRY-RUN] Would generate" if args.dry_run else "Generated"
    print(f"{prefix} {len(generated)} SVG files.")
    print(f"Report saved to {args.log_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
