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
│   ├── sync_menu_categories.py     # Gera es_systems_categories.cfg a partir do XLSX
│   └── RGSX_update.py              # Exporta jogos/plataformas do banco SQLite do RGSX
├── configs/
│   ├── emulationstation/
│   │   ├── es_systems_apps.cfg          # Separa Applications (apps) de Ports (jogos)
│   │   └── es_systems_z_categories.cfg  # Agrupamento por 'Generation (For Batocera Menu)' (carrega por último)
│   └── apps/
│       ├── StremioWeb.sh              # Stremio Web (Chrome AppImage) + servidor headless
│       ├── StremioWeb.sh.keys         # Mapeamento pad2key do StremioWeb
│       ├── YouTubeTV.sh               # YouTube TV (Smart TV UA)
│       ├── YouTubeTV.sh.keys          # Mapeamento pad2key do YouTubeTV
│       └── youtubetv-logo.svg         # Ícone do YouTubeTV
├── docs/
│   ├── batocera_cli_and_files.md   # Referência de CLI (ES, batocera-settings, store) e arquivos notáveis
│   ├── commands.md                 # Snippets úteis (SSH, montagem, CHD, limpeza de ROMs)
│   ├── replication_guide.md        # Passo a passo para replicar todas as customizações do Batocera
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
Compara os arquivos em `/mnt/batocera/roms/<sistema>` com `gamelist.xml`, verifica se `thumbnail`, `manual` e `image` existem, identifica jogos baseados em pasta (ex.: `.pc` vs `.wsquashfs` no `windows`), detecta capas com orientação/proporção fora do padrão do sistema (`Portrait` vs `Landscape`) e gera `output/main_report.xlsx` + `output/main_report.md` (relatório verboso por sistema) no formato da tabela `BAtocera Systems.xlsx`:

```bash
python3 scripts/report_roms_folder.py
# Ou filtrando sistemas específicos:
python3 scripts/report_roms_folder.py --systems windows snes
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
