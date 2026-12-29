"""The box: press Ctrl+Alt+R anywhere (or the next free key in KEYS) and talk. It goes when you stop talking. Typing instead closes the microphone.
It starts opening the app you name while you are still speaking. ears.py does the listening, on this PC."""
import atexit, ctypes, ctypes.wintypes as w, json, os, queue, subprocess, sys, threading, tkinter as tk
from pathlib import Path
from . import engine, tricks, voice

CREAM, INK, SOFT, CLAY = "#FAF9F5", "#3D3929", "#87836F", "#D97757"
KEYS = {"Ctrl+Alt+R": (3, 82), "Ctrl+Alt+J": (3, 74), "Ctrl+Shift+F9": (6, 120)}



class Ears:
    """The listener, kept ready with the microphone closed."""
    def __init__(self, todo):
        self.todo, self.p = todo, subprocess.Popen([sys.executable, "-m", "ripcord.ears"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                                   stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", bufsize=1, creationflags=subprocess.CREATE_NO_WINDOW)
        atexit.register(self.p.kill); threading.Thread(target=self.read, daemon=True).start()
    def read(self):
        for l in self.p.stdout:
            what, _, text = l.strip().partition(" ")
            if what in ("open", "level", "part", "done", "none"): self.todo.put((what, text))
        self.todo.put(("none", "Listening stopped working. You can still type."))
    def tell(self, x):
        try: self.p.stdin.write(x + "\n"); return True
        except OSError: return False


def run():
    if not ctypes.windll.kernel32.CreateMutexW(None, False, "RipcordBox") or ctypes.windll.kernel32.GetLastError() == 183: return 0  # already running
    ctypes.windll.user32.SetProcessDPIAware()
    threading.Thread(target=engine.start, daemon=True).start()
    todo, was, hiding, key = queue.Queue(), [None], [None], [""]
    ears, talk = Ears(todo), {"on": False, "begun": False, "also": None, "busy": False}  # also: None when typed, otherwise what else it might have been
    top = tk.Tk(); top.withdraw(); top.title("Ripcord"); top.overrideredirect(True); top.attributes("-topmost", True); top.configure(bg=CLAY)
    k = top.winfo_fpixels("1i") / 96; px = lambda n: int(n * k)
    try: top.iconbitmap(default=str(Path(__file__).with_name("ripcord.ico")))
    except tk.TclError: pass
    body = tk.Frame(top, bg=CREAM); body.pack(padx=px(1.5), pady=px(1.5), fill="both", expand=True)
    pic = tk.PhotoImage(file=str(Path(__file__).with_name("cursor.png"))).subsample(max(1, round(192 / (52 * k))))
    tk.Label(body, image=pic, bg=CREAM).pack(side="left", padx=(px(12), px(4)))
    mic = tk.Button(body, text="\uE720", font=("Segoe MDL2 Assets", 14), bg=CREAM, fg=CLAY, activebackground=CREAM, bd=0, cursor="hand2"); mic.pack(side="right", padx=px(16))
    bars = tk.Canvas(body, width=px(38), height=px(34), bg=CREAM, highlightthickness=0, cursor="hand2"); loud = [0] * 5  # moves with your voice while it listens
    mid = tk.Frame(body, bg=CREAM); mid.pack(side="left", fill="both", expand=True, pady=px(11))
    line = tk.Entry(mid, font=("Georgia", 16), bg=CREAM, fg=INK, insertbackground=CLAY, bd=0, highlightthickness=0); line.pack(fill="x")
    note = tk.Label(mid, font=("Segoe UI", 9), bg=CREAM, fg=SOFT, anchor="w"); note.pack(fill="x", pady=(px(3), 0))
    more = tk.Label(mid, font=("Georgia", 13), bg=CREAM, fg=INK, anchor="w", justify="left", wraplength=px(480))  # an answer too long for one line
    HINT = "Enter to go   ·   hold Esc to stop   ·   right-click for more"

    def place(low=False):  # low: out of the way while it works and answers
        wide, tall = px(620), max(px(82), more.winfo_reqheight() + px(52)) if more.winfo_ismapped() else px(82); top.geometry(f"{wide}x{tall}+{(top.winfo_screenwidth() - wide) // 2}+{top.winfo_screenheight() - tall - px(76) if low else int(top.winfo_screenheight() * .24)}")

    def show(listening=True):
        if hiding[0]: top.after_cancel(hiding[0]); hiding[0] = None
        voice.hush(); talk["busy"] = False; h = engine.u.GetForegroundWindow()
        if h != top.winfo_id(): was[0] = h
        more.pack_forget(); line.pack(fill="x", before=note); line.config(state="normal"); line.delete(0, "end"); talk.update(also=None); note.config(text=(f"{key[0]} anywhere, then talk   ·   Esc stops   ·   right-click for more" if key[0] else HINT)); place(); top.deiconify(); top.update()
        engine.front(ctypes.windll.user32.GetAncestor(top.winfo_id(), 2)); line.focus_force()
        if listening: listen()

    def hide(*_):
        quiet(); voice.hush(); top.withdraw()

    def quiet():
        if talk["on"]: ears.tell("stop")
        talk["on"] = False; bars.pack_forget(); mic.pack(side="right", padx=px(16), before=mid)

    def typed(e):  # typing takes over from talking
        if talk["on"] and e.char and e.char.isprintable(): quiet(); line.delete(0, "end"); note.config(text=HINT)

    def go(*_):
        if hiding[0] or talk["busy"]: return  # what is in the box is an answer, or already being done
        x, also = line.get().strip(), talk["also"]
        if not x: return hide()
        quiet(); talk["busy"] = True; line.config(state="readonly", readonlybackground=CREAM); note.config(text="On it..."); place(True); top.update()  # it stays, and shows each step
        if was[0] and not talk["begun"]: engine.front(was[0])  # so "scroll down" means the window you were in
        def work():
            slow = threading.Timer(1.6, lambda: talk["busy"] and voice.say("On it.")); slow.start()
            said = engine.say(x, also=also) if engine.start() else "The helper did not start."
            slow.cancel(); todo.put(("said", "That isn’t something to do on the PC." if said is None else said))
        threading.Thread(target=work, daemon=True).start()

    def say(text):
        talk["busy"] = False
        if not text: return hide()
        if hiding[0]: top.after_cancel(hiding[0]); hiding[0] = None
        line.config(state="normal"); line.delete(0, "end"); line.insert(0, text); line.config(state="readonly", readonlybackground=CREAM)
        if len(text) > 58: line.pack_forget(); more.config(text=text); more.pack(fill="x", before=note); top.update_idletasks()
        else: more.pack_forget(); line.pack(fill="x", before=note)
        note.config(text=(f"{key[0]} for another   ·   " if key[0] else "") + "click to close")
        place(True); ctypes.windll.user32.ShowWindow(ctypes.windll.user32.GetAncestor(top.winfo_id(), 2), 4); top.deiconify(); hiding[0] = top.after(25000 + 60 * len(text), leave)
        voice.say(text, (lambda: todo.put(("reply", ""))) if text.rstrip().endswith("?") else None)  # it asked something: listen for the answer

    def leave():  # not while the mouse is on it
        x, y = top.winfo_pointerxy(); inside = top.winfo_x() <= x <= top.winfo_x() + top.winfo_width() and top.winfo_y() <= y <= top.winfo_y() + top.winfo_height()
        hiding[0] = top.after(3000, leave) if inside else None
        if not inside: hide()

    def listen():
        if talk["on"]: return ears.tell("end")  # pressed again while talking: that is all, go
        talk.update(on=True, begun=False, also=None); line.config(state="normal"); line.delete(0, "end"); note.config(text="One moment...")
        if engine.READY.is_set(): ears.tell("hints " + engine.names())
        if not ears.tell("go"): quiet(); note.config(text="Listening isn’t working. You can still type.")

    def draw(level):
        loud.append(level); del loud[0]; bars.delete("all")
        for i, v in enumerate(loud): t = px(3 + v * .13); bars.create_line(px(5 + i * 7), px(17) - t, px(5 + i * 7), px(17) + t, width=px(4), fill=CLAY, capstyle="round")

    def heard(what, text):
        if not talk["on"]: return
        if what == "open": mic.pack_forget(); bars.pack(side="right", padx=px(12), before=mid); draw(0); note.config(text=("Practice mode   ·   " if engine.PRACTICE else "") + "Listening. Just talk, or type instead"); return
        if what == "level": return draw(int(text))
        if what == "part":
            line.delete(0, "end"); line.insert(0, text); line.xview_moveto(1)
            if not talk["begun"] and engine.READY.is_set() and (act := engine.head_start(text)): talk["begun"] = True; threading.Thread(target=act, daemon=True).start()
            return
        talk["on"] = False; quiet()
        if what == "done": d = json.loads(text); talk["also"] = d["also"]; line.delete(0, "end"); line.insert(0, d["text"]); go()
        else: line.delete(0, "end"); note.config(text=text + (f"   ·   {key[0]} to try again, or type" if key[0] else ""))

    def keys():
        u = ctypes.windll.user32
        key[0] = next((n for n, (mod, k) in KEYS.items() if u.RegisterHotKey(None, 1, 0x4000 | mod, k)), "")
        todo.put(("hello", ""))
        m = w.MSG()
        while u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            if m.message == 0x312: todo.put(("show", ""))

    def tick():
        while not todo.empty():
            what, text = todo.get()
            if what == "show": listen() if top.state() == "normal" and not hiding[0] and not talk["busy"] else show()
            elif what == "hello": show(False)
            elif what == "step":
                if talk["busy"]: note.config(text=text + "   ·   hold Esc to stop")
            elif what == "reply":
                if hiding[0] and top.state() == "normal": show()
            elif what == "said": say(text)
            else: heard(what, text)
        top.after(40, tick)

    mic.config(command=lambda: todo.put(("show", ""))); bars.bind("<Button-1>", lambda e: listen()); line.bind("<Return>", lambda e: ears.tell("end") if talk["on"] else go()); line.bind("<Key>", typed, "+"); top.bind("<Escape>", hide)
    menu = tk.Menu(top, tearoff=0); practice = tk.BooleanVar(value=engine.PRACTICE)
    def toggle(): engine.PRACTICE = practice.get(); note.config(text="Practice mode: it shows what it would do and presses nothing." if engine.PRACTICE else HINT)
    engine.TELL = lambda text: todo.put(("step", text))
    aloud = tk.BooleanVar(value=voice.settings().get("speak", True))
    def click(e):
        if hiding[0]: hide()
    for x in (body, mid, line, note, more): x.bind("<Button-1>", click, "+")
    tricks.NOTIFY = lambda text: todo.put(("said", text))
    def undo(): hide(); threading.Thread(target=lambda: todo.put(("said", tricks.rewind())), daemon=True).start()
    def story():
        hide(); win = tk.Toplevel(top, bg=CREAM); win.title("What Ripcord did"); win.geometry(f"{px(560)}x{px(460)}")
        t = tk.Text(win, font=("Segoe UI", 10), bg=CREAM, fg=INK, bd=0, padx=px(20), pady=px(16), wrap="word", spacing1=px(3)); t.pack(fill="both", expand=True)
        t.tag_config("o", font=("Georgia", 13), spacing1=px(12)); t.tag_config("w", foreground=SOFT)
        for r in reversed(tricks.history(60)): t.insert("end", r["order"] + "\n", "o"); t.insert("end", r["when"] + "\n", "w"); t.insert("end", "\n".join("  " + a for a in r["steps"]) + "\n")
        if not t.get("1.0", "end").strip(): t.insert("end", "Nothing yet.")
        t.config(state="disabled")
    def routines(): say(tricks.say("my routines"))
    def stop_watching(): n = len(tricks.watches); tricks.watches.clear(); say(f"Stopped watching {n}." if n else "I’m not watching anything.")
    menu.add_command(label="Undo the last order", command=undo); menu.add_command(label="What it did", command=story); menu.add_command(label="My routines", command=routines); menu.add_command(label="Stop watching", command=stop_watching); menu.add_separator()
    menu.add_checkbutton(label="Speak answers", variable=aloud, command=lambda: (voice.settings(speak=aloud.get()), voice.hush())); menu.add_checkbutton(label="Practice mode", variable=practice, command=toggle); menu.add_command(label="Microphone settings", command=lambda: os.startfile("ms-settings:sound")); menu.add_command(label="Quit Ripcord", command=top.destroy); top.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))
    threading.Thread(target=keys, daemon=True).start(); tick(); top.mainloop()
    return 0
