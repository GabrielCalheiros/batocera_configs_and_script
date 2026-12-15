#!/usr/bin/env python3
"""Gera `es_systems_z_categories.cfg` ordenado por `(00)..(15)` e ano, sem exibir números no nome."""

from __future__ import annotations

import argparse
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional, Tuple

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_XLSX = REPO_ROOT / "data" / "BAtocera Systems.xlsx"
DEFAULT_OUTPUT = Path("/mnt/batocera/system/configs/emulationstation/es_systems_z_categories.cfg")
DEFAULT_TEMPLATE = REPO_ROOT / "configs" / "emulationstation" / "es_systems_z_categories.cfg"
# Entradas da planilha que não correspondem a sistemas ativos no Batocera
SKIP_SYSTEMS = {"ps4", "amiga", "msx"}


def clean_val(val: object) -> str:
    if pd.isna(val):
        return ""
    s = str(val).strip()
    return "" if s.lower() == "nan" else s


def extract_year(release_str: str) -> Optional[int]:
    m = re.search(r"\b(19\d{2}|20\d{2})\b", release_str)
    return int(m.group(1)) if m else None


def category_sort_key(cat: str) -> Tuple[int, str]:
    m = re.match(r"^(?:\((\d+)\)|(\d+)\.)\s*(.*)$", cat)
    if m:
        num = m.group(1) or m.group(2)
        return int(num), m.group(3).lower()
    return 999, cat.lower()


def strip_category_prefix(cat: str) -> str:
    return re.sub(r"^\(\d+\)\s*", "", cat).strip()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gera es_systems_z_categories.cfg ordenado por categoria e ano.")
    parser.add_argument("--xlsx", type=Path, default=DEFAULT_XLSX, help="Planilha BAtocera Systems.xlsx.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Arquivo XML de destino no Batocera.")
    parser.add_argument("--dry-run", action="store_true", help="Apenas mostra quantos sistemas seriam gerados.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.xlsx.is_file():
        print(f"Error: XLSX not found: {args.xlsx}")
        return 1

    df = pd.read_excel(args.xlsx)
    entries = []

    for _, row in df.iterrows():
        sys_name = clean_val(row.get("Rom folder name")) or clean_val(row.get("System short name"))
        menu_gen = clean_val(row.get("Generation (For Batocera Menu)")) or clean_val(row.get("Generation"))
        release_raw = clean_val(row.get("Release period"))
        if not sys_name or not menu_gen or sys_name.lower() in SKIP_SYSTEMS:
            continue
        year = extract_year(release_raw)
        entries.append(
            (
                category_sort_key(menu_gen),
                year if year is not None else 9999,
                sys_name.lower(),
                sys_name,
                menu_gen,
                year,
            )
        )

    entries.sort(key=lambda item: (item[0], item[1], item[2]))

    root = ET.Element("systemList")
    for _, _, _, sys_name, clean_cat, year in entries:
        sys_el = ET.SubElement(root, "system")
        ET.SubElement(sys_el, "name").text = sys_name
        ET.SubElement(sys_el, "hardware").text = clean_cat
        if year is not None:
            ET.SubElement(sys_el, "release").text = str(year)

    ET.indent(root, space="  ")
    tree = ET.ElementTree(root)

    if args.dry_run:
        print(f"[DRY-RUN] Would write {len(entries)} ordered system entries to {args.output}")
        return 0

    args.output.parent.mkdir(parents=True, exist_ok=True)
    tree.write(args.output, encoding="utf-8", xml_declaration=True)
    DEFAULT_TEMPLATE.parent.mkdir(parents=True, exist_ok=True)
    tree.write(DEFAULT_TEMPLATE, encoding="utf-8", xml_declaration=True)
    print(f"Generated {len(entries)} ordered system entries at {args.output} (and template {DEFAULT_TEMPLATE})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
