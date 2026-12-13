# Comandos e Snippets Úteis do Batocera

> [!NOTE]
> Para montar o compartilhamento do Batocera automaticamente sem precisar atualizar o IP a cada boot, utilize o script `~/.local/bin/mount_batocera` (descoberta automática pelo MAC `30:9c:23:66:34:3d`).

---

## 1. Conexão (SMB / SSH / Montagem Manual)

```bash
# SSH (substituir pelo IP atual do Batocera)
ssh root@192.168.0.6

# Montagem CIFS manual (alternativa ao comando mount_batocera)
sudo mount -t cifs //192.168.0.6/share /mnt/batocera \
  -o guest,vers=3.0,uid=$(id -u),gid=$(id -g),file_mode=0666,dir_mode=0777
```

---

## 2. Verificação de Discos no Batocera (via SSH)

```bash
for d in /dev/sd?; do
    echo "=== $d ==="
    df -h $(lsblk -lnpo NAME "$d" | tail -n +2) 2>/dev/null | tail -n +2
    echo
done
```

---

## 3. Filtragem e Limpeza de ROMs

### Listar possíveis duplicatas/regiões/betas
```bash
/bin/find . -maxdepth 1 -type f -printf '%f\n' \
| /bin/grep -E '(\((Europe|Japan|Prototype|Proto|Hack|Beta|Demo|Sample|Unl|Homebrew|Aftermarket|Unknown)\)|\[[a-zA-Z0-9]+\]|~)' \
> filtered_games.txt
```

### Remover arquivos listados (ex.: a partir de `*_to_delete.txt`)
```bash
while IFS= read -r file; do
    if [ -f "$file" ]; then
        echo "Deleting: $file"
        rm -- "$file"
    fi
done < games_to_delete.txt
```

---

## 4. Conversão de Imagens CD para `.chd`

### A partir de `.zip`
```bash
for zip in *.zip; do
    tmpdir="tmp_${zip%.zip}"
    mkdir -p "$tmpdir"
    unzip -q "$zip" -d "$tmpdir"
    cue=$(find "$tmpdir" -name "*.cue" | head -n 1)
    if [ -n "$cue" ]; then
        out="${zip%.zip}.chd"
        chdman createcd -i "$cue" -o "$out"
        echo "Converted: $zip -> $out"
    else
        echo "No cue found in $zip"
    fi
    rm -rf "$tmpdir"
done
```

### A partir de `.7z`
```bash
for archive in *.7z; do
    tmpdir="tmp_${archive%.7z}"
    mkdir -p "$tmpdir"
    7z x -y "$archive" -o"$tmpdir" >/dev/null
    cue=$(find "$tmpdir" -iname "*.cue" | head -n 1)
    if [ -n "$cue" ]; then
        out="${archive%.7z}.chd"
        chdman createcd -i "$cue" -o "$out"
        echo "Converted: $archive -> $out"
    else
        echo "No cue found in $archive"
    fi
    rm -rf "$tmpdir"
done
```

---

## 5. Coleta Auxiliar de Mídia (Archive.org)

Regex usada para extrair links de HTML:
```regex
(?<=href=["'])[^"']+(?=["'])
```

Download em lote a partir de lista:
```bash
BASE="https://archive.org/download/pyxel_games_roms/media/screenshots_big/"
while read -r f; do
    [ -z "$f" ] && continue
    wget -c "${BASE}${f}"
done < pyxel_media.txt
```
