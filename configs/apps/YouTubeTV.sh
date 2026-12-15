#!/bin/bash

# Environment setup (based on GoogleChrome.sh)
export $(cat /proc/1/environ | tr '\0' '\n')
export DISPLAY=:0.0
export HOME="/userdata/system/add-ons/google-chrome"

app_dir="/userdata/system/add-ons/google-chrome"
app_image="${app_dir}/GoogleChrome.AppImage"
log_dir="/userdata/system/logs"
log_file="${log_dir}/youtube-tv.log"

mkdir -p "${log_dir}"

TV_UA="Mozilla/5.0 (SMART-TV; Linux; Tizen 6.0) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/4.0 Chrome/76.0.3809.146 TV Safari/537.36"

if [ -x "${app_image}" ]; then
    cd "${app_dir}"
    ./GoogleChrome.AppImage --no-sandbox --test-type --kiosk \
        --user-agent="${TV_UA}" \
        --app="https://www.youtube.com/tv" "$@" > "${log_file}" 2>&1
else
    echo "GoogleChrome.AppImage not found or not executable." > "${log_file}"
    exit 1
fi
