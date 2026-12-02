"""Free, offline text-to-speech with Kokoro (no API key, runs on any computer)."""
import os
import urllib.request

import numpy as np

MODEL_DIR = os.environ.get("KOKORO_DIR", os.path.expanduser("~/.cache/kokoro"))
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
VOICE = os.environ.get("SCROLL_CLUB_VOICE", "am_michael")  # try af_heart, am_adam, bf_emma
SPEED = float(os.environ.get("SCROLL_CLUB_SPEED", "1.12"))
SR = 24000
_kokoro = None


def _model():
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        os.makedirs(MODEL_DIR, exist_ok=True)
        for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
            p = os.path.join(MODEL_DIR, f)
            if not os.path.exists(p):
                print(f"[voice] downloading {f} (one time)…")
                urllib.request.urlretrieve(BASE + f, p)
        _kokoro = Kokoro(os.path.join(MODEL_DIR, "kokoro-v1.0.onnx"),
                         os.path.join(MODEL_DIR, "voices-v1.0.bin"))
    return _kokoro


def speak(text):
    """Return float32 mono audio at 24 kHz, with a short pause appended."""
    samples, sr = _model().create(text, voice=VOICE, speed=SPEED, lang="en-us")
    assert sr == SR
    pause = np.zeros(int(0.25 * SR), dtype=np.float32)
    return np.concatenate([samples.astype(np.float32), pause])


def word_timings(text, duration):
    """Approximate when each word is spoken (weighted by length + punctuation)."""
    words = text.split()
    weights = [len(w) + 2 + (4 if w[-1] in ",.;:!?" else 0) for w in words]
    total = sum(weights)
    speak_time = duration - 0.25
    t, out = 0.0, []
    for w, wt in zip(words, weights):
        d = speak_time * wt / total
        out.append((w, t, t + d))
        t += d
    return out
