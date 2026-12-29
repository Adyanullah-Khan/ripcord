"""The box on a Mac: press Control+Option+R anywhere, type what you want, press Return. The window you were in stays in front. The menu bar has the rest."""
import fcntl, os, tempfile, threading
import AppKit, objc
from Foundation import NSObject
from PyObjCTools import AppHelper
from . import engine, tricks

HINT = "Return to go   ·   hold Esc to stop   ·   Control+Option+R to come back"
WIDE, TALL = 620, 84
colour = lambda r, g, b: AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(r / 255, g / 255, b / 255, 1)


class RipcordPanel(AppKit.NSPanel):
    def canBecomeKeyWindow(self): return True  # it takes typing without coming forward as an app, so your window stays yours


class RipcordBox(NSObject):
    @objc.python_method
    def build(self):
        cream, ink, soft = colour(250, 249, 245), colour(61, 57, 41), colour(135, 131, 111); self.turn = 0
        self.panel = p = RipcordPanel.alloc().initWithContentRect_styleMask_backing_defer_(AppKit.NSMakeRect(0, 0, WIDE, TALL), 1 << 7, 2, False)
        p.setLevel_(25); p.setOpaque_(False); p.setBackgroundColor_(AppKit.NSColor.clearColor()); p.setHasShadow_(True); p.setCollectionBehavior_(1 | 256); p.setHidesOnDeactivate_(False); p.setReleasedWhenClosed_(False)
        v = p.contentView(); v.setWantsLayer_(True); v.layer().setBackgroundColor_(cream.CGColor()); v.layer().setCornerRadius_(16); v.layer().setBorderWidth_(1.5); v.layer().setBorderColor_(colour(217, 119, 87).CGColor())
        pic = AppKit.NSImageView.alloc().initWithFrame_(AppKit.NSMakeRect(14, 16, 52, 52)); pic.setImage_(AppKit.NSImage.alloc().initWithContentsOfFile_(os.path.join(os.path.dirname(__file__), "cursor.png"))); pic.setImageScaling_(3); v.addSubview_(pic)
        def text(y, tall, font, col):
            f = AppKit.NSTextField.alloc().initWithFrame_(AppKit.NSMakeRect(78, y, WIDE - 100, tall)); f.setBezeled_(False); f.setDrawsBackground_(False); f.setFont_(font); f.setTextColor_(col); f.setFocusRingType_(1); v.addSubview_(f); return f
        self.line = text(38, 28, AppKit.NSFont.fontWithName_size_("Georgia", 18) or AppKit.NSFont.systemFontOfSize_(18), ink); self.line.setDelegate_(self)
        self.note = text(15, 18, AppKit.NSFont.systemFontOfSize_(11), soft); self.note.setEditable_(False); self.note.setSelectable_(False)
        self.item = AppKit.NSStatusBar.systemStatusBar().statusItemWithLength_(-1); self.item.button().setTitle_("Ripcord"); menu = AppKit.NSMenu.alloc().init()
        for name, what in (("Ask Ripcord", "show:"), ("Undo the last order", "undo:"), ("What it did", "story:"), ("My routines", "taught:"), ("Stop watching", "unwatch:"), ("Practice mode", "practice:"), ("Quit Ripcord", "leave:")):
            i = menu.addItemWithTitle_action_keyEquivalent_(name, what, ""); i.setTarget_(self)
        self.item.setMenu_(menu); tricks.NOTIFY = lambda t: AppHelper.callAfter(self.say, t)
        def key(ev):
            if ev.keyCode() == 15 and ev.modifierFlags() & 0x1E0000 == 0xC0000: self.show_(None); return True  # R, with Control and Option only
        self.far = AppKit.NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(1 << 10, lambda ev: key(ev) and None)
        self.near = AppKit.NSEvent.addLocalMonitorForEventsMatchingMask_handler_(1 << 10, lambda ev: None if key(ev) else ev)
        return self

    def show_(self, _):
        self.turn += 1; self.line.setEditable_(True); self.line.setStringValue_(""); self.note.setStringValue_(("Practice mode   ·   " if engine.PRACTICE else "") + HINT); self.place(TALL)
        self.panel.makeKeyAndOrderFront_(None); self.panel.makeFirstResponder_(self.line)

    @objc.python_method
    def place(self, tall):
        f = AppKit.NSScreen.mainScreen().visibleFrame(); top = f.origin.y + f.size.height * .76
        self.panel.setFrame_display_(AppKit.NSMakeRect(f.origin.x + (f.size.width - WIDE) / 2, top - tall, WIDE, tall), True); self.line.setFrame_(AppKit.NSMakeRect(78, 38, WIDE - 100, tall - 56))

    def control_textView_doCommandBySelector_(self, control, view, what):
        what = what.decode() if isinstance(what, bytes) else str(what)
        if what == "insertNewline:": self.go(); return True
        if what == "cancelOperation:": self.panel.orderOut_(None); return True
        return False

    @objc.python_method
    def go(self):
        x = str(self.line.stringValue()).strip(); self.panel.orderOut_(None)
        if x: self.work(lambda: engine.say(x) if engine.start() else engine.WHY)

    @objc.python_method
    def work(self, job):
        def run():
            try: said = job()
            except Exception as e: said = f"Something went wrong: {e}"
            AppHelper.callAfter(self.say, "That isn’t something to do on the Mac." if said is None else said)
        threading.Thread(target=run, daemon=True).start()

    @objc.python_method
    def say(self, text):
        if not text: return
        self.turn += 1; mine = self.turn; self.line.setStringValue_(text); self.line.setEditable_(False); self.note.setStringValue_("Control+Option+R for another"); self.place(TALL + 24 * (len(text) // 50)); self.panel.orderFrontRegardless()
        AppHelper.callLater(3.5 + .055 * max(0, len(text) - 40), lambda: self.turn == mine and self.panel.orderOut_(None))

    def undo_(self, _): self.work(tricks.rewind)
    def story_(self, _): self.say("   ·   ".join(r["order"] for r in tricks.history(6)) or "Nothing yet.")
    def taught_(self, _): self.say(tricks.say("my routines"))
    def unwatch_(self, _): n = len(tricks.watches); tricks.watches.clear(); self.say(f"Stopped watching {n}." if n else "I’m not watching anything.")
    def practice_(self, item): engine.PRACTICE = not engine.PRACTICE; item.setState_(int(engine.PRACTICE)); self.say("Practice mode is on. I’ll show what I would do and press nothing." if engine.PRACTICE else "Practice mode is off.")
    def leave_(self, _): engine.close(); os._exit(0)


def run():
    global held, box
    held = open(os.path.join(tempfile.gettempdir(), "ripcord-box"), "w")
    try: fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: print("Ripcord is already running. Press Control+Option+R."); return 0
    if not engine.start(): print(engine.WHY); return 1
    app = AppKit.NSApplication.sharedApplication(); app.setActivationPolicy_(1); box = RipcordBox.alloc().init().build(); box.show_(None)
    print("Ripcord is running. Press Control+Option+R anywhere."); AppHelper.runEventLoop(installInterrupt=True)
    return 0
