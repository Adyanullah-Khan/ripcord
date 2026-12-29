"""Listens for box.py, on this PC only. Runs as its own process so the box never freezes.
In:  "go" opens the microphone for one order, "end" finishes it now, "stop" drops it, "hints a, b, c" gives names to expect.
Out: "open", "level 0-100", "part <words so far>", then "done <json: text, also>" or "none <why>".
A quick model follows along while the user talks; a better one writes the order down once they pause. The sound is never saved or sent."""
import ctypes, ctypes.wintypes as w, json, re, sys, threading, time
import numpy as np

RATE, QUICK, GOOD = 16000, "tiny.en", "small.en"
PAUSE, LONG = .8, 1.9  # seconds of quiet that end an order; the longer one when it stops on a word like "and"
UNFINISHED = re.compile(r"\b(and|then|the|a|an|to|for|of|on|in|my|with|or|open|search|um|uh|er)\W*$", re.I)
JUNK = re.compile(r"^\W*((thank you|thanks)( (so much|very much|for watching))?|you|bye|okay|\[.*\]|\(.*\))?\W*$", re.I)  # what these models write for silence
hints = ""


def shorter():
    """These models normally read 30 seconds at a time, mostly silence for a short order. Reading 15 is over twice as fast and hears the same."""
    from faster_whisper import transcribe as t
    if hasattr(t, "pad_or_trim") and not hasattr(t.pad_or_trim, "short"):
        whole = t.pad_or_trim
        def pad(a, length=3000, **k): return whole(a, 1500 if length == 3000 and a.shape[-1] <= 1450 else length, **k)
        pad.short = True; t.pad_or_trim = pad


def model(name, threads):
    from faster_whisper import WhisperModel
    shorter()
    try: return WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=threads, local_files_only=True)
    except Exception: return WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=threads)  # the first time: fetched from Hugging Face, then kept


def write_down(m, sound, beam=1):
    got, _ = m.transcribe(np.concatenate([sound, np.zeros(RATE // 4, np.float32)]), language="en", beam_size=beam, temperature=0, condition_on_previous_text=False, without_timestamps=True, hotwords=hints or None, max_new_tokens=12 + len(sound) * 7 // RATE)
    text = re.sub(r"\s+", " ", " ".join(s.text for s in got if s.no_speech_prob < .85)).strip()
    text = re.sub(r"\bvol\. ?(?=\d)", "volume ", text, flags=re.I)
    return "" if JUNK.match(text) else text


class Format(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("tag", w.WORD), ("channels", w.WORD), ("rate", w.DWORD), ("bytes", w.DWORD), ("align", w.WORD), ("bits", w.WORD), ("extra", w.WORD)]


class Header(ctypes.Structure):
    _fields_ = [("data", ctypes.c_void_p), ("size", w.DWORD), ("got", w.DWORD), ("user", ctypes.c_size_t), ("flags", w.DWORD), ("loops", w.DWORD), ("next", ctypes.c_void_p), ("reserved", ctypes.c_size_t)]


def microphone(open_):
    """The default microphone as short pieces of sound, for as long as open_() says so."""
    mm, h = ctypes.WinDLL("winmm"), w.HANDLE()
    f = Format(1, 1, RATE, RATE * 2, 2, 16, 0)
    if mm.waveInOpen(ctypes.byref(h), 0xFFFFFFFF, ctypes.byref(f), None, None, 0): raise OSError("microphone")
    size, own = RATE // 20 * 2, []
    try:
        for _ in range(16):
            b = ctypes.create_string_buffer(size); d = Header(ctypes.addressof(b), size); own.append((d, b))
            mm.waveInPrepareHeader(h, ctypes.byref(d), ctypes.sizeof(d)); mm.waveInAddBuffer(h, ctypes.byref(d), ctypes.sizeof(d))
        if mm.waveInStart(h): raise OSError("microphone")
        i, seen = 0, time.time()
        while open_():
            d, b = own[i % 16]
            if not d.flags & 1:
                if time.time() - seen > 3: raise OSError("microphone")
                time.sleep(.01); continue
            seen = time.time(); yield np.frombuffer(b.raw[:d.got], np.int16).astype(np.float32) / 32768
            mm.waveInAddBuffer(h, ctypes.byref(d), ctypes.sizeof(d)); i += 1
    finally:
        mm.waveInReset(h)
        for d, _ in own: mm.waveInUnprepareHeader(h, ctypes.byref(d), ctypes.sizeof(d))
        mm.waveInClose(h)


class Voice:
    """Says when somebody is speaking, from the small voice detector that comes with faster-whisper."""
    def __init__(self):
        from faster_whisper.vad import get_vad_model
        self.m = get_vad_model()
    def quiet(self, sound):
        """(has anybody spoken, seconds of quiet since). Looks at the last few seconds."""
        tail = sound[-RATE * 4:]; tail = tail[len(tail) % 512:]
        p = np.asarray(self.m(tail)).ravel() if len(tail) >= 512 else np.zeros(0)
        on = np.flatnonzero(p > .5)
        return len(on) >= 4, (len(p) - 1 - on[-1]) * 512 / RATE if len(on) else 99.


class Ears:
    def __init__(self, out, mic=microphone):
        self.out, self.mic, self.on, self.finish, self.ready = out, mic, False, False, threading.Event()
        self.quick = self.good = self.voice = None; self.why = ""
        threading.Thread(target=self.load, daemon=True).start()
    def load(self):
        try: self.voice = Voice(); self.quick = model(QUICK, 2); self.good = model(GOOD, 5); write_down(self.good, np.zeros(RATE, np.float32))
        except Exception as x: self.why = f"The speech model didn’t load: {str(x)[:80]}"
        self.ready.set()
    def listen(self):
        sound, state, top = [], {"text": "", "len": 0}, 0.
        lock = threading.Lock(); snap = lambda: np.concatenate(sound[:len(sound)]) if sound else np.zeros(0, np.float32)
        live, final, begun, spoke, looked = lambda: self.on, None, time.time(), False, 0.
        self.finish = False
        def follow():  # the words so far, again and again while the user talks
            while self.on and not over.is_set():
                s = snap()
                if spoke and final is None and self.ready.is_set() and self.quick and len(s) - state["len"] > RATE * .35:
                    t = write_down(self.quick, s)
                    if t and self.on and not over.is_set(): state.update(text=t, len=len(s)); self.out("part " + t)
                    else: state["len"] = len(s)
                else: time.sleep(.05)
        over = threading.Event()
        try:
            for piece in self.mic(live):
                if not sound: self.out("open"); threading.Thread(target=follow, daemon=True).start()
                sound.append(piece); loud = float(np.sqrt((piece ** 2).mean())) if len(piece) else 0.; top = max(top, loud)
                self.out(f"level {min(100, int((loud ** .5) * 220))}")
                now = time.time()
                if self.finish: break
                if not self.ready.is_set() or not self.voice:
                    if self.why: break
                    begun = now; continue  # still loading: keep what is said, decide later
                if now - looked < .1: continue
                looked = now; s = snap(); talking, quiet = self.voice.quiet(s)
                spoke = spoke or talking
                if not spoke:
                    if now - begun > 7: break
                    continue
                if quiet < .3: final = None  # still talking, or started again
                elif final is None and quiet >= .35:
                    final = {}
                    def write(box=final, s=s): box["text"] = write_down(self.good, s, 3)
                    threading.Thread(target=write, daemon=True).start()
                if quiet >= (LONG if UNFINISHED.search((final or {}).get("text") or state["text"]) else PAUSE) or now - begun > 45: break
            over.set()
            if not self.on: return
            if not sound: raise OSError("microphone")
            self.out("level 0"); self.ready.wait(120)
            if self.why: return self.out("none " + self.why)
            if final is None: final = {"text": write_down(self.good, snap(), 3)}
            while "text" not in final: time.sleep(.01)
            text, also = final["text"] or state["text"], state["text"]
            if not self.on: return
            plain = lambda t: re.sub(r"\W+", " ", t).lower().strip()
            if text: self.out("done " + json.dumps({"text": text, "also": also if also and plain(also) != plain(text) else ""}))
            else: self.out("none " + ("The microphone is silent. Is it muted?" if top < .0008 else "I didn’t catch that."))
        except OSError: self.out("none I can’t use the microphone. Check it is plugged in and allowed in Windows’ microphone settings.")
        except Exception as x: self.out(f"none Listening failed: {str(x)[:80]}")
        finally: over.set(); self.on = False
    def tell(self, l):
        global hints
        what, _, rest = l.partition(" ")
        if what == "go" and not self.on: self.on = True; self.t = threading.Thread(target=self.listen, daemon=True); self.t.start()
        elif what == "end": self.finish = True
        elif what == "stop": self.on = False
        elif what == "hints": hints = rest


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True); sys.stdin.reconfigure(encoding="utf-8")
    one = threading.Lock()
    def out(s):
        with one: print(s.replace("\n", " "), flush=True)
    e = Ears(out)
    for l in sys.stdin: e.tell(l.strip())


if __name__ == "__main__": main()
