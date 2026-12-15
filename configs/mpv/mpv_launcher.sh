#!/bin/bash
set -u

export DISPLAY=:0.0
export SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS=1
export SDL_GAMECONTROLLERCONFIG="030000004c050000c405000011810000,Sony Computer Entertainment Wireless Controller,a:b1,b:b0,x:b2,y:b3,back:b8,start:b9,guide:b10,leftshoulder:b4,rightshoulder:b5,lefttrigger:a2,righttrigger:a5,leftstick:b11,rightstick:b12,leftx:a0,lefty:a1,rightx:a3,righty:a4,dpup:h0.1,dpdown:h0.4,dpleft:h0.8,dpright:h0.2,platform:Linux,
03000000100800000100000010010000,Twin USB Joystick,a:b1,b:b2,x:b0,y:b3,back:b8,start:b9,leftshoulder:b6,rightshoulder:b7,lefttrigger:b4,righttrigger:b5,leftstick:b10,rightstick:b11,leftx:a0,lefty:a1,rightx:a3,righty:a2,dpup:h0.1,dpdown:h0.4,dpleft:h0.8,dpright:h0.2,platform:Linux,
060000005e040000d102000003020000,Microsoft Xbox Controller,a:b1,b:b0,x:b2,y:b3,back:b6,start:b7,guide:b8,leftshoulder:b4,rightshoulder:b5,lefttrigger:a2,righttrigger:a5,leftstick:b9,rightstick:b10,leftx:a0,lefty:a1,rightx:a3,righty:a4,dpup:h0.1,dpdown:h0.4,dpleft:h0.8,dpright:h0.2,platform:Linux,"

TARGET="${1:-}"
if [ -z "${TARGET}" ] || [ ! -f "${TARGET}" ]; then
    echo "Usage: $0 <video-file>" >&2
    exit 1
fi

WATCH_DIR="/userdata/saves/mpv_watch_later"
INPUT_CONF="/userdata/system/configs/mpv/input.conf"
PAD2KEY="/userdata/system/scripts/mpv_pad2key.py"
mkdir -p "${WATCH_DIR}"

PAD2KEY_PID=""
PLAYLIST_FILE=""
cleanup() {
    if [ -n "${PAD2KEY_PID}" ]; then
        kill "${PAD2KEY_PID}" 2>/dev/null || true
    fi
    if [ -n "${PLAYLIST_FILE}" ] && [ -f "${PLAYLIST_FILE}" ]; then
        rm -f "${PLAYLIST_FILE}"
    fi
}
trap cleanup EXIT

if [ -f "${PAD2KEY}" ]; then
    python3 "${PAD2KEY}" >/dev/null 2>&1 &
    PAD2KEY_PID=$!
fi

DIR="$(dirname "${TARGET}")"

# Coleta vídeos da mesma pasta em ordem alfabética (auto-play de episódios na mesma temporada)
mapfile -d '' VIDEOS < <(
    find "${DIR}" -maxdepth 1 -type f \
        \( -iname "*.mkv" -o -iname "*.mp4" -o -iname "*.avi" -o -iname "*.webm" -o -iname "*.m4v" -o -iname "*.mov" -o -iname "*.ts" -o -iname "*.m2ts" \) \
        -print0 | sort -z
)

MPV_ARGS=(
    --fs
    --input-gamepad=yes
    --input-conf="${INPUT_CONF}"
    --save-position-on-quit
    --watch-later-directory="${WATCH_DIR}"
    --osd-level=1
    --log-file=/userdata/system/logs/mpv_media.log
)

if [ "${#VIDEOS[@]}" -gt 1 ]; then
    PLAYLIST_FILE="$(mktemp /tmp/mpv_playlist_XXXXXX.m3u)"
    START_IDX=0
    IDX=0
    : > "${PLAYLIST_FILE}"
    for v in "${VIDEOS[@]}"; do
        printf '%s\n' "${v}" >> "${PLAYLIST_FILE}"
        if [ "${v}" = "${TARGET}" ]; then
            START_IDX="${IDX}"
        fi
        IDX=$((IDX + 1))
    done
    mpv "${MPV_ARGS[@]}" --playlist="${PLAYLIST_FILE}" --playlist-start="${START_IDX}"
else
    mpv "${MPV_ARGS[@]}" "${TARGET}"
fi
