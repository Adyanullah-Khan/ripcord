# Ripcord for Mac: preview

**This has not run on a real Mac yet.** Its logic is tested against a pretend one (`tests/test_mac.py`). Expect rough edges.

1. Download [Install-Ripcord-Mac.zip](https://github.com/Adyanullah-Khan/ripcord/releases/latest/download/Install-Ripcord-Mac.zip) and double-click **Install Ripcord**. If your Mac blocks it, open Terminal, paste this and press Return instead. [Read what it does](install-mac.sh) first if you like.
   ```bash
   curl -fsSL https://raw.githubusercontent.com/Adyanullah-Khan/ripcord/main/install-mac.sh | bash
   ```
2. Switch **Terminal** on in the Accessibility list it opens. Setup carries on by itself.
3. Press **Control+Option+R**, type an order and press Return. Hold **Esc** to stop it. Next time, open **Ripcord** from Spotlight.

**In it:** opening apps and sites, clicking, typing, scrolling, routines, undo, practice mode, "when this, do that", app testing, and several cursors at once (needs Chrome, Edge or Brave).

**Not in it yet:** voice, the bending glass effect (the cursor is a still picture), and reading apps that hide their buttons.

Accessibility lets anything you run in Terminal control your Mac, not only Ripcord. Switch it off again when you are not using it.

If something goes wrong, run `~/Applications/Ripcord.command check` and [open an issue](https://github.com/Adyanullah-Khan/ripcord/issues) with what it prints, your Mac model and your macOS version.
