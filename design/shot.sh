#!/bin/bash
# shot.sh page.html out.png WIDTH HEIGHT [scale]: a page as a picture, with a see-through background
"/c/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --user-data-dir="$TEMP/ripcord-shot-$$" --hide-scrollbars --allow-file-access-from-files --default-background-color=00000000 --force-device-scale-factor=${5:-1} --window-size=$3,$4 --screenshot="$(cygpath -w "$(realpath -m "$2")")" "file:///$(cygpath -m "$(realpath "$1")")" 2>/dev/null; rm -rf "$TEMP/ripcord-shot-$$"
