"""Nothing here presses anything or talks to Claude."""
import json, os, re, subprocess, sys, tempfile, threading, time, unittest, unittest.mock
from pathlib import Path
os.environ["RIPCORD_HOME"] = tempfile.mkdtemp()
from ripcord import engine, tricks
from unittest import mock

HANDS = (Path(engine.__file__).with_name("hands.ps1")).read_text(encoding="utf-8-sig")


class Orders(unittest.TestCase):
    def setUp(self): engine.apps.clear(); engine.apps.update({"google chrome": "x", "notepad": "y"})
    def test_simple_orders_need_no_ai(self):
        for x in ("open notepad", "open chrome", "open youtube", "scroll down", "press enter", "type hello", "volume 40", "new tab", "search youtube for cats"):
            self.assertTrue(callable(engine.plan(engine.norm(x), x)), x)
    def test_other_orders_go_to_claude(self):
        for x in ("open steam and go to my library", "what is a noun", "open regedit"): self.assertIsNone(engine.plan(engine.norm(x), x), x)
    def test_never_opened(self):
        for x in ("windows powershell", "registry editor", "uninstall steam", "windows security"): self.assertTrue(engine.NOT.search(x), x)


class Several(unittest.TestCase):
    def test_click_and_change_is_not_one_button(self):
        with unittest.mock.patch.object(engine, "do", lambda x, **k: "claude"), unittest.mock.patch.object(engine, "click", lambda n: "clicked " + n):
            self.assertEqual(engine.say("click the title box and change it to banana, then tick weekly"), "claude")
            self.assertEqual(engine.say("click terms and conditions"), "clicked terms and conditions")


class HeadStart(unittest.TestCase):
    def setUp(self): engine.apps.clear(); engine.apps.update({"notepad": "y", "steam": "z"})
    def test_starts_only_when_the_app_is_certain(self):
        self.assertTrue(callable(engine.head_start("open Steam and go to")))
        for x in ("open steam", "open steam an", "what is steam and", "delete notepad and", "open youtube and search", "close steam and"): self.assertIsNone(engine.head_start(x), x)
    def test_not_in_practice(self):
        engine.PRACTICE = True
        try: self.assertIsNone(engine.head_start("open steam and go to")); self.assertIn("I would open notepad", engine.say("open notepad"))
        finally: engine.PRACTICE = False


class Claude:
    """Stands in for Claude Code: gives one ready reply per turn."""
    def __init__(self, *turns): self.turns = list(turns)
    def kill(self): pass
    def poll(self): return None


class Loop(unittest.TestCase):
    """The whole order, with a made-up window. What reaches the hands is recorded, not done."""
    def run_order(self, turns, items, proc="paint", practice=False, thin=False, press=None):
        did = []
        def ask(timeout=8, **m):
            did.append(m); op = m["op"]
            if op in ("list", "eyes"): return {"title": "Shop", "proc": proc, "items": items, "thin": thin}
            return (press or {"found": "x", "i": 0}) if op == "press" else {"set": True}
        fake = Claude(*turns); self.sent = []
        def lines(p, text): self.sent.append(text); yield from p.turns.pop(0)
        keep = {k: getattr(engine, k) for k in ("ask", "lines", "spare", "warm", "proc_of", "steady", "PRACTICE")}
        engine.ask, engine.lines, engine.spare, engine.warm, engine.proc_of, engine.steady, engine.PRACTICE = ask, lines, fake, lambda: None, lambda h: proc, lambda h, act: act(), practice
        try: return engine.do("test"), did
        finally:
            for k, v in keep.items(): setattr(engine, k, v)
    ITEMS = [["Button", "Library", ""], ["Seen", "Play", ""]]
    def test_click_then_done(self):
        said, did = self.run_order([["CLICK 0", "LOOK"], ["DONE Library is open"]], self.ITEMS)
        self.assertEqual(said, "Library is open"); self.assertEqual([m["i"] for m in did if m["op"] == "press"], [0])
    def test_risky_press_is_left(self):
        said, _ = self.run_order([["CLICK 0", "DONE Bought"]], [["Button", "Buy now", ""]], press={"risky": "Buy now"}); self.assertIn("leave Buy now to you", said)
    def test_words_are_read_when_buttons_are_hidden(self):
        self.assertTrue(any(m["op"] == "eyes" for m in self.run_order([["DONE ok"]], self.ITEMS, thin=True)[1])); self.assertFalse(any(m["op"] == "eyes" for m in self.run_order([["DONE ok"]], self.ITEMS)[1]))
        self.assertTrue(any(m["op"] == "eyes" for m in self.run_order([["READ"], ["DONE ok"]], self.ITEMS)[1]))
    def test_kept_out_windows_are_not_read_or_pressed(self):
        said, did = self.run_order([["CLICK 0"]], self.ITEMS, proc="keepassxc", thin=True)
        self.assertFalse(any(m["op"] in ("eyes", "press") for m in did)); self.assertNotIn("Library", self.sent[0]); self.assertIn("don’t work in that window", said)
    def test_practice_presses_nothing(self):
        said, did = self.run_order([["CLICK 0", "TYPE hi", "KEY enter", "DONE ok"]], self.ITEMS, practice=True)
        self.assertEqual(said, "I would click Library, then type hi, then press enter."); self.assertTrue({m["op"] for m in did} <= {"mark", "list", "point"})


class Memory(Loop):
    """Teach it once and Rewind, with a made-up window and a folder of their own."""
    def setUp(self): self.d = tempfile.TemporaryDirectory(); self.was = tricks.HOME, engine.HOME; tricks.HOME = engine.HOME = Path(self.d.name)
    def tearDown(self): tricks.HOME, engine.HOME = self.was; self.d.cleanup()
    def replay(self, script, items, turns=()):
        real = engine.do; engine.do = lambda x: real(x, script=script)
        try: return self.run_order(list(turns), items)
        finally: engine.do = real
    def test_steps_are_kept_by_name(self):
        self.run_order([["CLICK 0", "TYPE hi", "LOOK"], ["CLICK 1", "DONE ok"]], self.ITEMS)
        self.assertEqual(engine.last["steps"], [["CLICK", "", "Button", "Library"], ["TYPE", "hi"], ["LOOK", ""], ["CLICK", "", "Seen", "Play"]])
        self.assertEqual(tricks.remember("Play my game"), "Got it. Say “Play my game” any time."); self.assertIn("play my game", tricks.routines())
        self.assertIn("already means something", tricks.remember("scroll down"))
    def test_names_that_start_with_my_can_be_run_and_forgotten(self):
        tricks.save({"my sum": {"order": "x", "steps": []}, "sum two": {"order": "x", "steps": []}})
        with unittest.mock.patch.object(tricks, "run", lambda n: "ran " + n):
            self.assertEqual([tricks.say(x) for x in ("my sum", "run my sum", "start my sum two")], ["ran my sum", "ran my sum", "ran sum two"])
        tricks.say("forget my sum"); tricks.say("forget my sum two"); self.assertEqual(tricks.routines(), {})
    def test_replay_never_asks_claude_and_finds_moved_buttons(self):
        said, did = self.replay([["CLICK", "", "Button", "Library"]], [["Button", "New", ""], ["Button", "Library", ""]])
        self.assertEqual((said, self.sent), ("Done.", [])); self.assertEqual([m["i"] for m in did if m["op"] == "press"], [1])
    def test_claude_takes_over_when_a_button_is_gone(self):
        said, _ = self.replay([["CLICK", "", "Button", "Old name"]], self.ITEMS, [["CLICK 0", "DONE Found it"]])
        self.assertEqual(said, "Found it"); self.assertIn("Old name", self.sent[0]); self.assertEqual(engine.last["steps"], [["CLICK", "", "Button", "Library"]])
    def test_replay_still_leaves_big_buttons(self):
        real = self.run_order; self.run_order = lambda t, i: real(t, i, press={"risky": "Buy now"})
        self.assertIn("leave Buy now", self.replay([["CLICK", "", "Button", "Buy now"]], [["Button", "Buy now", ""]])[0])
    def test_history_never_holds_typed_words(self):
        self.run_order([["TYPE my secret", "DONE ok"]], self.ITEMS); kept = (engine.HOME / "history.jsonl").read_text(encoding="utf-8")
        self.assertIn("Typed 9 characters", kept); self.assertNotIn("secret", kept)
    def test_rewind_goes_backwards_and_is_honest(self):
        order = []; engine.did.append({"order": "x", "steps": [["A", lambda: order.append("A") or ""], ["B", None], ["C", lambda: order.append("C") or ""]]})
        self.assertEqual(tricks.rewind(), "Undid 2 of 3 steps. Not undone: B."); self.assertEqual(order, ["C", "A"])


class When(unittest.TestCase):
    def test_words_that_are_turned_round_do_not_count(self):
        for t in ("In stock", "12 in stock now", "Yes: in  stock"): self.assertTrue(tricks.shown("in stock", t), t)
        for t in ("Not in stock", "Out of stock", "in stockings", "Email me when in stock", "isn't in stock"): self.assertFalse(tricks.shown("in stock", t), t)
    def watch(self, name, half):
        with tempfile.TemporaryDirectory() as d:
            opened, keep = [], (engine_think := engine.think, tricks.downloads, os.startfile); d = Path(d)
            engine.think, tricks.downloads, os.startfile = lambda *_: '{"on":"download","words":"","reload":false,"then":"open it"}', lambda: d, lambda f: opened.append(Path(f).name)
            try:
                _, wait = tricks.when("when my download finishes, open it"); (d / half).write_text("x")
                def finish(): time.sleep(1.5); (d / half).rename(d / name)
                threading.Thread(target=finish).start(); return wait(), opened
            finally: engine.think, tricks.downloads, os.startfile = keep
    def test_finished_download_opens(self): said, opened = self.watch("notes.pdf", "notes.pdf.crdownload"); self.assertEqual(opened, ["notes.pdf"])
    def test_programs_are_never_opened(self): said, opened = self.watch("setup.exe", "x.crdownload"); self.assertEqual(opened, []); self.assertIn("leave opening it to you", said)


class Own(unittest.TestCase):
    def test_only_this_pc_counts_as_your_own_app(self):
        bar = lambda *v: {"proc": "chrome", "items": [["Edit", "Address and search bar", x] for x in v]}
        for v in ("localhost:3000", "http://localhost:3000/a", "127.0.0.1:8000/x"): self.assertTrue(engine.local(bar(v)), v)
        for v in ("example.com", "localhost.evil.com", "evil.com/localhost:3000", "127.0.0.1.evil.com"): self.assertFalse(engine.local(bar(v)), v)
        self.assertFalse(engine.local(bar("evil.com", "localhost:3000"))); self.assertFalse(engine.local({"proc": "chrome", "items": [["Edit", "Address", "localhost:3000"]]})); self.assertFalse(engine.local({**bar("localhost:3000"), "proc": "notepad"}))


class Risky(unittest.TestCase):
    def test_big_buttons_are_left(self):
        rule = re.search(r'Risky = new Regex\(@?"(.+?)", ', HANDS)[1].replace('""', '"')
        for x in ("Send", "Buy now", "Delete file", "Install", "Sign in", "Place order", "Uninstall"): self.assertRegex(x, re.compile(rule, re.I), x)
        for x in ("Library", "Search", "Settings", "Play", "Store"): self.assertNotRegex(x, re.compile(rule, re.I), x)


class Mcp(unittest.TestCase):
    def test_handshake(self):
        ask = [{"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}, {"method": "notifications/initialized"}, {"id": 2, "method": "tools/list"}, {"id": 3, "method": "nope"}]
        r = subprocess.run([sys.executable, "-m", "ripcord", "mcp"], input="".join(json.dumps({"jsonrpc": "2.0", **m}) + "\n" for m in ask), capture_output=True, text=True, timeout=60)
        a = [json.loads(l) for l in r.stdout.splitlines()]
        self.assertEqual([m["id"] for m in a], [1, 2, 3]); self.assertEqual(a[1]["result"]["tools"][0]["name"], "use_pc"); self.assertEqual(len(a[1]["result"]["tools"]), 3); self.assertIn("error", a[2])



class Opening(unittest.TestCase):
    def check(self, there, now, front, **k):
        with mock.patch.object(engine, "windows", lambda: now), mock.patch.object(engine, "proc_of", lambda h: "app"), mock.patch.object(engine.u, "GetForegroundWindow", lambda: front, create=True):
            return engine.opened(there, 1, **k)
    def test_new_window(self): self.assertEqual(self.check({1: "files"}, [(1, "files"), (2, "paper")], 2), (2, "paper"))
    def test_file_in_a_window_that_was_there(self): self.assertEqual(self.check({1: "files", 2: "new tab"}, [(1, "files"), (2, "paper")], 1, file=True), (2, "paper"))
    def test_nothing_opened(self): self.assertIsNone(self.check({1: "files", 2: "video"}, [(1, "files"), (2, "next video")], 1))


if __name__ == "__main__": unittest.main()
