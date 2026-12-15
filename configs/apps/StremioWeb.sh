#!/bin/bash

# Environment setup (based on GoogleChrome.sh)
export $(cat /proc/1/environ | tr '\0' '\n')
export DISPLAY=:0.0
export HOME="/userdata/system/add-ons/google-chrome"

app_dir="/userdata/system/add-ons/google-chrome"
app_image="${app_dir}/GoogleChrome.AppImage"
log_dir="/userdata/system/logs"
log_file="${log_dir}/stremio-web.log"
server_log="${log_dir}/stremio-server.log"

mkdir -p "${log_dir}"

SERVER_PID=""
cleanup() {
    if [ -n "${SERVER_PID}" ]; then
        kill "${SERVER_PID}" >/dev/null 2>&1 || true
    fi
    pkill -f "/opt/stremio/server.js" >/dev/null 2>&1 || true
    flatpak kill com.stremio.Stremio >/dev/null 2>&1 || true
}
trap cleanup EXIT INT TERM

# Kill any leftover server instance before starting
pkill -f "/opt/stremio/server.js" >/dev/null 2>&1 || true

# Run Stremio server directly on the host so it uses Batocera's full /usr/bin/ffmpeg (libx264/nvenc)
STREMIO_LOC="$(flatpak info --show-location com.stremio.Stremio 2>/dev/null)"
if [ -n "${STREMIO_LOC}" ] && [ -x "${STREMIO_LOC}/files/bin/node" ]; then
    APP_PATH="/userdata/saves/flatpak/data/.stremio-server" \
    LD_LIBRARY_PATH="${STREMIO_LOC}/files/lib:${LD_LIBRARY_PATH:-}" \
    "${STREMIO_LOC}/files/bin/node" "${STREMIO_LOC}/files/opt/stremio/server.js" > "${server_log}" 2>&1 &
    SERVER_PID=$!
else
    flatpak run --device=all --command=/app/opt/stremio/node com.stremio.Stremio /app/opt/stremio/server.js > "${server_log}" 2>&1 &
    SERVER_PID=$!
fi

# Wait briefly for EngineFS on port 11470
for _ in $(seq 1 10); do
    if curl -sf http://127.0.0.1:11470/settings >/dev/null 2>&1; then
        break
    fi
    sleep 0.5
done

if [ -x "${app_image}" ]; then
    cd "${app_dir}"
    ./GoogleChrome.AppImage --no-sandbox --test-type --kiosk \
        --ignore-gpu-blocklist --enable-features=PlatformHEVCDecoderSupport \
        --app="https://web.stremio.com/" "$@" > "${log_file}" 2>&1
else
    echo "GoogleChrome.AppImage not found or not executable." > "${log_file}"
    exit 1
fi
