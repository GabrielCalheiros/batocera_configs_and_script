# Guia de Replicação do Batocera

Este guia documenta as customizações aplicadas no Batocera atual (**Batocera 41**, `x86_64`, **Ryzen 5 1600 / GTX 1080 / 31 GiB RAM**) para replicação rápida em outra instalação.

---

## 1. Divisão do Menu `Ports` em `Ports` (Jogos) + `Applications` (`apps`)

Para separar jogos de aplicativos do dia a dia (Chrome, Stremio, BUA, updaters):

1. Copie [`configs/emulationstation/es_systems_apps.cfg`](../configs/emulationstation/es_systems_apps.cfg) para:
   ```text
   /userdata/system/configs/emulationstation/es_systems_apps.cfg
   ```
   *(Usa `<theme>flatpak</theme>` por padrão; para usar um tema dedicado no `RetroMenu`, altere para `<theme>apps</theme>`.)*

2. Crie `/userdata/roms/apps/` e mova os scripts `.sh` e `.keys` de aplicativos para lá (`GoogleChrome.sh`, `StremioWeb.sh`, `bua.sh`, `Switch Updater.sh`, etc.), mantendo apenas jogos em `/userdata/roms/ports/`.

3. Defina o emulador/core padrão para o sistema customizado `apps` e configure o agrupamento de sistemas por categoria (`hardware`, em vez de décadas/`releaseDate`) no `batocera.conf` / `es_settings.cfg`:
   ```bash
   batocera-settings-set apps.emulator sh
   batocera-settings-set apps.core sh
   ```
   E em `/userdata/system/configs/emulationstation/es_settings.cfg`, garanta:
   ```xml
   <string name="SortSystems" value="hardware" />
   ```
   Para aplicar os agrupamentos exatos da coluna `'Generation (For Batocera Menu)'` da planilha `BAtocera Systems.xlsx` (mantendo os prefixos `(00)` a `(15)` para preservar a ordem no menu e os sistemas em ordem cronológica), copie [`configs/emulationstation/es_systems_z_categories.cfg`](../configs/emulationstation/es_systems_z_categories.cfg) para `/userdata/system/configs/emulationstation/` ou gere novamente com:
   ```bash
   python3 scripts/sync_menu_categories.py
   ```

4. Reinicie o EmulationStation:
   ```bash
   export DISPLAY=:0.0
   batocera-es-swissknife --restart
   ```

---

## 2. Stremio Web com Servidor de Streaming Local (`StremioWeb.sh`)

O Flatpak `com.stremio.Stremio` (`4.4.168`) trava ao fechar a janela QtWebEngine com `Alt+F4` em NVIDIA/Batocera. Além disso, o `ffmpeg` interno do runtime Flatpak **não** inclui `libx264` nem `nvenc`, o que quebra a transcodificação `/hlsv2/` no navegador.

A solução definitiva e estável em [`configs/apps/StremioWeb.sh`](../configs/apps/StremioWeb.sh) faz o seguinte:

1. Pré-requisitos no Batocera destino:
   - `flatpak install flathub com.stremio.Stremio`
   - `GoogleChrome.AppImage` instalado em `/userdata/system/add-ons/google-chrome/` (via BUA)
2. Copie [`configs/apps/StremioWeb.sh`](../configs/apps/StremioWeb.sh) e [`configs/apps/StremioWeb.sh.keys`](../configs/apps/StremioWeb.sh.keys) para `/userdata/roms/apps/` e dê permissão de execução (`chmod +x StremioWeb.sh`).
3. **Como funciona na prática:**
   - Localiza os binários do Flatpak (`flatpak info --show-location com.stremio.Stremio`) e executa `files/bin/node` + `files/opt/stremio/server.js` **diretamente no host do Batocera** (fora da sandbox Flatpak), usando `APP_PATH=/userdata/saves/flatpak/data/.stremio-server`. Assim o servidor utiliza o `/usr/bin/ffmpeg` completo do Batocera (com `libx264` e `nvenc`).
   - Aguarda o EngineFS responder em `http://127.0.0.1:11470`.
   - Abre o `GoogleChrome.AppImage` em `--kiosk --app="https://web.stremio.com/"` com `--ignore-gpu-blocklist --enable-features=PlatformHEVCDecoderSupport`.
   - Encerra o servidor automaticamente via `trap cleanup EXIT` ao fechar o Chrome.

---

## 3. Pacotes, Add-ons e Sistemas Customizados Instalados

### Batocera Store (`batocera-store install <pacote>`)
- `atari2600-halo2600`
- `bezels-default-glazed`
- `ikemen-famicom-fighters`
- `misc-libretro-cheats`
- `misc-midi-soundfont-arachno`
- `ports-cdogs`

### Flatpak
- `com.stremio.Stremio` (usado como backend de streaming pelo `StremioWeb.sh`)

### Add-ons da Comunidade (`/userdata/system/add-ons/` via BUA)
- **Apps:** `bua`, `google-chrome`
- **Jogos / Engines:** `ambermoon`, `armagetron`, `assaultcube`, `celeste64`, `clonehero`, `csportable`, `endless-sky`, `fightcade`, `luanti`, `mariox`, `minecraft`, `openra`, `openttd`, `stepmania`, `supertux`, `supertuxkart`, `ultrastardeluxe`, `warzone 2100`, `xonotic`, `yarg`

### Sistemas Extras (`/userdata/system/configs/emulationstation/`)
- **Applications (`apps`):** `es_systems_apps.cfg` (Google Chrome, StremioWeb, YouTubeTV, Lutris, Vesktop, BUA, Switch Updater)
- **Switch:** `es_systems_switch.cfg`, `es_features_switch.cfg` + startup no `/userdata/system/custom.sh`
- **J2ME:** `es_systems_j2me.cfg`, `es_features_j2me.cfg`
- **Android / iOS (via BUA):** `es_systems_android.cfg`, `es_systems_ios.cfg` *(observação: o tema `RetroMenu` ainda não possui pastas de tema `android/` e `ios/`)*
- **3DS (via BUA):** `es_systems_3ds.cfg` (emuladores `azahar` / `azaharplus`)

---

## 4. YouTube TV para Controle do Sofá (`YouTubeTV.sh`)

Para usar a interface oficial de Smart TV do YouTube (`https://www.youtube.com/tv`) controlada 100% pelo gamepad:
1. Copie [`configs/apps/YouTubeTV.sh`](../configs/apps/YouTubeTV.sh), [`configs/apps/YouTubeTV.sh.keys`](../configs/apps/YouTubeTV.sh.keys) para `/userdata/roms/apps/` e [`configs/apps/youtubetv-logo.svg`](../configs/apps/youtubetv-logo.svg) para `/userdata/roms/apps/images/`.
2. O script abre o `GoogleChrome.AppImage` em `--kiosk --app` com `--user-agent` de Smart TV (evitando o redirecionamento para o YouTube desktop).

---

## 5. Atualização de Softwares via Terminal (SSH no Batocera)

| Software | Comando via SSH no Batocera |
|---|---|
| **Google Chrome (via BUA)** | `curl -Ls https://raw.githubusercontent.com/batocera-unofficial-addons/batocera-unofficial-addons/main/chrome/chrome.sh \| bash` *(ou abra o menu BUA abaixo)* |
| **BUA (Batocera Unofficial Add-ons)** | `export DISPLAY=:0.0 && curl -Ls https://raw.githubusercontent.com/batocera-unofficial-addons/batocera-unofficial-addons/main/app/bua_installerx86.py \| python3` |
| **Flatpak (Stremio, etc.)** | `flatpak update -y` |
| **Batocera Store** | `batocera-store refresh && batocera-store update` |
| **Switch Updater** | `bash "/userdata/roms/apps/Switch Updater.sh"` |
| **Sistema Batocera OS** | `batocera-upgrade` |

---

## 7. Mídia Nativa no EmulationStation (`media_movies`, `media_series`, `media_animations`, `media_documentaries` + `mpv`)

Substitui o Kodi usando os próprios `.nfo` e artes do MediaElch/tinyMediaManager diretamente no EmulationStation dentro de `(00) Native`:

1. **Sistemas e Agrupamento no Menu:**
   - Copie [`configs/emulationstation/es_systems_media.cfg`](../configs/emulationstation/es_systems_media.cfg) e [`configs/emulationstation/es_systems_z_categories.cfg`](../configs/emulationstation/es_systems_z_categories.cfg) para `/userdata/system/configs/emulationstation/`.
   - Os sistemas usam `<name>media_*</name>` e `<fullname>Media - *</fullname>` (com `<theme>` apontando para `movies`, `series`, `animations`, `documentaries`) para ficarem agrupados em bloco dentro de `(00) Native`.
   - *Observação (BUA):* Se instalar `android` ou `ios` via BUA, ajustar `<hardware>(14) Mobile</hardware>` diretamente em `es_systems_android.cfg` e `es_systems_ios.cfg` (caso contrário permanecem em `portable`).

2. **Player `mpv` e Controle (Pad-to-Keyboard via `uinput`):**
   - Copie [`configs/mpv/mpv_launcher.sh`](../configs/mpv/mpv_launcher.sh) e [`configs/mpv/mpv_pad2key.py`](../configs/mpv/mpv_pad2key.py) para `/userdata/system/scripts/` (`chmod +x`).
   - Copie [`configs/mpv/input.conf`](../configs/mpv/input.conf) para `/userdata/system/configs/mpv/`.
   - Como o `mpv` no Batocera (X11/`vo=gpu`) não recebe eventos `SDL_GAMECONTROLLER` de forma confiável via `--input-gamepad=yes`, o `mpv_launcher.sh` inicia o `mpv_pad2key.py` em paralelo (lendo `evdev`/`/dev/input/js*` e injetando teclas via `/dev/uinput`) e o encerra ao fechar o vídeo.
   - Logs de diagnóstico: `/userdata/system/logs/mpv_media.log` e `/userdata/system/logs/mpv_pad2key.log`.

3. **Sincronização de `gamelist.xml` e Cache Leve de Imagens (`.es_cache/`):**
   - As imagens originais do MediaElch (fanarts 4K e posters `2000×3000`) deixam o EmulationStation lento. O [`scripts/sync_media_gamelists.py`](../scripts/sync_media_gamelists.py) mantém os originais intactos e gera um cache redimensionado em `.es_cache/` por categoria:
     - `<image>` (fundo/screenshot no `RetroMenu` via `md_video` `showSnapshotNoVideo`): `*-fanart.*` / `*-landscape.*` em `1600×900` JPEG
     - `<thumbnail>` (capa/boxart no `RetroMenu` via `md_thumbnail`): `*-poster.*` em `800×1200` JPEG
     - `<marquee>` (logo): `*-clearlogo.png` em `800×400` PNG
   - Sempre que adicionar novos filmes ou episódios com `.nfo`, rode (via `/mnt/batocera` com Pillow instalado, ou no Batocera):
     ```bash
     python3 scripts/sync_media_gamelists.py --media-root /mnt/batocera/Media_Library
     ```
     Use `--force-cache` para regenerar miniaturas existentes e `--no-resize` para usar as imagens originais sem cache.

4. **Temas no `RetroMenu`:**
   - Os diretórios `movies`, `series`, `animations` e `documentaries` em [`RetroMenu`](https://github.com/GabrielCalheiros/RetroMenu) incluem `system-info.svg` (lista de controles do `mpv`), `mainlogo.svg`/`syslogo.svg` e `_inc/bg.jpg` (convertidos de `Media_Library/Kodi_Personal_Wallpappers/`).

---

## 8. Categorias Ordenadas (`NN. Nome`), Coluna `Installation` e `RetroMenu`

- **Categorias ordenadas (`es_systems_z_categories.cfg`):**
  - O EmulationStation ordena `<hardware>` estritamente em ordem alfabética (sem campo separado de ordenação). Para manter a ordem cronológica/temática sem parênteses, usa-se o formato `NN. Nome` (`00. Native`, `01. Arcade`, ..., `15. Fantasy consoles`) na coluna `Generation (For Batocera Menu)` de `data/BAtocera Systems.xlsx`.
  - Para regenerar e aplicar no Batocera:
    ```bash
    python3 scripts/sync_menu_categories.py
    ```
- **Coluna `Installation` e `system-info.svg`:**
  - `data/BAtocera Systems.xlsx` registra a origem de cada sistema (`Batocera`, `BUA (Unofficial Add-ons)` ou `Custom (ES Config)`).
  - [`scripts/system_info_generator.py`](../scripts/system_info_generator.py) gera os `_inc/system-info.svg` (via Inkscape) incluindo `Installation: ...`, preservando os SVGs customizados de controles do `mpv` em `movies`, `series`, `animations` e `documentaries`.
- **Sistemas sem tema ou com alias diferente no `RetroMenu`:**
  - **Sem pasta no `RetroMenu`:** `android`, `apps`, `arduboy`, `crvision`, `gamecom`, `ios`, `o2em`, `plugnplay`, `pokemini`, `sg1000`.
  - **Existem sob outro nome no `RetroMenu`:** `astrocde` (`astrocade`), `bbc` (`bbcmicro`), `dos` (`pc`), `gamecube` (`gc`), `jaguar` (`atarijaguar`), `lynx` (`atarilynx`), `pcenginecd` (`pce-cd`), `pico` (`pico8`), `wswan` (`wonderswan`), `wswanc` (`wonderswancolor`).
- **Pesquisa de sistemas vazios:** ver [`docs/empty_systems_research.md`](./empty_systems_research.md).

---

## 9. Temas e Kodi (Outros Repositórios Relacionados)

- **Tema principal (`RetroMenu`):** sincronizado no repositório [`RetroMenu`](https://github.com/GabrielCalheiros/RetroMenu) → copiar para `/userdata/themes/Retromenu/`.
- **Configuração Kodi (`Amber`):** disponível no repositório [`Kodi-Skin-Amber-Personal-config`](https://github.com/GabrielCalheiros/Kodi-Skin-Amber-Personal-config) (perfil Kodi em `/userdata/system/.kodi/`).
