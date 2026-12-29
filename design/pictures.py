"""Makes every picture in the README: pages drawn by Chrome, with the real glass cursor put on top. Needs Chrome, Pillow, numpy and ffmpeg. Run: python pictures.py"""
import os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
from glass import draw
HERE, OUT = Path(__file__).parent, Path(__file__).parent.parent / "assets"
CHROME = os.environ.get("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
CSS = """<meta charset=utf-8><style>*{box-sizing:border-box;margin:0}body{font:17px/1.45 'Segoe UI',sans-serif;color:#3D3929;overflow:hidden}h1,h2,.s{font-family:Georgia,serif;font-weight:400;letter-spacing:-.02em;color:#1F1E1D}
.page{background:radial-gradient(900px 500px at 100% 0,#F3D9C8,transparent),radial-gradient(800px 500px at 0 110%,#EBCDB9,transparent),#FAF9F5;padding:64px 72px}h2{font-size:52px}.sub{color:#73705F;font-size:21px;margin:8px 0 40px}
.card{background:#fff;border:1px solid #E8E4D8;border-radius:18px;box-shadow:0 10px 30px #6b4a2a14}.pill{background:#FAF9F5;border:1.5px solid #E9A98A;border-radius:99px;padding:6px 16px;font-weight:600;font-size:16px;display:inline-block}
.win{background:#fff;border-radius:14px;border:1px solid #E3DECF;box-shadow:0 24px 60px #6b4a2a33;overflow:hidden}.bar{height:44px;background:#F3F0E7;display:flex;align-items:center;padding:0 18px;color:#87836F;font-size:15px;justify-content:space-between}.bar i{font-style:normal;letter-spacing:12px}
b{color:#1F1E1D}.clay{color:#C15F3C}code{font:16px Consolas,monospace}</style>"""


def shot(html, w, h, scale=1):
    d = Path(tempfile.mkdtemp())
    (d / "p.html").write_text(CSS + html, encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", f"--user-data-dir={d / 'u'}", "--hide-scrollbars", "--allow-file-access-from-files", "--default-background-color=00000000", f"--force-device-scale-factor={scale}",
                    f"--window-size={w},{h}", f"--screenshot={d / 'p.png'}", (d / "p.html").as_uri()], capture_output=True, timeout=60)
    im = Image.open(d / "p.png").convert("RGBA"); im.load(); shutil.rmtree(d, ignore_errors=True)
    return im


LIB = ["Moss & Lantern", "Paper Boats", "Orbit Garden", "Night Ferry", "Tiny Harbour", "Kite Season"]
def library(on=False, play=False, search=""):
    rows = "".join(f"<div style='height:110px;border-radius:12px;padding:14px;background:linear-gradient(140deg,{c});color:#fff;font-weight:600;display:flex;align-items:end'>{n}</div>"
                   for n, c in zip(LIB, ("#7C9A84,#3f5f4b", "#D9A25F,#a8642f", "#8E84B5,#4d4476", "#5E88A6,#2d4c66", "#C98474,#8b4436", "#B7A34F,#75651f")))
    page = (f"<div style='display:grid;grid-template-columns:repeat(3,1fr);gap:16px'>{rows}</div>" if not on else
            f"<div style='height:236px;border-radius:12px;padding:26px;background:linear-gradient(140deg,#8E84B5,#4d4476);color:#fff;display:flex;flex-direction:column;justify-content:end'><div class=s style='font-size:38px;color:#fff'>Orbit Garden</div><div style='margin-top:12px'><span style='background:#fff;color:#4d4476;border-radius:8px;padding:8px 26px;font-weight:700'>Play</span></div></div>")
    return f"""<div class=win style='width:760px;height:400px'><div class=bar><span>Game library</span><i>&#8211;&#9633;&#10005;</i></div><div style='display:flex;height:356px'><div style='width:170px;border-right:1px solid #EFEBDF;padding:18px;line-height:2.3;color:#87836F'>Store<br><b style='background:#F6E3D8;border-radius:8px;padding:5px 12px;margin-left:-12px'>Library</b><br>Friends<br>Settings</div>
    <div style='flex:1;padding:22px'><div style='background:#F6F4EC;border-radius:9px;padding:9px 14px;color:{'#3D3929' if search else '#A8A492'};margin-bottom:18px'>{search or 'Search your games'}</div>{page}</div></div></div>"""


def hero():
    im = shot(f"""<div class=page style='width:1600px;height:800px;position:relative'><img src='{(OUT.parent / 'ripcord/cursor.png').as_uri()}' style='width:64px;vertical-align:middle;margin-left:-8px'><span class=s style='font-size:34px;vertical-align:middle'>Ripcord</span>
    <h1 style='font-size:104px;line-height:1.02;margin-top:96px;letter-spacing:-.035em'>Say it.<br>Claude<br>does it.</h1><p style='font-size:26px;color:#73705F;margin-top:30px;line-height:1.4'>A second cursor for your Windows PC.<br>Yours stays yours.</p>
    <div style='position:absolute;left:770px;top:190px'>{library()}</div><span class=pill style='position:absolute;left:1486px;top:452px;font-size:18px'> Clicking</span>
    <div class=pill style='position:absolute;left:770px;top:640px;font:22px Georgia,serif;padding:14px 26px'>&ldquo;Open my library and go to Orbit Garden&rdquo;</div></div>""", 1600, 800)
    draw(im, (1400, 330), 150).save(OUT / "hero.png")


def logos():
    for name, ink in (("light", "#1F1E1D"), ("dark", "#FAF9F5")):
        shot(f"<div style='display:flex;align-items:center;height:150px;width:560px;justify-content:center;gap:6px'><img src='{(OUT.parent / 'ripcord/cursor.png').as_uri()}' style='width:150px'><span style='font:96px Georgia,serif;letter-spacing:-.035em;color:{ink}'>Ripcord</span></div>", 560, 150, 2).save(OUT / f"logo-{name}.png")


def button():
    shot("<div style='width:420px;height:84px;padding:4px'><div style='height:74px;border-radius:18px;background:linear-gradient(180deg,#E58A6A,#CC6A48);color:#fff;font:600 25px Segoe UI;display:flex;align-items:center;justify-content:center;box-shadow:inset 0 1px 0 #ffffff80,0 2px 5px #6b4a2a40'>Download for Windows</div></div>", 420, 84, 2).save(OUT / "download.png")


def how():
    card = lambda x, y, w, t, d, more="": f"<div class=card style='position:absolute;left:{x}px;top:{y}px;width:{w}px;padding:24px 26px'><div class=s style='font-size:27px'>{t}</div><div style='color:#73705F;margin-top:6px'>{d}</div>{more}</div>"
    line = lambda p: f"<path d='{p}' fill=none stroke=#D97757 stroke-width=2.5 marker-end='url(#a)' />"
    im = shot(f"""<div class=page style='width:1600px;height:900px;position:relative'><h2>How it works</h2><p class=sub>Claude reads the names of the buttons, not a picture of your screen.</p>
    <svg width=1600 height=900 style='position:absolute;left:0;top:0'><defs><marker id=a markerWidth=9 markerHeight=9 refX=7 refY=4 orient=auto><path d='M1 1L7 4L1 7' fill=none stroke=#D97757 stroke-width=1.6 /></marker></defs>
    {line('M362 330H432')}{line('M217 412V700H432')}{line('M762 330H838')}{line('M1168 330H1238')}{line('M1340 514V566H597V500')}{line('M762 700H1440V522')}</svg>
    {card(72, 250, 290, 'You', 'Type it in the box, press the mic, or ask Claude Code.')}
    {card(432, 250, 330, 'Button list', 'Windows hands over the names in one window, as text.', "<div style='margin-top:14px;background:#262624;color:#EDE9DC;border-radius:10px;padding:14px 16px'><code>12 Button Library<br>13 Edit Search<br>14 Button Play</code></div>")}
    {card(838, 250, 330, 'Claude', 'Answers in short commands. Each one runs as soon as it is written.', "<div style='margin-top:14px;background:#262624;color:#EDE9DC;border-radius:10px;padding:14px 16px'><code>CLICK 12<br>CLICK 13<br><span style='color:#F0A080'>TYPE orbit garden</span></code></div>")}
    {card(1238, 250, 290, 'Its own cursor', 'Presses the button directly. Your mouse does not move.', "<div style='height:120px'></div>")}
    {card(432, 632, 330, 'Instant orders', '&ldquo;Open Notepad&rdquo; skips Claude and just happens.')}
    <span class=pill style='position:absolute;left:820px;top:546px'>then it reads the window again, until it is done</span></div>""", 1600, 900)
    draw(im, (1340, 408), 116).save(OUT / "how-it-works.png")


def states():
    rows = [("Thinking", "Beats", (255, 122, 40), .8), ("Working", "Steady", (255, 122, 40), 1), ("Waiting", "Slow amber beat, until you pause", (255, 190, 50), 1), ("Done", "Green, then gone", (70, 200, 120), 1), ("Stopped", "Red. You held Esc, or it needs you", (240, 60, 60), 1)]
    im = shot("<div style='background:#262624;width:1600px;height:360px;padding:30px;display:flex;gap:20px'>" + "".join(f"<div style='flex:1;border:1px solid #3d3a35;border-radius:18px;background:#30302E;padding:20px;color:#A8A492;position:relative'><div style='position:absolute;inset:0;padding:16px 20px;color:#57544c;font:21px/1.55 Georgia,serif;height:190px;overflow:hidden'>the quick brown fox jumps over the lazy dog and lands softly on the glass again</div><div style='position:absolute;top:212px'><b style='color:#FAF9F5;font:26px Georgia,serif'>{a}</b><br>{b}</div></div>" for a, b, _, _ in rows) + "</div>", 1600, 360)
    for i, (_, _, c, g) in enumerate(rows): im = draw(im, (120 + i * 312, 66), 150, g, c)
    im.save(OUT / "states.png")


def safety():
    box = lambda t, d, art: f"<div class=card style='flex:1;overflow:hidden'><div style='height:270px;background:linear-gradient(160deg,#F1DCCF,#E3B79E);display:flex;align-items:center;justify-content:center'>{art}</div><div style='padding:26px 28px 30px'><div class=s style='font-size:29px'>{t}</div><div style='color:#73705F;margin-top:6px;font-size:18px'>{d}</div></div></div>"
    btn = lambda t, c="#D97757", f="#fff": f"<span style='background:{c};color:{f};border-radius:9px;padding:11px 26px;font-weight:600;font-size:18px'>{t}</span>"
    im = shot(f"""<div class=page style='width:1600px;height:780px'><h2>You keep the last press</h2><p class=sub>Built to be stopped, and to stop itself.</p><div style='display:flex;gap:28px'>
    {box('Your mouse stays yours', 'It works in its own window while you carry on in another.', "<div class=win style='width:330px;height:180px'><div class=bar>Your essay</div><div style='padding:18px;font-family:Georgia'>The rain had not stopped for three days when</div></div>")}
    {box('It leaves the big buttons', 'Send, buy, delete, install and sign in are for you to press.', f"<div style='display:grid;gap:16px;justify-items:center'>{btn('Send')}{btn('Buy now', '#fff', '#87836F')}</div>")}
    {box('Hold Esc to stop', 'Works from any window, and stops it in a moment.', "<span style='background:#FAF9F5;border:1px solid #d9cfbd;border-bottom:7px solid #cbbfa9;border-radius:16px;padding:24px 36px;font-size:30px;font-weight:600'>Esc</span>")}</div></div>""", 1600, 780)
    im = draw(im, (365, 345), 96); im = draw(im, (900, 315), 96, 1, (240, 60, 60)); im.save(OUT / "you-stay-in-charge.png")


def demo():
    """The loop at the top: an acted-out example, not a recording."""
    W, H = 1000, 560
    say = "Open my library and go to Orbit Garden"
    def scene(kw, text, label): return shot(f"<div class=page style='width:{W}px;height:{H}px;padding:0;position:relative'><div style='position:absolute;left:120px;top:36px'>{library(**kw)}</div><div class=pill style='position:absolute;left:120px;top:470px;width:760px;font:22px Georgia,serif;padding:13px 26px'>{text or '&nbsp;'}</div></div>", W, H).convert("RGB")
    scenes = {("t", n): ({}, say[:n] + "|", "") for n in range(0, len(say) + 1, 3)} | {"a": ({}, say, ""), "s": ({"search": "orbit"}, say, ""), "o": ({"on": True}, say, ""), "d": ({"on": True}, "Orbit Garden is open.", "")}
    with ThreadPoolExecutor(4) as pool: pics = dict(zip(scenes, pool.map(lambda v: scene(*v), scenes.values())))
    tags = {}
    def tag(im, at, text):
        if text not in tags: tags[text] = shot(f"<span class=pill style='font-size:15px;padding:4px 13px'>{text}</span>", 240, 40)
        im.paste(tags[text], (int(at[0]) + 40, int(at[1]) + 50), tags[text])
    d = Path(tempfile.mkdtemp()); n = 0; at = [860., 500.]
    def frame(key, to=None, label="", glow=1, colour=(255, 122, 40)):
        nonlocal n
        im = pics[key].copy()
        if to:
            at[0] += (to[0] - at[0]) * .24; at[1] += (to[1] - at[1]) * .24
            im = draw(im, at, 88, glow, colour)
            if label: tag(im, at, label)
        im.save(d / f"{n:04}.png"); n += 1
    from math import sin
    for k in (k for k in scenes if isinstance(k, tuple)): frame(k); frame(k)
    for i in range(16): frame("a", (640, 380), "Thinking", .62 + .38 * sin(i * .5))
    for i in range(18): frame("a", (420, 118), "Clicking Search")
    for i in range(10): frame("s", (420, 118), "Typing")
    for i in range(20): frame("s", (745, 220), "Clicking Orbit Garden")
    for i in range(16): frame("o", (560, 300), "Working")
    for i in range(26): frame("d", (560, 300), "Done", 1, (70, 200, 120))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "20", "-i", str(d / "%04d.png"), "-vf", "split[a][b];[a]palettegen=max_colors=160[p];[b][p]paletteuse=dither=bayer:bayer_scale=4", str(OUT / "demo.gif")], check=True)
    pics["s"].copy(); shutil.copy(d / f"{n - 60:04}.png", Path(tempfile.gettempdir()) / "ripcord-frame.png"); shutil.rmtree(d, ignore_errors=True)


def social():
    im = Image.open(OUT / "hero.png").convert("RGB"); im.resize((1280, 640), Image.LANCZOS).save(OUT / "social.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for f in sys.argv[1:] or ["hero", "logos", "button", "how", "states", "safety", "demo", "social"]: globals()[f]()
