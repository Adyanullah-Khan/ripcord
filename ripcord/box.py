"""The box: press Ctrl+Alt+R anywhere (or the next free key in KEYS), then type, or press it again (or the microphone) and talk.
It goes when you stop talking, and starts opening the app you name while you are still speaking. ears.ps1 does the listening."""
import atexit, ctypes, ctypes.wintypes as w, os, queue, subprocess, threading, time, tkinter as tk
from pathlib import Path
from . import engine, tricks

CREAM, INK, SOFT, CLAY = "#FAF9F5", "#3D3929", "#87836F", "#D97757"
KEYS = {"Ctrl+Alt+R": (3, 82), "Ctrl+Alt+J": (3, 74), "Ctrl+Shift+F9": (6, 120)}



class Ears:
    """The listener, kept ready with the microphone closed."""
    def __init__(self, todo):
        self.todo, self.p = todo, subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(Path(__file__).with_name("ears.ps1"))], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                                   stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", bufsize=1, creationflags=subprocess.CREATE_NO_WINDOW)
        atexit.register(self.p.kill); threading.Thread(target=self.read, daemon=True).start()
    def read(self):
        for l in self.p.stdout:
            what, _, text = l.strip().partition(" ")
            if what in ("open", "part", "done", "none"): self.todo.put((what, text))
    def tell(self, x):
        try: self.p.stdin.write(x + "\n"); return True
        except OSError: return False


def run():
    if not ctypes.windll.kernel32.CreateMutexW(None, False, "RipcordBox") or ctypes.windll.kernel32.GetLastError() == 183: return 0  # already running
    ctypes.windll.user32.SetProcessDPIAware()
    threading.Thread(target=engine.start, daemon=True).start()
    todo, was, hiding, key = queue.Queue(), [None], [None], [""]
    ears, talk = Ears(todo), {"on": False, "begun": False, "typing": False, "text": "", "at": 0.}  # typing: Windows' voice typing is filling the box instead
    top = tk.Tk(); top.withdraw(); top.title("Ripcord"); top.overrideredirect(True); top.attributes("-topmost", True); top.configure(bg=CLAY)
    k = top.winfo_fpixels("1i") / 96; px = lambda n: int(n * k)
    try: top.iconbitmap(default=str(Path(__file__).with_name("ripcord.ico")))
    except tk.TclError: pass
    body = tk.Frame(top, bg=CREAM); body.pack(padx=px(1.5), pady=px(1.5), fill="both", expand=True)
    pic = tk.PhotoImage(file=str(Path(__file__).with_name("cursor.png"))).subsample(max(1, round(192 / (52 * k))))
    tk.Label(body, image=pic, bg=CREAM).pack(side="left", padx=(px(12), px(4)))
    mic = tk.Button(body, text="\uE720", font=("Segoe MDL2 Assets", 14), bg=CREAM, fg=CLAY, activebackground=CREAM, bd=0, cursor="hand2"); mic.pack(side="right", padx=px(16))
    mid = tk.Frame(body, bg=CREAM); mid.pack(side="left", fill="both", expand=True, pady=px(11))
    line = tk.Entry(mid, font=("Georgia", 16), bg=CREAM, fg=INK, insertbackground=CLAY, bd=0, highlightthickness=0); line.pack(fill="x")
    note = tk.Label(mid, font=("Segoe UI", 9), bg=CREAM, fg=SOFT, anchor="w"); note.pack(fill="x", pady=(px(3), 0))
    more = tk.Label(mid, font=("Georgia", 13), bg=CREAM, fg=INK, anchor="w", justify="left", wraplength=px(480))  # an answer too long for one line
    HINT = "Enter to go   ·   hold Esc to stop   ·   right-click to quit"  # the key that brings the box back is added once it is known

    def place():
        wide, tall = px(620), max(px(82), more.winfo_reqheight() + px(52)) if more.winfo_ismapped() else px(82); top.geometry(f"{wide}x{tall}+{(top.winfo_screenwidth() - wide) // 2}+{int(top.winfo_screenheight() * .24)}")

    def show():
        if hiding[0]: top.after_cancel(hiding[0]); hiding[0] = None
        h = engine.u.GetForegroundWindow()
        if h != top.winfo_id(): was[0] = h
        more.pack_forget(); line.pack(fill="x", before=note); talk.update(on=False, begun=False, typing=False); line.config(state="normal"); line.delete(0, "end"); note.config(text=("Practice mode   ·   " if engine.PRACTICE else "") + (key[0] + " again to talk   ·   " if key[0] else "") + HINT); place(); top.deiconify(); top.update()
        engine.front(ctypes.windll.user32.GetAncestor(top.winfo_id(), 2)); line.focus_force()

    def hide(*_):
        if talk["on"]: ears.tell("stop")
        talk.update(on=False, typing=False); mic.config(fg=CLAY, bg=CREAM); top.withdraw()

    def go(*_):
        x = line.get().strip()
        if not x: return hide()
        hide(); top.update()
        if was[0] and not talk["begun"]: engine.front(was[0])  # so "scroll down" means the window you were in
        def work():
            said = engine.say(x) if engine.start() else "The helper did not start."
            todo.put(("said", "That isn’t something to do on the PC." if said is None else said))
        threading.Thread(target=work, daemon=True).start()

    def say(text):
        if not text: return
        if hiding[0]: top.after_cancel(hiding[0]); hiding[0] = None
        line.config(state="normal"); line.delete(0, "end"); line.insert(0, text); line.config(state="readonly", readonlybackground=CREAM)
        if len(text) > 58: line.pack_forget(); more.config(text=text); more.pack(fill="x", before=note); top.update_idletasks()
        else: more.pack_forget(); line.pack(fill="x", before=note)
        note.config(text=f"{key[0]} for another" if key[0] else "")
        place(); ctypes.windll.user32.ShowWindow(ctypes.windll.user32.GetAncestor(top.winfo_id(), 2), 4); top.deiconify(); hiding[0] = top.after(3500 + 55 * max(0, len(text) - 40), hide)

    def listen():
        if talk["on"]: return
        talk.update(on=True, begun=False, typing=False); line.config(state="normal"); line.delete(0, "end"); note.config(text="One moment...")
        if not ears.tell("go"): voice_typing("")

    def voice_typing(why):  # Win+H puts words in the box; tick() sends them once they stop coming
        talk.update(on=False, typing=True, text="", at=time.time()); note.config(text=why or "Talk now. It goes when you stop."); line.focus_force(); top.update(); engine.tap([91, 72])

    def heard(what, text):
        if not talk["on"]: return
        if what == "open": mic.config(fg=CREAM, bg=CLAY); note.config(text="Talk now. It goes when you stop."); return
        if what == "part":
            line.delete(0, "end"); line.insert(0, text)
            if not talk["begun"] and engine.READY.is_set() and (act := engine.head_start(text)): talk["begun"] = True; threading.Thread(target=act, daemon=True).start()
            return
        talk["on"] = False; mic.config(fg=CLAY, bg=CREAM)
        if what == "done": line.delete(0, "end"); line.insert(0, text); go()
        elif text == "setting": voice_typing("Talk now. For a faster start, turn on Online speech recognition: right-click here.")
        else: note.config(text=text)

    def keys():
        u = ctypes.windll.user32
        key[0] = next((n for n, (mod, k) in KEYS.items() if u.RegisterHotKey(None, 1, 0x4000 | mod, k)), "")
        todo.put(("show", ""))
        m = w.MSG()
        while u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            if m.message == 0x312: todo.put(("show", ""))

    def tick():
        while not todo.empty():
            what, text = todo.get()
            if what == "show": listen() if top.state() == "normal" and not hiding[0] else show()
            elif what == "said": say(text)
            else: heard(what, text)
        if talk["typing"]:
            now = line.get()
            if now != talk["text"]: talk.update(text=now, at=time.time())
            elif now.strip() and time.time() - talk["at"] > 1.3: talk["typing"] = False; engine.tap([91, 72]); go()
        top.after(40, tick)

    mic.config(command=listen); line.bind("<Return>", go); top.bind("<Escape>", hide)
    menu = tk.Menu(top, tearoff=0); practice = tk.BooleanVar(value=engine.PRACTICE)
    def toggle(): engine.PRACTICE = practice.get(); note.config(text="Practice mode: it shows what it would do and presses nothing." if engine.PRACTICE else HINT)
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
    menu.add_checkbutton(label="Practice mode", variable=practice, command=toggle); menu.add_command(label="Speech setting", command=lambda: os.startfile("ms-settings:privacy-speech")); menu.add_command(label="Quit Ripcord", command=top.destroy); top.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))
    threading.Thread(target=keys, daemon=True).start(); tick(); top.mainloop()
    return 0
