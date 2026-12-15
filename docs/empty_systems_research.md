# Pesquisa de Sistemas Sem Jogos (39 Pastas Vazias)

Levantamento dos 39 sistemas presentes em `data/BAtocera Systems.xlsx` cujas pastas em `/userdata/roms/` atualmente contêm apenas `_info.txt` (sem ROMs), com extensões aceitas e requisitos extraídos diretamente dos `_info.txt` do Batocera 41.

---

## 1. Arcade (High-End & Laserdisc)

| Sistema | Pasta ROM | Extensões Aceitas | Observações / BIOS |
| :--- | :--- | :--- | :--- |
| **SINGE** | `singe` | `.daphne .squashfs` | Suporta American Laser Games, Action Max e jogos fan-made Singe / Singe 2. |
| **Sega Model 2** | `model2` | `.zip` | ROMsets específicos de Model 2 (MAME/Model 2 Emulator). |
| **Sega Model 3** | `model3` | `.zip` | ROMsets específicos do Supermodel. |
| **Namco System 246/256** | `namco2x6` | `.zip` | Emulador Play! com suporte ainda em desenvolvimento (WIP). |
| **Sega Chihiro** | `chihiro` | `.iso` | Requer ROMs Chihiro compatíveis com Xbox. |
| **Triforce** | `triforce` | `.gcm .iso .gcz .ciso .wbfs .elf .dol .m3u` | Hardware de arcade baseado em GameCube; apenas títulos específicos são suportados. |
| **Plug & Play TV Games** | `plugnplay` | `.zip .7z` | Sets de software/BIOS do MAME. |

---

## 2. Consoles e Add-ons

| Sistema | Pasta ROM | Extensões Aceitas | Observações / BIOS |
| :--- | :--- | :--- | :--- |
| **SNES MSU-1** | `snes-msu1` | `.smc .sfc .squashfs` | ROMs SNES com patch MSU-1 + faixas de áudio `.pcm`. |
| **MSU-MD (Mega Drive CD Audio)** | `msu-md` | `.md .zip .7z .squashfs` | ROMs Mega Drive com patch MSU-MD + áudio CD. |
| **NEC PC-FX** | `pcfx` | `.cue .ccd .toc .chd .zip .7z .m3u` | Preferir `.chd` para economizar espaço. |
| **Neo Geo CD** | `neogeocd` | `.cue .iso .chd` | Preferir `.chd`. |
| **SuFami Turbo** | `sufami` | `.st .fig .bs .smc .sfc .zip .7z` | Add-on da Bandai para Super Famicom (biblioteca pequena). |
| **N64 Disc Drive (64DD)** | `n64dd` | `.z64 .n64 .ndd .zip .7z` | Add-on japonês do N64 (poucos títulos lançados). |
| **VTech V.Smile** | `vsmile` | `.u1 .u3 .bin .zip .7z` | Requer BIOS MAME `vsmile.zip`. |
| **Nintendo Wii U** | `wiiu` | `.wua .wup .wud .wux .rpx .squashfs .wuhb` | Preferir `.wua` (arquivo único comprimido com jogo + updates + DLC). |
| **PlayStation 4** | `ps4` | *(sem `_info.txt`)* | Exige configuração externa (ex.: ShadPS4); fora dos sistemas padrão ativos. |
| **Magnavox Odyssey 2 / Videopac** | `o2em` | `.bin .zip .7z` | Biblioteca leve e clássica de 2ª geração. |

---

## 3. Portáteis e Variantes 2-Players

| Sistema | Pasta ROM | Extensões Aceitas | Observações / BIOS |
| :--- | :--- | :--- | :--- |
| **Nintendo DS** | `nds` | `.nds .bin .zip .7z` | Marcado como `Pick Later` na planilha. |
| **Nintendo 3DS** | `3ds` | `.3ds .3dsx .cxi .axf .elf .app .squashfs` | Emulador via BUA (`azaharplus`); preferir `.3ds` decriptado ou `.cxi`. |
| **PlayStation Vita** | `psvita` | `.zip .psvita` | Via Vita3K (NoNpDrm `.zip` ou atalhos `.psvita`). |
| **Pokémon Mini** | `pokemini` | `.min .zip .7z` | Biblioteca muito leve (~10 jogos oficiais + homebrews). |
| **Handheld LCD Games** | `lcdgames` | `.mgw .zip .7z` | Jogos eletrônicos LCD individuais (MAME/GW). |
| **Game Boy 2 Players** | `gb2players` | `.gb .gb2 .gbc2 .zip .7z` | Link cable local para 2 jogadores em tela dividida. |
| **Game Boy Color 2 Players** | `gbc2players` | `.gbc .gb2 .gbc2 .zip .7z` | Link cable local para 2 jogadores em tela dividida. |
| **Super Game Boy** | `sgb` | `.gb .gbc .zip .7z` | Jogos GB/GBC com bordas e paletas do Super Game Boy. |
| **Arduboy** | `arduboy` | `.hex .zip .7z` | Console open-source (Arduino); biblioteca 100% homebrew gratuita. |

---

## 4. Home Computers

| Sistema | Pasta ROM | Extensões Aceitas | Observações / BIOS |
| :--- | :--- | :--- | :--- |
| **Commodore PET** | `pet` | `.a0 .b0 .crt .d64 .d81 .prg .tap .t64 .m3u .zip .7z` | Microcomputador clássico de 1977. |
| **TI-99/4A** | `ti99` | `.rpk .wav .zip .7z` | Requer BIOS MAME `ti99_4a.zip`. |
| **Tomy Tutor / Pyūta** | `tutor` | `.bin .wav .zip .7z` | Requer BIOS MAME `tutor.zip`. |
| **Laser 310** | `laser310` | `.vz .wav .cas .zip .7z` | Requer BIOS MAME `laser310.zip`. |
| **Atari XEGS** | `xegs` | `.atr .dsk .xfd .bin .rom .car .zip .7z` | Requer BIOS MAME `xegs.zip`. |
| **Amiga 500 (OCS/ECS)** | `amiga500` | `.adf .uae .ipf .dms .dmz .adz .lha .hdf .exe .m3u .zip .raw .scp` | Preferir pacotes WHDLoad `.lha` (evita troca de disquetes `.adf`). |
| **MSX2+** | `msx2+` | `.dsk .mx2 .rom .zip .7z .cas .m3u .openmsx` | Requer BIOS MSX2+. |
| **MSX turboR** | `msxturbor` | `.dsk .mx2 .rom .zip .7z .openmsx .m3u` | Requer BIOS MSX turboR. |
| **Commander X16** | `commanderx16` | `.bas .img .prg` | Extrair cada jogo em sua própria subpasta dentro de `roms/commanderx16/`. |

---

## 5. Motores Comunitários e Mobile

| Sistema | Pasta ROM | Extensões Aceitas | Observações / BIOS |
| :--- | :--- | :--- | :--- |
| **M.U.G.E.N** | `mugen` | `.pc` | Cada jogo de luta é um pacote/pasta `.pc` próprio. |
| **ScummVM** | `scummvm` | `.scummvm .squashfs` | Adventures point-and-click clássicos (LucasArts, Sierra, etc.). |
| **Visual Pinball X** | `vpinball` | `.vpx` | Mesas de pinball standalone. |
| **iOS** | `ios` | `.ipa .IPA` | Instalado via BUA (`lunaria`); movido para `14. Mobile`. |

---

## 6. Sugestão de Prioridade para Popular

1. **Alto retorno / fácil de popular:** `nds`, `3ds`, `wiiu` (`.wua`), `psvita`, `neogeocd` (`.chd`), `model2`, `model3`, `amiga500` (`.lha`), `scummvm`.
2. **Leves / curiosidades rápidas:** `o2em`, `pokemini`, `arduboy`, `n64dd`, `sufami`, `sgb`.
3. **Baixa prioridade / nicho / WIP:** `namco2x6`, `chihiro`, `triforce`, `vsmile`, `laser310`, `tutor`, `pet`, `ios`.
4. **Dica:** Use [`scripts/RGSX_update.py`](../scripts/RGSX_update.py) para consultar quais sistemas estão disponíveis no catálogo RGSX antes de buscar manualmente.
