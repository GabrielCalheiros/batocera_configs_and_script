# Batocera CLI, Arquivos Notáveis e Automação

Referência prática dos comandos nativos e arquivos de configuração do **Batocera** relevantes para gerenciamento de biblioteca de ROMs, edição de temas (`RetroMenu`), menus do EmulationStation e scripts de automação.

> [!NOTE]
> Baseado na documentação oficial do Batocera ([`notable_files`](https://wiki.batocera.org/notable_files) e [`usage_of_batocera-settings`](https://wiki.batocera.org/usage_of_batocera-settings)) e nas características da versão instalada (**Batocera 41**).

---

## 1. Arquivos e Diretórios Notáveis (Biblioteca, Temas e Menus)

No Batocera, a partição `/userdata/` (montada localmente em `/mnt/batocera/` via CIFS) persiste entre atualizações:

- **`/userdata/roms/<sistema>/`**: Pastas das ROMs por sistema.
  - **`gamelist.xml`**: Metadados dos jogos (título, descrição, data, desenvolvedor, avaliação e caminhos relativos para `image`, `thumbnail`, `manual`, `video`).
- **`/userdata/themes/`**: Temas do EmulationStation (`/userdata/themes/<tema>/<sistema>/theme.xml`).
- **`/userdata/system/batocera.conf`**: Arquivo principal de configurações globais, por sistema e por jogo.
- **`/userdata/system/configs/emulationstation/`**:
  - **`es_systems.cfg`**: Sobrescreve a lista padrão de sistemas, extensões, caminhos e emuladores (`/usr/share/emulationstation/es_systems.cfg`).
  - **`es_systems_<custom>.cfg`**: Overlay parcial para customizar apenas sistemas específicos sem substituir todo o arquivo padrão.
  - Coleções customizadas e configurações de menu do EmulationStation.

---

## 2. Controle do EmulationStation (Edição de Temas e Gamelists)

Ao editar `theme.xml`, `gamelist.xml` ou `es_systems.cfg`, reinicie o EmulationStation para aplicar as mudanças (ou pare antes de alterações em lote no `gamelist.xml`, já que o ES pode sobrescrevê-lo ao sair):

```bash
# Parar o EmulationStation
/etc/init.d/S31emulationstation stop

# Iniciar novamente (Ctrl+C retorna o terminal sem fechar o ES)
/etc/init.d/S31emulationstation start

# Reiniciar diretamente via swissknife
batocera-es-swissknife --restart
```

Outros utilitários de interface:
```bash
unclutter-remote -s   # Mostrar cursor do mouse na tela
unclutter-remote -h   # Ocultar cursor do mouse na tela
```

---

## 3. Configuração via Script (`batocera-settings`)

Utilitário oficial para ler/gravar chaves em `/userdata/system/batocera.conf` (ou outro arquivo com `-f`) de forma segura em scripts:

```bash
# Ler configuração
batocera-settings-get <chave>
batocera-settings-get -f <arquivo> <chave>

# Gravar configuração
batocera-settings-set <chave> <valor>
batocera-settings-set -f <arquivo> <chave> <valor>

# Ler configuração específica da placa/hardware (v36+)
batocera-settings-get-master <chave>
```

### Códigos de Saída (Exit Codes) para Scripts
| Código | Significado |
|---|---|
| `0` | Sucesso (valor lido ou gravado) |
| `1` | Erro geral de sintaxe ou parâmetro |
| `2` | Erro de arquivo (ausente ou sem permissão) |
| `10` | Chave encontrada, mas com valor vazio |
| `11` | Chave encontrada, mas comentada (`#`) |
| `12` | Chave não encontrada no arquivo |

---

## 4. Batocera Store (`batocera-store`)

Gerenciador de pacotes/conteúdos pré-configurados da loja do Batocera (v29+):

```bash
batocera-store refresh              # Atualiza a lista da loja
batocera-store list                 # Lista pacotes disponíveis
batocera-store install <pacote>     # Instala um pacote
batocera-store update               # Atualiza pacotes instalados
batocera-store list-repositories    # Lista repositórios configurados
batocera-store clean                # Limpa o cache da loja
batocera-store clean-all            # Limpa cache e arquivos de pacotes
```

---

## 5. Resolução e Saídas de Vídeo (`batocera-resolution`)

A maioria dos comandos exige `export DISPLAY=:0.0` quando executados via SSH:

```bash
export DISPLAY=:0.0
batocera-resolution listModes                     # Lista modos disponíveis
batocera-resolution currentMode                   # Modeline atual
batocera-resolution currentResolution             # Resolução atual enviada à saída
batocera-resolution setMode max-1920x1080         # Define modo/resolução máxima (v32+)
batocera-resolution listOutputs                   # Lista saídas de vídeo conectadas
batocera-resolution setOutput HDMI-1              # Alterna saída ativa
batocera-resolution forceMode 1920x1080:60        # Força modeline customizada (cuidado)
```

---

## 6. Diagnóstico e Suporte

```bash
batocera-info       # Exibe informações gerais do sistema (banner de login)
batocera-padinfo    # Informações dos controles conectados (com limitações em versões recentes)
batocera-support    # Gera tarball de suporte/diagnóstico (em v39+ faz scrub de senhas)
```
