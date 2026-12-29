"""Nothing here presses anything or talks to Claude."""
import json, re, subprocess, sys, unittest
from pathlib import Path
from ripcord import engine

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


class Risky(unittest.TestCase):
    def test_big_buttons_are_left(self):
        rule = re.search(r'Risky = new Regex\(@?"(.+?)", ', HANDS)[1].replace('""', '"')
        for x in ("Send", "Buy now", "Delete file", "Install", "Sign in", "Place order", "Uninstall"): self.assertRegex(x, re.compile(rule, re.I), x)
        for x in ("Library", "Search", "Settings", "Play"): self.assertNotRegex(x, re.compile(rule, re.I), x)


class Mcp(unittest.TestCase):
    def test_handshake(self):
        ask = [{"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}, {"method": "notifications/initialized"}, {"id": 2, "method": "tools/list"}, {"id": 3, "method": "nope"}]
        r = subprocess.run([sys.executable, "-m", "ripcord", "mcp"], input="".join(json.dumps({"jsonrpc": "2.0", **m}) + "\n" for m in ask), capture_output=True, text=True, timeout=60)
        a = [json.loads(l) for l in r.stdout.splitlines()]
        self.assertEqual([m["id"] for m in a], [1, 2, 3]); self.assertEqual(a[1]["result"]["tools"][0]["name"], "use_pc"); self.assertIn("error", a[2])


if __name__ == "__main__": unittest.main()
