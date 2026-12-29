#!/bin/bash
# Sets up the Mac preview of Ripcord for you only, with no administrator password. It gets its own Python (kept in ~/.ripcord, away from everything else),
# Claude Code if it is missing, then Ripcord, a "Ripcord" you can open from Spotlight, and its connection to Claude Code.
# To remove it: rm -rf ~/.ripcord ~/Applications/Ripcord.command, then: claude mcp remove --scope user ripcord
say() { printf '  \033[38;5;173m%s\033[0m\n' "$1"; }
main() {
    printf '\n  Ripcord for Mac (preview)\n\n'
    [ "$(uname)" = Darwin ] || { say 'This is for a Mac. On Windows, use Install-Ripcord.cmd.'; return 1; }
    local here home="$HOME/.ripcord" claude py
    py="$home/venv/bin/python"; here="ripcord-pc @ https://github.com/Adyanullah-Khan/ripcord/archive/refs/heads/main.zip"
    if [ -n "$RIPCORD_FROM" ]; then here="$RIPCORD_FROM"
    elif [ -n "${BASH_SOURCE[0]}" ] && [ -f "$(dirname "${BASH_SOURCE[0]}")/pyproject.toml" ]; then here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; fi  # a copy you downloaded
    mkdir -p "$home" "$HOME/Applications"

    if [ ! -x "$home/bin/uv" ]; then
        say 'Getting Python (about a minute)...'
        curl -LsSf https://astral.sh/uv/install.sh | env UV_UNMANAGED_INSTALL="$home/bin" sh >/dev/null 2>&1
        [ -x "$home/bin/uv" ] || { say 'That download did not work. Check your internet, then run this again.'; return 1; }
    fi
    export UV_PYTHON_INSTALL_DIR="$home/python"
    [ -x "$py" ] || "$home/bin/uv" venv --quiet --python-preference only-managed --python 3.12 "$home/venv" || { say 'Python did not install. The reason is above.'; return 1; }
    say 'Installing Ripcord...'
    "$home/bin/uv" pip install --quiet --python "$py" --refresh-package ripcord-pc --reinstall-package ripcord-pc "$here" || { say 'Ripcord did not install. The reason is above.'; return 1; }

    find_claude() { (cd / && "$py" -c 'from ripcord import engine; print(engine.claude() or str())'); }
    claude="$(find_claude)"
    if [ -z "$claude" ]; then
        say 'Getting Claude Code from claude.ai...'
        curl -fsSL https://claude.ai/install.sh | bash >/dev/null; claude="$(find_claude)"
        [ -n "$claude" ] || { say 'Claude Code did not install. Get it from https://claude.com/claude-code, then run this again.'; return 1; }
    fi
    "$claude" auth status >/dev/null 2>&1 || { say 'Sign in to Claude in the browser window that opens.'; "$claude" auth login </dev/tty; }

    say 'Connecting it to Claude Code...'
    (cd / && "$py" -m ripcord connect >/dev/null)
    printf '#!/bin/bash\ncd /\nexec "%s" -m ripcord "$@"\n' "$py" > "$HOME/Applications/Ripcord.command"; chmod +x "$HOME/Applications/Ripcord.command"
    allowed() { (cd / && "$py" -c "import sys, ApplicationServices as a; sys.exit(not a.AXIsProcessTrustedWithOptions({a.kAXTrustedCheckOptionPrompt: $1}))"); }
    if ! allowed True; then  # macOS shows its own question; the switch is the user's to press
        say 'One switch left: turn on Terminal in the Accessibility list. This carries on by itself once you have.'
        open 'x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility'
        for _ in $(seq "${RIPCORD_WAIT:-150}"); do allowed False && break; sleep 2; done
    fi
    if (cd / && "$py" -m ripcord check); then
        printf '\n  Ready. Leave this window open and press Control+Option+R anywhere.\n  Next time, open Ripcord from Spotlight.\n\n'
        [ -n "$RIPCORD_QUIET" ] || "$HOME/Applications/Ripcord.command"
    else
        printf '\n'; say 'If macOS asked about Accessibility: switch Terminal on there, then open Ripcord from Spotlight.'
    fi
}
main
