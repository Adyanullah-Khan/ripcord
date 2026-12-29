"""Runs the Mac code anywhere, against a pretend Mac: its windows, controls and keyboard are the small classes below. It shows the logic is right, not that macOS agrees."""
import importlib.util, json, os, sys, tempfile, types, unittest, unittest.mock
from pathlib import Path
os.environ.setdefault("RIPCORD_HOME", tempfile.mkdtemp())
import ripcord
HERE = Path(ripcord.__file__).parent


class E:
    """One control. press: what happens when it is pressed."""
    def __init__(self, role, title="", at=(110, 110, 80, 20), inside=(), press=None, **a):
        self.a = {"AXRole": role, "AXPosition": ("v", 1, at[:2]), "AXSize": ("v", 2, at[2:]), "AXChildren": list(inside), **({"AXTitle": title} if title else {}), **a}; self.pressed, self.press, self.gone, self.fixed = 0, press, False, ()
        for c in inside: c.a["AXParent"] = self


def look(e, n, _):
    if e.gone: return -25202, None
    return (0, e.a[n]) if e.a.get(n) is not None else (-25212, None)


def put(e, n, v):
    if n in e.fixed: return -25201
    e.a[n] = v; return 0


def do_(e, n):
    if n == "AXPress" and e.a["AXRole"] in ("AXButton", "AXCheckBox", "AXCloseButton") and e.press is not False:
        e.pressed += 1
        if e.a["AXRole"] == "AXCheckBox": e.a["AXValue"] = 0 if e.a.get("AXValue") else 1
        if e.press: e.press()
        return 0
    return 0 if n == "AXRaise" else -25206


class App:
    def __init__(self, name, pid, windows): self.name, self.pid, self.top = name, pid, E("AXApplication", name, AXWindows=windows, AXFocusedWindow=windows[0] if windows else None)
    def processIdentifier(self): return self.pid
    def localizedName(self): return self.name
    def activationPolicy(self): return 0
    def bundleURL(self): return types.SimpleNamespace(path=lambda: f"/Applications/{self.name}.app")
    def activateWithOptions_(self, _): MAC.front = self


class MAC: apps, front, sent, under = [], None, [], None


def fakes():
    ax = types.ModuleType("ApplicationServices"); kit = types.ModuleType("AppKit"); q = types.ModuleType("Quartz")
    ax.AXUIElementCopyAttributeValue = look; ax.AXUIElementSetAttributeValue = put; ax.AXUIElementPerformAction = do_; ax.AXUIElementSetMessagingTimeout = lambda *a: 0
    ax.AXUIElementCopyMultipleAttributeValues = lambda e, names, o, _: (-25202, None) if e.gone else (0, [e.a[n] if e.a.get(n) is not None else ("v", 5, -25212) for n in names])
    ax.AXValueGetType = lambda v: v[1] if isinstance(v, tuple) else 1 / 0
    ax.AXValueGetValue = lambda v, kind, _: (True, v[2]) if v[1] == kind else (False, None)
    ax.AXValueCreate = lambda kind, v: ("v", kind, v)
    ax.AXUIElementIsAttributeSettable = lambda e, n, _: (0, n not in e.fixed and (n != "AXValue" or e.a["AXRole"] in ("AXTextField", "AXTextArea")))
    ax.AXUIElementCopyActionNames = lambda e, _: (0, ["AXPress"] if e.a["AXRole"] in ("AXButton", "AXCheckBox") and e.press is not False else [])
    ax.AXUIElementCreateApplication = lambda pid: next(a.top for a in MAC.apps if a.pid == pid)
    ax.AXUIElementCreateSystemWide = lambda: E("system", AXFocusedUIElement=MAC.under)
    ax.AXUIElementCopyElementAtPosition = lambda s, x, y, _: (0, MAC.under) if MAC.under else (-1, None)
    ax.AXUIElementGetPid = lambda e, _: (0, e.a.get("pid", MAC.front.pid))
    space = types.SimpleNamespace(runningApplications=lambda: MAC.apps, frontmostApplication=lambda: MAC.front); kit.NSWorkspace = types.SimpleNamespace(sharedWorkspace=lambda: space)
    q.CGEventCreate = lambda s: "e"; q.CGEventGetLocation = lambda e: (5, 5); q.CGEventCreateMouseEvent = lambda s, k, at, b: ("mouse", k, at); q.CGEventCreateKeyboardEvent = lambda s, c, d: {"code": c, "down": d}
    q.CGEventSetFlags = lambda e, f: isinstance(e, dict) and e.update(flags=f); q.CGEventSetIntegerValueField = lambda *a: None; q.CGEventKeyboardSetUnicodeString = lambda e, n, t: e.update(text=t, n=n)
    q.CGEventPost = lambda tap, e: MAC.sent.append(e); q.CGWarpMouseCursorPosition = lambda p: MAC.sent.append(("back", p)); q.CGEventCreateScrollWheelEvent = lambda *a: {"wheel": a[-1]}; q.CGEventSetLocation = lambda *a: None; q.CGEventPostToPid = lambda pid, e: MAC.sent.append((pid, e))
    return {"ApplicationServices": ax, "AppKit": kit, "Quartz": q, "fcntl": types.SimpleNamespace(flock=lambda *a: None, LOCK_EX=2, LOCK_NB=4)}


def load(name, file):
    s = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m


with unittest.mock.patch.dict(sys.modules, fakes()), unittest.mock.patch.object(sys, "platform", "darwin"):
    hands = load("hands_mac_test", "hands_mac.py")
    engine = load("ripcord.engine_mac_test", "engine.py")  # a second copy, set up as it is on a Mac


class Case(unittest.TestCase):
    def setUp(self):
        self.box = E("AXTextField", "Title", (120, 130, 200, 20), AXValue="old"); self.tick = E("AXCheckBox", "Weekly", (120, 160, 80, 20), AXValue=0); self.send = E("AXButton", "Send message", (120, 190, 80, 20)); self.add = E("AXButton", "Add", (120, 220, 80, 20))
        self.secret = E("AXTextField", "Password", (120, 250, 80, 20), AXSubrole="AXSecureTextField", AXValue="hunter2"); self.far = E("AXButton", "Below the fold", (120, 5000, 80, 20)); self.odd = E("AXButton", "Odd", (120, 280, 80, 20), press=False)
        self.close = E("AXCloseButton", "", (101, 101, 10, 10), press=lambda: (setattr(self.win, "gone", True), self.notes.top.a.update(AXWindows=[], AXFocusedWindow=None)))
        self.close.a["AXSubrole"] = "AXCloseButton"
        self.win = E("AXWindow", "My list", (100, 100, 600, 500), [E("AXGroup", inside=[self.box, self.tick, self.send, self.add, self.secret, self.far, self.odd])], AXSubrole="AXStandardWindow", AXCloseButton=self.close)
        self.term = App("Terminal", 1, [E("AXWindow", "zsh", (0, 0, 500, 500), AXSubrole="AXStandardWindow")]); self.notes = App("Notes", 2, [self.win])
        MAC.apps, MAC.front, MAC.sent, MAC.under = [self.notes, self.term], self.notes, [], None
        hands.wins.clear(); hands.items = []; hands.past.clear(); hands.field = hands.win = hands.made = None; hands.woken.update((1, 2)); hands.Ghost.state = "off"
        self.h = hands.top()
        def ask(timeout=8, **m):
            m = json.loads(json.dumps(m))  # as it travels to the helper
            try: return json.loads(json.dumps(hands.answer(m)))
            except Exception as e: return {"error": repr(e)}
        engine.ask = ask; engine.apps.clear(); engine.apps.update(notes="/Applications/Notes.app"); engine.did.clear(); engine.last.clear()
        engine.warm = lambda: None
    def at(self, name): r = engine.ask(op="list", h=self.h); return next(i for i, x in enumerate(r["items"]) if x[1] == name)
    def press(self, name, **k): return engine.ask(**{"op": "press", "i": self.at(name), "times": 1, "right": False, **k})

    def test_reading(self):
        r = engine.ask(op="list", h=self.h); self.assertEqual((r["title"], r["proc"]), ("My list", "notes")); names = [x[1] for x in r["items"]]
        self.assertIn(["Edit", "Title", "old"], r["items"]); self.assertIn(["CheckBox", "Weekly", "off"], r["items"]); self.assertNotIn("Below the fold", names); self.assertNotIn("hunter2", json.dumps(r))
    def test_risky_is_left(self):
        self.assertEqual(self.press("Send message"), {"risky": "Send message"}); self.assertEqual(self.send.pressed, 0); self.assertIn("risky", self.press("Password"))
        i = self.at("Add"); self.add.a["AXTitle"] = "Delete all"; self.assertEqual(engine.ask(op="press", i=i, times=1, right=False), {"risky": "Delete all"}); self.assertEqual(self.add.pressed, 0)
        self.press("Send message", own=True); self.assertEqual(self.send.pressed, 1)  # only on the user's own page being tested
        for x in ("Move to Trash", "Don’t Save", "Force Quit", "£4.99"): self.assertTrue(hands.stop(x, "Button"), x)
    def test_tick_and_undo(self):
        self.press("Weekly"); self.assertEqual(self.tick.a["AXValue"], 1); self.assertEqual(hands.past[-1](), ""); self.assertEqual(self.tick.a["AXValue"], 0)
    def test_fill_and_undo(self):
        self.press("Title"); self.assertEqual(engine.ask(op="fill", text="new"), {"set": True}); self.assertEqual(self.box.a["AXValue"], "new"); self.assertEqual(hands.past[-1](), ""); self.assertEqual(self.box.a["AXValue"], "old")
    def test_real_click(self):
        self.assertTrue(self.press("Odd")["need"]); i = self.at("Odd"); self.assertEqual(engine.ask(op="real", i=i, times=1, right=False), {"error": "covered"})
        MAC.under = self.odd; engine.ask(op="real", i=i, times=1, right=False); self.assertEqual([e[1] for e in MAC.sent], [1, 2, (5, 5)])
        MAC.under = self.send; MAC.sent.clear(); self.assertIn("risky", engine.ask(op="real", i=i, times=1, right=False)); self.assertEqual(MAC.sent, [])
    def test_typing(self):
        engine.write("héllo 🎈 a long line of words"); self.assertEqual("".join(e["text"] for e in MAC.sent if e["down"]), "héllo 🎈 a long line of words")
        MAC.under, MAC.sent[:] = self.secret, []
        with self.assertRaises(engine.Halt): engine.write("x")
        self.assertEqual(MAC.sent, [])
    def test_keys(self):
        for n, k in engine.KEYS.items(): self.assertIn(k[-1], hands.CODES, n); self.assertTrue(all(x in hands.FLAGS for x in k[:-1]), n)
        engine.tap(engine.KEYS["save"]); self.assertEqual((MAC.sent[0]["code"], MAC.sent[0]["flags"]), (1, 1 << 20))
    def test_simple_orders(self):
        for x in ("open notes", "open youtube", "scroll down", "press enter", "type hello", "volume 40", "new tab"): self.assertTrue(callable(engine.plan(engine.norm(x), x)), x)
        engine.say("scroll down"); self.assertEqual(MAC.sent, [(2, {"wheel": -8})])
        self.assertEqual(engine.say("click send message"), "I’ll leave Send message to you."); self.assertEqual(engine.say("click add"), ""); self.assertEqual(self.add.pressed, 1)
        self.assertEqual(engine.say("close notes"), "Closed."); self.assertTrue(self.win.gone)
    def test_opening(self):
        with unittest.mock.patch.object(engine.subprocess, "run") as run: engine.launch("/Applications/Notes.app"); self.assertEqual(run.call_args[0][0], ["open", "/Applications/Notes.app"])
        self.assertEqual(engine.window("notes"), self.h)
    def test_terminal_and_claude_are_left_alone(self):
        MAC.front = self.term
        self.assertEqual(engine.say("click ok"), "I don’t click in that window."); self.assertEqual(engine.say("type hello"), "I don’t type in that window."); self.assertIn("may not operate", engine.screen(hands.top())[0])
        for n in ("terminal", "claude", "iterm2", "keychain access", "securityagent"): self.assertTrue(engine.KEEP_OUT.match(n), n)
        for n in ("terminal", "keychain access", "disk utility", "script editor"): self.assertTrue(engine.NOT.search(n), n)
    def test_whole_job(self):
        class Claude:
            turns = [f"CLICK 0\nTYPE Milk\nCLICK 1\nLOOK\n", "CLICK 3\nLOOK\n", "CLICK 2\nDONE Sent.\n"]
            def __init__(self): self.stdin, self.heard = self, []
            def write(self, s): self.heard.append(s)
            def poll(self): return None
            def kill(self): pass
            @property
            def stdout(self):
                yield json.dumps({"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"text": self.turns.pop(0)}}}); yield json.dumps({"type": "result"})
        c = engine.spare = Claude(); said = engine.do("put Milk in the title, tick weekly, add it and send it")
        self.assertEqual(said, "Ready. I’ll leave Send message to you."); self.assertEqual((self.box.a["AXValue"], self.tick.a["AXValue"], self.add.pressed, self.send.pressed), ("Milk", 1, 1, 0)); self.assertIn("Weekly = on", c.heard[1])
        for _, undo in reversed(engine.did[-1]["steps"]):
            if undo: self.assertEqual(undo(), "")
        self.assertEqual((self.box.a["AXValue"], self.tick.a["AXValue"]), ("old", 0))
    def test_rules_are_for_a_mac(self): self.assertNotIn("Windows PC", engine.RULES); self.assertNotIn("ms-settings", engine.RULES)


if __name__ == "__main__": unittest.main()
