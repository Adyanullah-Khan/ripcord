"""The box: press Ctrl+Alt+R anywhere (or the next free key in KEYS), then type, or press the microphone to speak (Windows' own voice typing)."""
import ctypes, ctypes.wintypes as w, queue, threading, tkinter as tk
from pathlib import Path
from . import engine

CREAM, INK, SOFT, CLAY = "#FAF9F5", "#3D3929", "#87836F", "#D97757"
KEYS = {"Ctrl+Alt+R": (3, 82), "Ctrl+Alt+J": (3, 74), "Ctrl+Shift+F9": (6, 120)}


def run():
    if not ctypes.windll.kernel32.CreateMutexW(None, False, "RipcordBox") or ctypes.windll.kernel32.GetLastError() == 183: return 0  # already running
    ctypes.windll.user32.SetProcessDPIAware()
    threading.Thread(target=engine.start, daemon=True).start()
    todo, was, hiding, key = queue.Queue(), [None], [None], [""]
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
    HINT = "Enter to go   ·   hold Esc to stop   ·   right-click to quit"  # the key that brings the box back is added once it is known

    def place():
        wide, tall = px(620), px(82); top.geometry(f"{wide}x{tall}+{(top.winfo_screenwidth() - wide) // 2}+{int(top.winfo_screenheight() * .24)}")

    def show():
        if hiding[0]: top.after_cancel(hiding[0]); hiding[0] = None
        h = engine.u.GetForegroundWindow()
        if h != top.winfo_id(): was[0] = h
        line.config(state="normal"); line.delete(0, "end"); note.config(text=(key[0] + " brings this back   ·   " if key[0] else "") + HINT); place(); top.deiconify(); top.update()
        engine.front(ctypes.windll.user32.GetAncestor(top.winfo_id(), 2)); line.focus_force()

    def hide(*_): top.withdraw()

    def go(*_):
        x = line.get().strip()
        if not x: return hide()
        hide(); top.update()
        if was[0]: engine.front(was[0])  # so "scroll down" means the window you were in
        def work():
            said = engine.say(x) if engine.start() else "The helper did not start."
            todo.put(("said", "That isn’t something to do on the PC." if said is None else said))
        threading.Thread(target=work, daemon=True).start()

    def say(text):
        if not text: return
        line.config(state="normal"); line.delete(0, "end"); line.insert(0, text); line.config(state="readonly", readonlybackground=CREAM); note.config(text=f"{key[0]} for another" if key[0] else "")
        place(); ctypes.windll.user32.ShowWindow(ctypes.windll.user32.GetAncestor(top.winfo_id(), 2), 4); top.deiconify(); hiding[0] = top.after(3500, hide)

    def listen(): line.focus_force(); top.update(); engine.tap([91, 72])  # Win+H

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
            show() if what == "show" else say(text)
        top.after(40, tick)

    mic.config(command=listen); line.bind("<Return>", go); top.bind("<Escape>", hide)
    menu = tk.Menu(top, tearoff=0); menu.add_command(label="Quit Ripcord", command=top.destroy); top.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))
    threading.Thread(target=keys, daemon=True).start(); tick(); top.mainloop()
    return 0
