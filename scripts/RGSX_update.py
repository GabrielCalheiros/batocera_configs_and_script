#!/usr/bin/env python3
"""Exporta jogos e plataformas do banco SQLite do RGSX para planilha Excel local."""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import Optional
from urllib.parse import parse_qs, unquote, urlparse

import pandas as pd
from tabulate import tabulate

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = Path("/home/saves/ports/rgsx/rgsx.sqlite3")
DEFAULT_OUTPUT = REPO_ROOT / "output" / "all_games.xlsx"


def convert_link(link: Optional[str]) -> str:
    if not link:
        return ""
    if link.startswith("rgsx+torrent:"):
        parsed = urlparse(link)
        source = parse_qs(parsed.query).get("source", [None])[0]
        if source:
            return unquote(source)
    return link


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Exporta catálogo do banco RGSX para Excel.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH, help="Caminho do rgsx.sqlite3.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Caminho da planilha de saída.")
    parser.add_argument(
        "--platforms",
        type=int,
        nargs="+",
        default=[143, 144],
        help="IDs de plataforma para filtrar os jogos.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.db_path.is_file():
        print(f"Error: RGSX database not found: {args.db_path}")
        return 1

    placeholders = ",".join("?" for _ in args.platforms)
    conn = sqlite3.connect(f"file:{args.db_path}?mode=ro", uri=True)
    try:
        games = pd.read_sql_query(
            f"""
            SELECT id,
                   (SELECT platform_name FROM platforms WHERE games.platform_id = platforms.id) AS platform,
                   name, size, size_bytes, updated_at, url
            FROM games
            WHERE platform_id IN ({placeholders})
            ORDER BY updated_at DESC;
            """,
            conn,
            params=args.platforms,
        )
        platforms = pd.read_sql_query(
            "SELECT id, platform_name, folder, sort_order FROM platforms;",
            conn,
        )
    finally:
        conn.close()

    print("\nPlatforms in the RGSX database:\n")
    print(tabulate(platforms, headers="keys", tablefmt="rounded_grid", showindex=False))

    games["url"] = games["url"].apply(convert_link)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    games.to_excel(args.output, index=False)
    print(f"\nSaved {len(games)} games to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
