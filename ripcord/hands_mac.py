"""The Mac helper, started by mac.py: reads a window's controls as text through macOS's accessibility interface (never a screenshot), presses them without the mouse,
and draws Ripcord's own cursor. One JSON line in, one out, the same as hands.ps1 on Windows. Needs Privacy & Security > Accessibility."""
import json, os, re, subprocess, sys, threading, time
import AppKit, Quartz
import ApplicationServices as AX

RISKY = re.compile(r"\b(send|submit|post|publish|delete|remove|erase|format|uninstall|buy|pay|order|checkout|purchase|subscribe|confirm|allow|approve|accept|agree|authori[sz]e|unlock|sign (in|out|up)|log ?(in|out)|transfer|donate|"
                   r"shut ?down|restart|reset|install|force quit|don[’']t save|move to (bin|trash)|empty)\b|add to (cart|basket)", re.I)
KINDS = {"AXButton": "Button", "AXMenuButton": "Button", "AXDisclosureTriangle": "Button", "AXLink": "Hyperlink", "AXTextField": "Edit", "AXTextArea": "Edit", "AXSearchField": "Edit", "AXComboBox": "ComboBox", "AXPopUpButton": "ComboBox",
         "AXCheckBox": "CheckBox", "AXSwitch": "CheckBox", "AXRadioButton": "RadioButton", "AXMenuItem": "MenuItem", "AXStaticText": "Text", "AXHeading": "Text", "AXImage": "Image", "AXRow": "ListItem", "AXCell": "ListItem", "AXSlider": "Slider", "AXWebArea": "Document"}
WANT = ("AXRole", "AXSubrole", "AXTitle", "AXDescription", "AXValue", "AXPlaceholderValue", "AXHelp", "AXPosition", "AXSize", "AXChildren", "AXVisibleRows")
CODES = {"enter": 36, "escape": 53, "tab": 48, "space": 49, "backspace": 51, "up": 126, "down": 125, "left": 123, "right": 124, "page up": 116, "page down": 121, "home": 115, "end": 119,
         "z": 6, "c": 8, "v": 9, "a": 0, "s": 1, "t": 17, "w": 13, "r": 15, "f": 3, "[": 33, "]": 30}
FLAGS = {"cmd": 1 << 20, "alt": 1 << 19, "ctrl": 1 << 18, "shift": 1 << 17}
CHROMIUM = re.compile(r"chrome|chromium|edge|brave|arc|vivaldi|opera", re.I)


def get(e, name):
    err, v = AX.AXUIElementCopyAttributeValue(e, name, None)
    return None if err else v


def many(e):
    err, v = AX.AXUIElementCopyMultipleAttributeValues(e, WANT, 0, None)
    return {} if err or v is None else {k: x for k, x in zip(WANT, v) if x is not None and not missing(x)}


def missing(x):  # an attribute the control does not have comes back as an error in its place
    try: return AX.AXValueGetType(x) == 5
    except Exception: return False


def pair(v, kind):
    try: ok, p = AX.AXValueGetValue(v, kind, None)
    except Exception: return None
    return tuple(p) if ok else None


def box_of(e, a=None):
    """x, y, wide, tall, from the top left of the main screen. None if it has none."""
    p, s = (a.get("AXPosition"), a.get("AXSize")) if a is not None else (get(e, "AXPosition"), get(e, "AXSize"))
    p, s = p is not None and pair(p, 1), s is not None and pair(s, 2)
    return (*p, *s) if p and s else None


def settable(e, name):
    err, ok = AX.AXUIElementIsAttributeSettable(e, name, None)
    return not err and bool(ok)


def words(v): return re.sub(r"\s+", " ", v).strip() if isinstance(v, str) else ""


simple = lambda s: re.sub(" +", " ", re.sub("[^a-z0-9 ]", " ", s.lower())).strip()
middle = lambda b: (b[0] + b[2] / 2, b[1] + b[3] / 2)


class Item:
    def __init__(self, e, kind, name, value, box, secret=False): self.e, self.kind, self.name, self.value, self.box, self.secret = e, kind, name, value, box, secret


wins, items, past = {}, [], []  # wins: number -> (window, its app); past: how to take back each thing done
win = field = made = None
woken = set()


# Windows ---------------------------------------------------------------------------------------------------------------
def number(e, app):
    for n, (w, _) in wins.items():
        if w == e: return n
    n = max(wins, default=100) + 1; wins[n] = (e, app); return n


def regular(): return [a for a in AppKit.NSWorkspace.sharedWorkspace().runningApplications() if a.activationPolicy() == 0 and a.processIdentifier() != os.getpid()]


def root(app):
    e = AX.AXUIElementCreateApplication(app.processIdentifier()); AX.AXUIElementSetMessagingTimeout(e, 1.0); return e


def about(n):
    e, app = wins[n]; url = app.bundleURL()
    return {"h": n, "title": words(get(e, "AXTitle")) or str(app.localizedName()), "proc": str(app.localizedName()).lower(), "path": str(url.path()) if url else "", "min": bool(get(e, "AXMinimized"))}


def top():
    """The window the user is in, or 0."""
    app = AppKit.NSWorkspace.sharedWorkspace().frontmostApplication()
    if app is None: return 0
    e = get(root(app), "AXFocusedWindow")
    if e is None: e = get(root(app), "AXMainWindow")
    return number(e, app) if e is not None else 0


def every():
    front, out = top(), []
    for app in regular():
        for e in get(root(app), "AXWindows") or []:
            if get(e, "AXSubrole") in ("AXStandardWindow", "AXDialog", None): out.append(about(number(e, app)))
    return sorted(out, key=lambda w: w["h"] != front)  # the one in front is first


def there(n): return n in wins and AX.AXUIElementCopyAttributeValue(wins[n][0], "AXRole", None)[0] == 0


def bring(n):
    e, app = wins[n]
    if get(e, "AXMinimized"): AX.AXUIElementSetAttributeValue(e, "AXMinimized", False)
    AX.AXUIElementPerformAction(e, "AXRaise"); AX.AXUIElementSetAttributeValue(e, "AXMain", True)
    app.activateWithOptions_(2); AX.AXUIElementSetAttributeValue(root(app), "AXFrontmost", True)
    for _ in range(20):
        if top() == n: return True
        time.sleep(.05)
    return False


# Reading ---------------------------------------------------------------------------------------------------------------
def wake(app):
    """Chrome and apps built on it only describe their pages once something asks them to."""
    pid = app.processIdentifier()
    if pid in woken: return
    woken.add(pid); r = root(app); AX.AXUIElementSetAttributeValue(r, "AXManualAccessibility", True)
    if CHROMIUM.search(str(app.localizedName())): AX.AXUIElementSetAttributeValue(r, "AXEnhancedUserInterface", True)
    time.sleep(.5)


def read(limit, n=None):
    global win, items
    if n: win = n
    if not there(win): items = []; raise KeyError("that window has gone")
    e, app = wins[win]; wake(app); area, items, end = box_of(e), [], time.time() + 4
    stack, seen = [e], 0
    while stack and len(items) < limit and seen < 6000 and time.time() < end:
        x = stack.pop(); seen += 1; a = many(x); role, box = a.get("AXRole"), box_of(x, a)
        if box and area and x is not e and box[2] > 0 and (box[0] >= area[0] + area[2] or box[1] >= area[1] + area[3] or box[0] + box[2] <= area[0] or box[1] + box[3] <= area[1]): continue  # scrolled out of sight
        kind = KINDS.get(role); secret = a.get("AXSubrole") == "AXSecureTextField"
        if a.get("AXSubrole") == "AXTabButton": kind = "TabItem"
        value = a.get("AXValue"); value = words(value) if isinstance(value, str) else ("on" if value else "off") if kind in ("CheckBox", "RadioButton") else ""
        name = words(a.get("AXTitle")) or words(a.get("AXDescription")) or words(a.get("AXPlaceholderValue")) or (words(a.get("AXHelp")) if kind == "Button" else "")
        if a.get("AXSubrole") in ("AXCloseButton", "AXMinimizeButton", "AXFullScreenButton", "AXZoomButton"): kind = None
        if kind == "Text" and not name: name, value = value, ""
        inside = list(a.get("AXVisibleRows") or a.get("AXChildren") or [])
        if kind == "ListItem" and not name: name = " ".join(label(x))[:80]
        if kind == "Hyperlink" and not name: name = " ".join(label(x))[:80]
        if kind and box and box[2] > 0 and box[3] > 0 and (name or kind in ("Edit", "ComboBox")): items.append(Item(x, kind, name[:80], "(password)" if secret else value[:120], box, secret))
        if kind not in ("Button", "Hyperlink", "ComboBox", "CheckBox", "RadioButton", "MenuItem"): stack.extend(reversed(inside))


def label(e, deep=4):
    """The words inside a control that has no name of its own."""
    out = []
    for c in list(get(e, "AXChildren") or [])[:12]:
        t = words(get(c, "AXValue")) or words(get(c, "AXTitle")) or words(get(c, "AXDescription"))
        if t: out.append(t)
        elif deep: out += label(c, deep - 1)
        if len(out) >= 4: break
    return out[:4]


def shown(): i = about(win); return {"title": i["title"], "proc": i["proc"], "items": [[x.kind, x.name, x.value] for x in items], "thin": False}


# Pressing --------------------------------------------------------------------------------------------------------------
def stop(name, kind, own=False):
    if own or kind in ("Edit", "Document") or (kind == "Text" and len(name) >= 25): return None
    if RISKY.search(name) or (win in wins and about(win)["proc"] == "app store" and name.lower() in ("get", "update")) or re.fullmatch(r"[£$€]\d.*", name): return {"risky": name}


def back(f):
    global made
    past.append(f); made = len(past) - 1


def actions(e):
    err, a = AX.AXUIElementCopyActionNames(e, None)
    return [] if err or a is None else list(a)


def act(e, name): return AX.AXUIElementPerformAction(e, name) in (0, -25204)  # -25204: it opened a menu or a dialog and has not answered yet


def push(e, kind, times):
    """The ways a control can be told it was pressed, with no mouse."""
    can = actions(e)
    if times > 1: return "AXOpen" in can and act(e, "AXOpen")
    if "AXPress" in can:
        was = get(e, "AXValue") if kind == "CheckBox" else None
        if not act(e, "AXPress"): return False
        if kind == "CheckBox":
            time.sleep(.1); now = get(e, "AXValue")
            back(lambda: "it has changed since" if get(e, "AXValue") != now else "" if now == was or act(e, "AXPress") else "it would not change back")
        return True
    return kind == "ListItem" and settable(e, "AXSelected") and AX.AXUIElementSetAttributeValue(e, "AXSelected", True) == 0


def press(i, times, right, own=False):
    global field
    it = items[i]
    if no := stop(it.name, it.kind, own): return no
    if it.secret: return {"risky": "the password box"}
    a = many(it.e)
    if not a: return {"error": "gone"}
    now = words(a.get("AXTitle")) or words(a.get("AXDescription"))
    if now and it.kind != "Text" and not now.startswith(it.name) and now != it.name:
        if no := stop(now, it.kind, own): return no
        return {"error": "changed"}
    box = box_of(it.e, a) or it.box; it.box = box; mark("click", ("Right-clicking " if right else "Clicking ") + it.name, middle(box)); time.sleep(.23)
    ok, field = {"found": it.name, "i": i}, None
    if it.kind in ("Edit", "ComboBox") and not right and times == 1 and settable(it.e, "AXValue"): field = it.e; return ok
    if right: return ok if "AXShowMenu" in actions(it.e) and act(it.e, "AXShowMenu") else {**ok, "need": True}
    if push(it.e, it.kind, times): return ok
    if it.kind in ("Text", "Image", "ListItem"):  # words on a button, or in a row
        e = it.e
        for _ in range(3):
            e = get(e, "AXParent")
            kind = KINDS.get(get(e, "AXRole")) if e is not None else None
            if e is None or get(e, "AXRole") in ("AXWindow", "AXWebArea"): break
            if "AXPress" not in actions(e): continue
            if no := stop(words(get(e, "AXTitle")) or words(get(e, "AXDescription")) or " ".join(label(e)), kind or "Button", own): return no
            if push(e, kind or "Button", times): return ok
    return {**ok, "need": True}


def real(i, times, right):
    """Borrows the user's cursor for an instant, then puts it back."""
    it = items[i]; to = middle(box_of(it.e) or it.box); err, e = AX.AXUIElementCopyElementAtPosition(AX.AXUIElementCreateSystemWide(), to[0], to[1], None)
    if err or e is None: return {"error": "covered"}
    if AX.AXUIElementGetPid(e, None)[1] != wins[win][1].processIdentifier(): return {"error": "covered"}
    if get(e, "AXSubrole") == "AXSecureTextField": return {"risky": "the password box"}
    if KINDS.get(get(e, "AXRole")) in ("Button", "Hyperlink") and (no := stop(words(get(e, "AXTitle")) or words(get(e, "AXDescription")), "Button")): return no
    was = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None)); down, up, button = (3, 4, 1) if right else (1, 2, 0)
    for t in range(1, times + 1):
        for kind in (down, up):
            ev = Quartz.CGEventCreateMouseEvent(None, kind, to, button); Quartz.CGEventSetIntegerValueField(ev, 1, t); Quartz.CGEventSetFlags(ev, 0); Quartz.CGEventPost(1, ev); time.sleep(.02)
    time.sleep(.03); Quartz.CGWarpMouseCursorPosition(was)
    return {"found": it.name}


# Typing ----------------------------------------------------------------------------------------------------------------
def long(e):
    """A note or document with something in it: added to, never replaced."""
    v = get(e, "AXValue"); return isinstance(v, str) and v != "" and (len(v) > 200 or "\n" in v or get(e, "AXRole") == "AXTextArea")


def fill(text):
    if field is None or not settable(field, "AXValue") or get(field, "AXSubrole") == "AXSecureTextField" or long(field): return {"set": False}
    e, old = field, get(field, "AXValue") or ""
    if not isinstance(old, str): return {"set": False}
    AX.AXUIElementSetAttributeValue(e, "AXFocused", True)
    if AX.AXUIElementSetAttributeValue(e, "AXValue", text): return {"set": False}
    for _ in range(12):
        time.sleep(.05)
        if get(e, "AXValue") == text:
            back(lambda: "it has changed since" if get(e, "AXValue") != text else "" if AX.AXUIElementSetAttributeValue(e, "AXValue", old) == 0 else "it would not change back"); return {"set": True}
    return {"set": False} if get(e, "AXValue") == old else {"set": False, "tried": True}


def focused_secret():
    e = get(AX.AXUIElementCreateSystemWide(), "AXFocusedUIElement"); return e is not None and get(e, "AXSubrole") == "AXSecureTextField"


def write(text):
    if focused_secret(): return {"risky": "the password box"}
    for i in range(0, len(text), 16):
        part = text[i:i + 16]
        for down in (True, False):
            ev = Quartz.CGEventCreateKeyboardEvent(None, 0, down); Quartz.CGEventSetFlags(ev, 0); Quartz.CGEventKeyboardSetUnicodeString(ev, len(part.encode("utf-16-le")) // 2, part); Quartz.CGEventPost(1, ev)
        time.sleep(.012)
    return {"set": True}


def tap(keys, n):
    code, flags = CODES[keys[-1]], sum(FLAGS[k] for k in keys[:-1])
    for _ in range(n):
        for down in (True, False): ev = Quartz.CGEventCreateKeyboardEvent(None, code, down); Quartz.CGEventSetFlags(ev, flags); Quartz.CGEventPost(1, ev); time.sleep(.01)
    return {"set": True}


def media(code):  # the play and next keys at the top of a Mac's keyboard
    for state in (0xA, 0xB):
        e = AppKit.NSEvent.otherEventWithType_location_modifierFlags_timestamp_windowNumber_context_subtype_data1_data2_(14, (0, 0), state << 8, 0, 0, None, 8, (code << 16) | (state << 8), -1); Quartz.CGEventPost(0, e.CGEvent())
    return {"set": True}


def scroll(lines, n):
    ev = Quartz.CGEventCreateScrollWheelEvent(None, 1, 1, lines); e, app = wins[n]; b = box_of(e)
    if b: Quartz.CGEventSetLocation(ev, middle(b))
    Quartz.CGEventPostToPid(app.processIdentifier(), ev); return {"set": True}


# One request at a time -------------------------------------------------------------------------------------------------
def answer(m):
    global field, made
    op, h = m["op"], m.get("h")
    if op == "windows": return {"windows": every(), "front": top()}
    if op == "front": return {"front": top()}
    if op == "is": return {"set": there(h)}
    if op == "about": return about(h) if h in wins else {"error": "gone"}
    if op == "bring": return {"set": there(h) and bring(h)}
    if op == "show": return {"set": AX.AXUIElementSetAttributeValue(wins[h][0], "AXMinimized", False) == 0}
    if op == "shut": b = get(wins[h][0], "AXCloseButton"); return {"set": b is not None and act(b, "AXPress")}
    if op == "rect": return {"box": box_of(wins[h][0])}
    if op == "place":
        for name, kind, v in (("AXPosition", 1, m["box"][:2]), ("AXSize", 2, m["box"][2:])): AX.AXUIElementSetAttributeValue(wins[h][0], name, AX.AXValueCreate(kind, tuple(v)))
        return {"set": True}
    if op == "screen": f = AppKit.NSScreen.screens()[0]; v, t = f.visibleFrame(), f.frame(); return {"box": [v.origin.x, t.size.height - v.origin.y - v.size.height, v.size.width, v.size.height]}
    if op == "list": read(1500 if m.get("all") else 260, h); return shown()
    if op == "eyes": return {"error": "not on a Mac yet"}
    if op == "made": n, made = made, None; return {"undo": -1 if n is None else n}
    if op == "undo": return {"why": past[m["i"]]()}
    if op == "point": mark("click", m["text"], middle(items[m["i"]].box)); return {"set": True}
    if op == "press": return press(m["i"], m["times"], m["right"], bool(m.get("own")))
    if op == "real": return real(m["i"], m["times"], m["right"])
    if op == "fill": return fill(m["text"])
    if op == "focus":
        if field is not None: AX.AXUIElementSetAttributeValue(field, "AXFocused", True)
        return {"set": field is not None, "swap": field is not None and not long(field)}
    if op == "forget": field = None; return {"set": True}
    if op == "scroll": return scroll(m.get("lines") or (8 if m["up"] else -8), h or win)
    if op == "write": return write(m["text"])
    if op == "tap": return tap(m["keys"], m.get("n", 1))
    if op == "media": return media(m["code"])
    if op == "mark":
        at = (m["x"], m["y"]) if "x" in m else None
        if not at and h in wins and Ghost.state == "off" and (b := box_of(wins[h][0])): at = middle(b)
        mark(m["state"], m.get("text", ""), at); return {"set": True}
    if op == "click":
        read(2000, h); want, best, score = simple(m["text"]), None, 0
        for i, it in enumerate(items):
            t = simple(it.name); s = 6 if t == want else 4 if t.startswith(want + " ") else 2 if f" {want} " in f" {t} " else 0
            s += bool(s and it.kind != "Text")
            if s > score: best, score = i, s
        return {"found": ""} if best is None else press(best, 1, False)
    return {"error": "unknown"}


def serve(lines=sys.stdin, out=sys.stdout):
    for line in lines:
        i = "0"
        try: m = json.loads(line); i = m["id"]; r = answer(m)
        except Exception as e: r = {"error": f"{type(e).__name__}: {e}"}
        out.write(f"{i} {json.dumps(r)}\n"); out.flush()


# The cursor ------------------------------------------------------------------------------------------------------------
class Ghost: state, text, to, since = "off", "", None, 0


def mark(state, text="", at=None):
    if state != Ghost.state: Ghost.since = time.time()
    Ghost.state, Ghost.text = state, text
    if at: Ghost.to = at


COLOURS = {"wait": (1, .75, .2), "done": (.27, .78, .47), "stop": (.94, .24, .24)}
WIDE, TALL, DOT, PAD = 330, 130, 76, 28


def draw():
    """A window on top of everything that clicks pass straight through, with the glass cursor and a label in it."""
    import math, objc
    from pathlib import Path
    from PyObjCTools import AppHelper
    here = Path(__file__).parent; glass, halo = (AppKit.NSImage.alloc().initWithContentsOfFile_(str(here / f"{n}.png")) for n in ("cursor", "glow"))
    at = {"x": 0., "y": 0., "alpha": 0., "up": False}
    def tint(c):
        i = AppKit.NSImage.alloc().initWithSize_((DOT, DOT)); i.lockFocus(); whole = AppKit.NSMakeRect(0, 0, DOT, DOT)
        halo.drawInRect_fromRect_operation_fraction_(whole, AppKit.NSZeroRect, 2, 1); AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(*c, 1).set(); AppKit.NSRectFillUsingOperation(whole, 3); i.unlockFocus(); return i
    glows = {k: tint(c) for k, c in {**COLOURS, "": (1, .48, .16)}.items()}

    class RipcordCursor(AppKit.NSView):
        def drawRect_(self, _):
            s, now = Ghost.state, time.time(); beat = .62 + .38 * math.sin(now * 5) if s == "think" else .65 + .35 * math.sin(now * 3) if s == "wait" else 1
            spot = AppKit.NSMakeRect(PAD - 11, TALL - PAD - DOT + 10, DOT, DOT)
            glows.get(s, glows[""]).drawInRect_fromRect_operation_fraction_(spot, AppKit.NSZeroRect, 2, beat); glass.drawInRect_fromRect_operation_fraction_(spot, AppKit.NSZeroRect, 2, 1)
            t = Ghost.text if len(Ghost.text) <= 28 else Ghost.text[:27] + "…"
            if not t: return
            ink = {AppKit.NSFontAttributeName: AppKit.NSFont.systemFontOfSize_weight_(12, .3), AppKit.NSForegroundColorAttributeName: AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(.24, .22, .16, 1)}
            text = AppKit.NSString.stringWithString_(t); z = text.sizeWithAttributes_(ink); pill = AppKit.NSMakeRect(PAD + 40, TALL - PAD - 71, z.width + 18, 23)
            p = AppKit.NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(pill, 11.5, 11.5); AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(.98, .976, .96, .96).set(); p.fill()
            AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(*COLOURS.get(s, (.85, .47, .34)), .7).set(); p.stroke(); text.drawAtPoint_withAttributes_((PAD + 49, TALL - PAD - 67), ink)

    app = AppKit.NSApplication.sharedApplication(); app.setActivationPolicy_(1)
    w = AppKit.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(AppKit.NSMakeRect(-2000, -2000, WIDE, TALL), 0, 2, False)
    w.setOpaque_(False); w.setBackgroundColor_(AppKit.NSColor.clearColor()); w.setIgnoresMouseEvents_(True); w.setHasShadow_(False); w.setLevel_(1000); w.setCollectionBehavior_(1 | 16 | 256); w.setSharingType_(0)
    view = RipcordCursor.alloc().initWithFrame_(AppKit.NSMakeRect(0, 0, WIDE, TALL)); w.setContentView_(view)

    def frame():
        age = time.time() - Ghost.since
        if (Ghost.state == "done" and age > 1.3) or (Ghost.state == "stop" and age > 1.8): Ghost.state = "off"
        at["alpha"] += ((Ghost.state != "off") - at["alpha"]) * .2
        if Ghost.state == "off" and at["alpha"] < .03:
            if at["up"]: at["up"] = False; w.orderOut_(None)
            return AppHelper.callLater(.05, frame)
        high = AppKit.NSScreen.screens()[0].frame().size.height
        if Ghost.to is None: m = AppKit.NSEvent.mouseLocation(); Ghost.to = (m.x + 60, high - m.y)
        if not at["up"]: at["x"], at["y"] = Ghost.to; at["up"] = True; w.orderFrontRegardless()
        at["x"] += (Ghost.to[0] - at["x"]) * .24; at["y"] += (Ghost.to[1] - at["y"]) * .24
        w.setAlphaValue_(min(1, at["alpha"])); w.setFrameOrigin_((at["x"] - PAD, high - at["y"] - TALL + PAD)); view.setNeedsDisplay_(True); AppHelper.callLater(1 / 60, frame)
    def begin():
        try: serve()
        finally: AppHelper.callAfter(AppHelper.stopEventLoop)
    frame(); threading.Thread(target=begin, daemon=True).start(); AppHelper.runEventLoop(installInterrupt=False)


def main():
    ok = bool(AX.AXIsProcessTrustedWithOptions({AX.kAXTrustedCheckOptionPrompt: True}))  # macOS shows its own question if it is not allowed yet
    print(json.dumps({"ready": True, "trusted": ok}), flush=True)
    if ok: draw()


if __name__ == "__main__": main()
