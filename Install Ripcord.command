#!/bin/bash
# Double-click this on a Mac to set up Ripcord. It fetches install-mac.sh from https://github.com/Adyanullah-Khan/ripcord and runs it.
cd "$HOME" || exit 1
script="$(curl -fsSL "${RIPCORD_SCRIPT:-https://raw.githubusercontent.com/Adyanullah-Khan/ripcord/main/install-mac.sh}")" || { echo 'That download did not work. Check your internet, then open this again.'; exit 1; }
exec /bin/bash -c "$script"
