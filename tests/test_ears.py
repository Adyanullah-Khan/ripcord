"""The listener with a pretend microphone and pretend models: nothing is downloaded and no microphone is opened."""
import json, sys, time, unittest
from unittest import mock

if sys.platform != "win32": raise unittest.SkipTest("voice is only in the Windows version")
import numpy as np
from ripcord import ears


def sound(*bits):
    """(seconds, speaking?) one after the other."""
    return np.concatenate([np.full(int(s * ears.RATE), .2 if on else 0, np.float32) for s, on in bits])


class Voice:
    def quiet(self, s):
        on = np.flatnonzero(s > .1); return len(on) > 0, (len(s) - on[-1]) / ears.RATE if len(on) else 99.


class Listening(unittest.TestCase):
    def hear(self, s, good="open steam", quick="open steam", during=None):
        got = []
        def mic(open_):
            for i in range(0, len(s), 800):
                if not open_(): return
                time.sleep(.012); yield s[i:i + 800]
        with mock.patch.object(ears.Ears, "load", lambda e: None), mock.patch.object(ears, "write_down", lambda m, s, beam=1: good if m == "good" else quick):
            e = ears.Ears(got.append, mic); e.voice, e.quick, e.good = Voice(), "quick", "good"; e.ready.set(); e.tell("go")
            if during: time.sleep(.2); during(e)
            e.t.join(10)
        return [g for g in got if not g.startswith("level")]
    def test_goes_when_you_stop(self):
        got = self.hear(sound((.3, 0), (1, 1), (3, 0)), "Open Steam.", "open steam")
        self.assertEqual(got[0], "open"); self.assertIn("part open steam", got); self.assertEqual(json.loads(got[-1][5:]), {"text": "Open Steam.", "also": ""})
    def test_says_what_else_it_might_be(self): self.assertEqual(json.loads(self.hear(sound((1, 1), (3, 0)), "play loafy", "play lofi")[-1][5:])["also"], "play lofi")
    def test_nobody_spoke(self): self.assertTrue(self.hear(sound((1, 0)), "", "")[-1].startswith("none "))
    def test_stop_says_nothing(self): self.assertNotIn("done", " ".join(self.hear(sound((3, 1), (3, 0)), during=lambda e: e.tell("stop"))))
    def test_end_does_not_wait(self): self.assertTrue(self.hear(sound((60, 1)), during=lambda e: e.tell("end"))[-1].startswith("done"))
    def test_waits_after_and(self): self.assertTrue(ears.UNFINISHED.search("open steam and")); self.assertFalse(ears.UNFINISHED.search("open steam"))
    def test_made_up_words_for_silence(self): self.assertTrue(ears.JUNK.match("Thank you.")); self.assertTrue(ears.JUNK.match("")); self.assertFalse(ears.JUNK.match("thank you, open steam"))


if __name__ == "__main__": unittest.main()
