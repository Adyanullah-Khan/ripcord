"""What is different on a Mac. engine.py is written for Windows; at its end, on a Mac, it calls fit(), which replaces the parts that talk to Windows.
Window numbers are ones hands_mac.py hands out. Everything about windows is asked of that helper."""
import ctypes, fcntl, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path

ALLOW = "Ripcord needs your permission first. Open System Settings > Privacy & Security > Accessibility, turn on the app you started Ripcord from (usually Terminal), then start Ripcord again."
FOLDERS = ("/Applications", "/Applications/Utilities", "/System/Applications", "/System/Applications/Utilities", str(Path.home() / "Applications"))
KEYS = {"enter": ["enter"], "return": ["enter"], "escape": ["escape"], "tab": ["tab"], "space": ["space"], "backspace": ["backspace"], "up": ["up"], "down": ["down"], "left": ["left"], "right": ["right"], "page up": ["page up"], "page down": ["page down"],
        "home": ["home"], "end": ["end"], "undo": ["cmd", "z"], "redo": ["cmd", "shift", "z"], "copy": ["cmd", "c"], "paste": ["cmd", "v"], "select all": ["cmd", "a"], "save": ["cmd", "s"], "new tab": ["cmd", "t"], "close tab": ["cmd", "w"],
        "next tab": ["ctrl", "tab"], "refresh": ["cmd", "r"], "full screen": ["ctrl", "cmd", "f"], "go back": ["cmd", "["], "go forward": ["cmd", "]"]}
ALIAS = {"chrome": "google chrome", "vs code": "visual studio code", "code": "visual studio code", "files": "finder", "file explorer": "finder", "explorer": "finder", "settings": "system settings", "system preferences": "system settings", "teams": "microsoft teams",
         "word": "microsoft word", "excel": "microsoft excel", "powerpoint": "microsoft powerpoint", "edge": "microsoft edge", "zoom": "zoom us", "brave": "brave browser", "app store": "app store"}
NOT = re.compile(r"uninstall|terminal|iterm|console|script editor|automator|shortcuts|disk utility|keychain|passwords|migration|boot ?camp|recovery|firewall|security|directory utility|remote desktop|screen sharing|installer|activity monitor|1password|bitwarden")
KEEP_OUT = re.compile(r"^(claude|terminal|iterm2?|warp|ghostty|kitty|alacritty|wezterm|hyper|console|script editor|automator|keychain access|passwords|securityagent|usernotificationcenter|coreauthui|universalaccessauthwarn|activity monitor|disk utility|installer|1password.*|bitwarden|keepassxc|screen sharing|anydesk)$")
BROWSERS = ("google chrome", "microsoft edge", "brave browser", "safari", "firefox", "arc")
NEW = ("google chrome", "microsoft edge", "brave browser")  # these can be asked for a window of their own
MEDIA = {0xB3: 16, 0xB0: 17}
val = lambda h: getattr(h, "value", h) or 0


def fit(e):
    """e is the engine module."""
    try: cg = ctypes.CDLL("/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")
    except OSError: cg = None  # only in the tests, which run anywhere
    if cg:
        cg.CGEventSourceSecondsSinceLastEventType.restype = ctypes.c_double; cg.CGEventSourceSecondsSinceLastEventType.argtypes = [ctypes.c_int32, ctypes.c_uint32]
        cg.CGEventSourceKeyState.restype = cg.CGEventSourceButtonState.restype = ctypes.c_bool; cg.CGEventSourceKeyState.argtypes = [ctypes.c_int32, ctypes.c_uint16]; cg.CGEventSourceButtonState.argtypes = [ctypes.c_int32, ctypes.c_uint32]
    known = {}

    def info(h):
        h = val(h)
        if h not in known:
            r = e.ask(op="about", h=h)
            if r.get("error"): return {}
            known[h] = r
        return known[h]

    class User32:
        """The few Windows calls the engine makes itself, answered the Mac way."""
        def GetForegroundWindow(self): return e.ask(op="front").get("front") or 0
        def IsWindow(self, h): return bool(val(h)) and e.ask(op="is", h=val(h)).get("set", False)
        def IsWindowVisible(self, h): return True
        def IsIconic(self, h): return e.ask(op="about", h=val(h)).get("min", False)
        def ShowWindow(self, h, how): return e.ask(op="show", h=val(h)).get("set", False)
        def GetWindowTextW(self, h, into, n): into.value = e.ask(op="about", h=val(h)).get("title", "")[:n - 1]
        def PostMessageW(self, h, what, a, b): return e.ask(op="shut", h=val(h)).get("set", False) if what == 0x10 else False
        def GetAsyncKeyState(self, k):
            if not cg: return 0
            down = cg.CGEventSourceButtonState(1, {1: 0, 2: 1, 4: 2}[k]) if k in (1, 2, 4) else cg.CGEventSourceKeyState(1, 53) if k == 27 else False  # 1: only what the hands really press, not what Ripcord sends
            return 0x8000 if down else 0
        def mouse_event(self, what, x, y, by, _):
            by = by - 2 ** 32 if by >= 2 ** 31 else by; h = self.GetForegroundWindow()
            if h: e.ask(op="scroll", h=h, up=by > 0, lines=int(by / 90))
        def GetSystemMetrics(self, i): return int((e.ask(op="screen").get("box") or [0, 0, 1200, 800])[2 + i])

    def claude():
        for f in (os.environ.get("RIPCORD_CLAUDE"), shutil.which("claude"), Path.home() / ".local/bin/claude", "/opt/homebrew/bin/claude", "/usr/local/bin/claude"):
            if f and os.path.exists(f): return str(f)

    def learn():
        for d in FOLDERS:
            for f in sorted(Path(d).glob("*.app")) if os.path.isdir(d) else []:
                n = e.norm(f.stem)
                if n and not NOT.search(n): e.apps.setdefault(n, str(f))
        e.apps.setdefault("finder", "/System/Library/CoreServices/Finder.app")
        e.clicker = subprocess.Popen([sys.executable, str(Path(__file__).with_name("hands_mac.py"))], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=None if os.environ.get("RIPCORD_DEBUG") else subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", bufsize=1)
        line = e.clicker.stdout.readline()
        if not line: e.WHY = "The Mac helper did not start. Run: ripcord check"; return
        if not json.loads(line).get("trusted"): e.WHY = ALLOW; return
        e.READY.set(); threading.Thread(target=e.warm, daemon=True).start()
        for line in e.clicker.stdout: e.answers.put(line)

    def start(wait=20):
        """As on Windows, but says no at once if macOS has not been told to allow it."""
        if not e.READY.is_set() and not any(t.name == "ripcord" for t in threading.enumerate()): threading.Thread(target=learn, name="ripcord", daemon=True).start()
        end = time.time() + wait
        while time.time() < end and any(t.name == "ripcord" for t in threading.enumerate()):
            if e.READY.wait(.1): return True
        return e.READY.is_set()

    def idle(): return cg.CGEventSourceSecondsSinceLastEventType(1, 0xFFFFFFFF) if cg else 99

    def tap(keys, n=1):
        k = keys[0]
        if isinstance(k, str): e.ask(op="tap", keys=keys, n=n)
        elif k in (0xAF, 0xAE):
            by = 2 * n if k == 0xAF else -2 * n; subprocess.run(["osascript", "-e", f"set volume output volume ((output volume of (get volume settings)) + ({by}))"], capture_output=True)
        elif k == 0xAD: subprocess.run(["osascript", "-e", "set volume output muted (not (output muted of (get volume settings)))"], capture_output=True)
        elif k in MEDIA: e.ask(op="media", code=MEDIA[k])

    def write(text):
        r = e.ask(op="write", text=text, timeout=8 + len(text) / 200)
        if r.get("risky"): raise e.Halt("I don’t type in password boxes.")

    def windows():
        got = e.ask(op="windows").get("windows", [])
        for x in got: known[x["h"]] = x
        return [(x["h"], e.norm(x["title"])) for x in got]

    def window(name):  # a Mac window's title rarely says which app it is
        got = windows()
        return next((h for h, _ in got if e.norm(known[h]["proc"]) == name), None) or next((h for h, t in got if t == name), None)

    def front(h): return e.ask(op="bring", h=val(h)).get("set", False)
    def path_of(h): return info(h).get("path", "")
    def proc_of(h): return info(h).get("proc", "")
    def open_it(v, app_id=False): subprocess.run(["open", str(v)], capture_output=True)

    def lock(name, act, *a):
        with open(os.path.join(tempfile.gettempdir(), name), "w") as f:
            fcntl.flock(f, fcntl.LOCK_EX); return act(*a)

    def apart(v, h):  # -n and --args hand the address to the browser that is already open
        subprocess.Popen(["open", "-na", path_of(h), "--args", "--new-window", v])

    def goto(v, aim):
        if e.PART and v.startswith("http"): return own_window(v, aim)
        if not re.match(r"(https?|steam)://", v): return None
        before = {h for h, _ in windows()}; ok = (lambda h: proc_of(h) in BROWSERS) if v.startswith("http") else lambda h: proc_of(h).startswith("steam")
        now = e.u.GetForegroundWindow()
        if v.startswith("http") and proc_of(now) in NEW and now != aim and idle() < 20: apart(v, now)
        else:
            if aim and proc_of(aim) in BROWSERS: front(aim)
            open_it(v)
        return e.fresh(before, ok)

    def own_window(v, aim): return lock("ripcord-open", opened, v)

    def opened(v):
        before = {h for h, _ in windows()}; have = next((h for h in before if proc_of(h) in NEW), None)
        path = path_of(have) if have else next((e.apps[n] for n in NEW if n in e.apps), None)
        if path: subprocess.Popen(["open", "-na", path, "--args", "--new-window", v])
        elif e.PART: raise e.Halt("Several cursors at once needs Chrome, Edge or Brave on a Mac.")
        else: open_it(v); return e.fresh(before, lambda h: proc_of(h) in BROWSERS)
        end, h = time.time() + 10, None
        while not h and time.time() < end: time.sleep(.15); h = next((n for n, _ in windows() if n not in before and proc_of(n) in BROWSERS), None)
        if not h: return None
        i, n = map(int, (e.PART or "1/2").split("/")); x, y, wide, tall = e.ask(op="screen").get("box") or (0, 25, 1200, 800)
        e.ask(op="place", h=h, box=[x + (i - 1) * wide / n, y, wide / n, tall])
        for old in e.MINE: e.u.PostMessageW(old, 0x10, 0, 0)
        e.MINE.clear(); e.MINE.add(h); return h

    rules = e.RULES.replace("Windows PC", "Mac").replace("GO ms-settings:<page>, ", "").replace("NOTPC                      the user is not asking you to operate the PC", "NOTPC                      the user is not asking you to operate the Mac")
    vars(e).update(u=User32(), claude=claude, learn=learn, start=start, idle=idle, tap=tap, write=write, windows=windows, window=window, front=front, path_of=path_of, proc_of=proc_of, open_it=open_it, launch=open_it, goto=goto, own_window=own_window,
                   begin=lambda: None, sent=lambda: None, borrow=lambda h, act: lock("ripcord-hands", e.borrowed, h, act), KEYS=KEYS, ALIAS=ALIAS, NOT=NOT, KEEP_OUT=KEEP_OUT, BROWSERS=BROWSERS, RULES=rules)
