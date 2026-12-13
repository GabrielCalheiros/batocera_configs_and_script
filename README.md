# batocera_configs_and_script

Scripts, utilitários, documentação operacional e recursos pessoais para gerenciar e recriar minha instalação do **Batocera** (montada em `/mnt/batocera` via `~/.local/bin/mount_batocera`).

> [!IMPORTANT]
> Todos os relatórios gerados e dados sobre a biblioteca pessoal de ROMs (`output/`, `roms/`, `*.xlsx`, `*_to_delete.txt`) são protegidos pelo `.gitignore` para evitar exposição acidental no GitHub.

---

## Estrutura do Repositório

```text
batocera_configs_and_script/
├── scripts/
│   ├── report_roms_folder.py       # Audita ROMs em /mnt/batocera/roms contra gamelist.xml
│   ├── system_info_generator.py    # Gera system-info.svg (Inkscape) para o tema RetroMenu
│   └── RGSX_update.py              # Exporta jogos/plataformas do banco SQLite do RGSX
├── docs/
│   ├── commands.md                 # Snippets úteis (SSH, montagem, CHD, limpeza de ROMs)
│   └── game_lists/
│       ├── windows.md              # Lista pessoal de jogos Windows
│       └── flash.md                # Lista pessoal de jogos Flash
├── assets/
│   └── fonts/
│       └── RedHatDisplay-Regular.ttf
├── data/                           # (ignorado no Git) Planilha de entrada BAtocera Systems.xlsx
├── output/                         # (ignorado no Git) Relatórios gerados localmente
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Requisitos

```bash
pip install -r requirements.txt
```

- Python 3.10+
- `pandas`, `openpyxl`, `tabulate`
- `inkscape` (necessário apenas para `system_info_generator.py` converter textos em paths SVG)
- Compartilhamento do Batocera montado em `/mnt/batocera` (via `mount_batocera`)

---

## Uso dos Scripts

### 1. Auditoria da biblioteca de ROMs (`report_roms_folder.py`)
Compara os arquivos em `/mnt/batocera/roms/<sistema>` com `gamelist.xml`, verifica se `thumbnail`, `manual` e `image` existem e gera planilhas por sistema + `output/main_report.xlsx` + listas `*_to_delete.txt`:

```bash
python3 scripts/report_roms_folder.py
# Ou filtrando sistemas específicos:
python3 scripts/report_roms_folder.py --systems snes gba
```

### 2. Gerador de `system-info.svg` (`system_info_generator.py`)
Lê `data/BAtocera Systems.xlsx` e gera os arquivos `_inc/system-info.svg` para o tema `RetroMenu`:

```bash
python3 scripts/system_info_generator.py --dry-run
python3 scripts/system_info_generator.py
```

### 3. Exportação do catálogo RGSX (`RGSX_update.py`)
Lê o banco `rgsx.sqlite3` em modo somente leitura e exporta para `output/all_games.xlsx`:

```bash
python3 scripts/RGSX_update.py --db-path /mnt/batocera/saves/ports/rgsx/rgsx.sqlite3
```
