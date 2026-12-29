"""Says answers out loud. Uses the natural voice server named in ~/.ripcord/settings.json if there is one, otherwise the voice Windows comes with.
settings.json: {"speak": true, "server": {"url": "http://127.0.0.1:PORT/path", "token_file": "...", "voice": "..."}}. The server gets {"text", "voice"} and answers with 24 kHz 16-bit mono sound."""
import ctypes, ctypes.wintypes as w, json, os, subprocess, tempfile, threading, time, urllib.parse, urllib.request
from pathlib import Path
from .ears import Format, Header
from .engine import HOME

FILE, turn, lock = HOME / "settings.json", 0, threading.Lock()


def settings(**new):
    try: s = json.loads(FILE.read_text("utf-8"))
    except (OSError, ValueError): s = {}
    if new: s.update(new); HOME.mkdir(exist_ok=True); FILE.write_text(json.dumps(s, indent=1), "utf-8")
    return s


def play(pieces, mine, rate=24000):
    """Plays sound as it arrives. Stops as soon as mine() is no longer true."""
    mm, h, f, own, left = ctypes.WinDLL("winmm"), w.HANDLE(), Format(1, 1, rate, rate * 2, 2, 16, 0), [], b""
    if mm.waveOutOpen(ctypes.byref(h), 0xFFFFFFFF, ctypes.byref(f), None, None, 0): raise OSError("speakers")
    try:
        for p in pieces:
            if not mine(): return
            p = left + p; left = p[len(p) & ~1:]; p = p[:len(p) & ~1]
            if not p: continue
            b = ctypes.create_string_buffer(p, len(p)); d = Header(ctypes.addressof(b), len(p)); own.append((d, b))
            mm.waveOutPrepareHeader(h, ctypes.byref(d), ctypes.sizeof(d)); mm.waveOutWrite(h, ctypes.byref(d), ctypes.sizeof(d))
        while mine() and any(not d.flags & 1 for d, _ in own): time.sleep(.02)
    finally:
        mm.waveOutReset(h)
        for d, _ in own: mm.waveOutUnprepareHeader(h, ctypes.byref(d), ctypes.sizeof(d))
        mm.waveOutClose(h)


def natural(text, s):
    if urllib.parse.urlparse(s["url"]).hostname != "127.0.0.1": raise ValueError("only a voice on this PC")
    head = {"Content-Type": "application/json"}
    if s.get("token_file"): head["X-Dashboard"] = Path(s["token_file"]).read_text().strip()
    r = urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(s["url"], json.dumps({"text": text, "voice": s.get("voice", "")}).encode(), head), timeout=12)
    with r:
        while b := r.read1(9600): yield b


SCRIPT = """Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media,ContentType=WindowsRuntime]; $s=New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$v=[Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices | ? { $_.Language -like 'en*' } | sort { $_.DisplayName -notmatch 'George|Ryan|Guy|David' } | select -First 1; if($v){$s.Voice=$v}
$m=([WindowsRuntimeSystemExtensions].GetMethods() | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0].MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
$t=$m.Invoke($null,@($s.SynthesizeTextToStreamAsync([Console]::In.ReadToEnd()))); $t.Wait(); $i=[IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($t.Result); $o=[Console]::OpenStandardOutput(); $i.CopyTo($o); $o.Flush()"""


def windows(text):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "[Console]::InputEncoding=New-Object Text.UTF8Encoding $false;" + SCRIPT], input=text.encode(), capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=15).stdout
    if r[:4] != b"RIFF": raise OSError("no voice")
    at = r.index(b"data") + 8; return int.from_bytes(r[24:28], "little"), r[at:]


def hush():
    global turn
    turn += 1


def say(text, then=None):
    """Speaks in the background, instead of anything still being said. then() runs afterwards unless it was interrupted."""
    global turn
    hush(); me = turn; mine = lambda: me == turn
    def go():
        s = settings()
        if s.get("speak", True) and text:
            with lock:  # the last one has let go of the speakers
                if not mine(): return
                try:
                    if not s.get("server"): raise ValueError
                    sound = natural(text, s["server"]); first = next(sound)
                    def all_(): yield first; yield from sound
                    play(all_(), mine)
                except Exception:
                    try: rate, sound = windows(text); play([sound], mine, rate)
                    except Exception: pass
        if then and mine(): then()
    threading.Thread(target=go, daemon=True).start()
