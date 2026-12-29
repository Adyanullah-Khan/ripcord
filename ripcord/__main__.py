"""ripcord            the box: Ctrl+Alt+R, then type or speak
ripcord "..."      carries out one order
ripcord practice   the box, or one order after it, showing what it would do and doing none of it
ripcord swarm "..."             several cursors at once, then one answer
ripcord teach "name" "..."      does the order and remembers how. After that: ripcord "name"
ripcord when "..."              waits, then does it: "when my download finishes, open it"
ripcord test URL "check" ...    uses an app like a person would and says what works
ripcord routines | history      what it was taught, what it did
ripcord connect    adds Ripcord to Claude Code
ripcord shortcut   adds Ripcord to the Start menu
ripcord check      says what is ready and what is missing
ripcord ears       gets the speech models ready (about 560 MB, once)
ripcord demo       shows the cursor, presses nothing
ripcord mcp        the MCP server (Claude starts this itself)"""
import subprocess, sys, time
from pathlib import Path


def check():
    from . import engine
    who = engine.claude()
    rows = [("Python", sys.version_info >= (3, 10), sys.version.split()[0]), ("Claude Code", bool(who), who or "not found: claude.com/claude-code"), ("Hands", engine.start(), f"{len(engine.apps)} apps known")]
    if who:
        t = time.time()
        try:
            engine.warm(); said = "".join(engine.lines(engine.spare, "The user said: what day is it?\n\nWindow: none")); ok = "NOTPC" in said
            rows.append(("Signed in", ok, f"answered in {time.time() - t:.1f} s" if ok else said[:80]))
        except Exception as e: rows.append(("Signed in", False, f"{e} Run claude once and sign in."))
    if not rows[2][1]: print(engine.WHY)
    for name, ok, note in rows: print(f"  {'ok ' if ok else 'NO '} {name:<12} {note}")
    return 0 if all(r[1] for r in rows) else 1


def demo():
    from . import engine as e
    if not e.start(): return print(e.WHY) or 1
    x, y = e.u.GetSystemMetrics(0) // 3, e.u.GetSystemMetrics(1) // 3
    for state, text, dx, dy in (("think", "Thinking", 0, 0), ("open", "Opening Steam", 260, 60), ("click", "Clicking Library", 480, 200), ("type", "Typing", 200, 260), ("wait", "Waiting for a gap", 200, 260), ("done", "Done", 420, 120)):
        e.ask(op="mark", state=state, text=text, x=x + dx, y=y + dy); time.sleep(1.6)
    return 0


def ears():
    if sys.platform != "win32": return print("Voice isn't in the Mac version yet.") or 1
    from . import ears as e
    for name in (e.QUICK, e.GOOD): e.model(name, 4)
    return print("  ok  Hearing      runs on this PC") or 0


def connect():
    from . import engine
    if not engine.claude(): return print("Install Claude Code first: claude.com/claude-code") or 1
    subprocess.run([engine.claude(), "mcp", "remove", "--scope", "user", "ripcord"], env=engine.env(), capture_output=True)  # so that installing again updates it
    return subprocess.run([engine.claude(), "mcp", "add", "--scope", "user", "ripcord", "--", sys.executable, "-m", "ripcord", "mcp"], env=engine.env()).returncode


def shortcut():
    if sys.platform == "darwin": return print("install-mac.sh makes this on a Mac.") or 0
    exe = Path(sys.executable).with_name("pythonw.exe"); icon = Path(__file__).with_name("ripcord.ico")
    q = lambda s: str(s).replace("'", "''")
    return subprocess.run(["powershell", "-NoProfile", "-Command", f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Programs')) 'Ripcord.lnk'));$s.TargetPath='{q(exe)}';$s.Arguments='-m ripcord';$s.IconLocation='{q(icon)}';$s.Save()"]).returncode


def main():
    a = sys.argv[1:]
    if sys.platform not in ("win32", "darwin"): return print("Ripcord works on Windows, with a preview for Mac.") or 1
    for f in (sys.stdout, sys.stderr):
        if f: f.reconfigure(encoding="utf-8", errors="replace")
    if a[:1] == ["practice"]:
        from . import engine
        engine.PRACTICE = True; a = a[1:]
    if not a:
        if sys.platform == "darwin": from . import box_mac as box
        else: from . import box
        return box.run()
    if a[0] in ("-h", "--help", "help"): return print(__doc__) or 0
    if len(a) == 1 and a[0] in ("check", "demo", "connect", "shortcut", "ears"): return globals()[a[0]]()
    if a == ["mcp"]:
        from . import mcp
        return mcp.run()
    from . import engine, tricks
    if a == ["routines"]:
        for n, r in tricks.routines().items(): print(f"{n:<24} {r['order']}")
        return 0
    if a == ["history"]:
        for r in tricks.history(): print(f"{r['when']}  {r['order']}\n    " + "; ".join(r["steps"]))
        return 0
    if not engine.start(): return print(engine.WHY) or 1
    if a[0] == "part" and engine.PART: print(engine.do(" ".join(a[1:]), note=tricks.PART_NOTE, limit=110) or "It could not be done on the PC."); return 0
    if a[0] == "swarm" and a[1:]: print(tricks.swarm(" ".join(a[1:]), lambda j, got: print(f"  - {j}\n    {got}", flush=True))); return 0
    if a[0] == "teach" and len(a) == 3:
        print(engine.say(a[2]) or "Done."); print(tricks.remember(a[1])); return 0
    if a[0] == "test" and len(a) > 2: got = tricks.test(a[1], a[2:]); print(got); return int("FAIL  " in got or "passed." not in got)
    if a[0] == "when" and a[1:]:
        h = next((h for h, _ in engine.windows() if not engine.KEEP_OUT.match(engine.proc_of(h)) and not engine.u.IsIconic(h)), None)  # the window behind the terminal
        said, wait = tricks.when("when " + " ".join(a[1:]).removeprefix("when "), h); print(said, flush=True)
        if wait: print(wait())
        return 0
    said = engine.say(" ".join(a))
    print("That isn’t something to do on the PC." if said is None else said or "Done.")
    time.sleep(1.3)  # lets the cursor finish its goodbye
    return 0


if __name__ == "__main__":
    sys.exit(main())
