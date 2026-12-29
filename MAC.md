# Ripcord for Mac: preview

**This has not run on a real Mac yet.** Its logic is tested against a pretend one (`tests/test_mac.py`). Expect rough edges.

1. Open Terminal, paste this and press Return. [Read what it does](install-mac.sh) first if you like.
   ```bash
   curl -fsSL https://raw.githubusercontent.com/Adyanullah-Khan/ripcord/main/install-mac.sh | bash
   ```
2. When macOS asks, switch **Terminal** on in **System Settings > Privacy & Security > Accessibility**.
3. Open **Ripcord** from Spotlight, press **Control+Option+R**, type an order and press Return. Hold **Esc** to stop it.

**In it:** opening apps and sites, clicking, typing, scrolling, routines, undo, practice mode, "when this, do that", app testing, and several cursors at once (needs Chrome, Edge or Brave).

**Not in it yet:** voice, the bending glass effect (the cursor is a still picture), and reading apps that hide their buttons.

Accessibility lets anything you run in Terminal control your Mac, not only Ripcord. Switch it off again when you are not using it.

If something goes wrong, run `~/Applications/Ripcord.command check` and [open an issue](https://github.com/Adyanullah-Khan/ripcord/issues) with what it prints, your Mac model and your macOS version.
