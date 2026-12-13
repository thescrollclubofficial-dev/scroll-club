"""Sound for the motion reels: a low music bed that rises to the end, a whoosh + thump on
every new beat, and a louder, phone-friendly mix (Dec 12 "reels are boring" fix).
All generated here with numpy, so there is nothing to license.
"""
import numpy as np


def bed(total, hits, sr):
    """Music bed `total` seconds long with a whoosh/thump at each time in `hits`."""
    t = np.arange(int(total * sr)) / sr
    rise = t / max(total, 1e-6)
    base = 55 * (1 + 0.5 * rise)
    drone = sum(np.sin(2 * np.pi * base * m * t) * a
                for m, a in ((1, .5), (1.5, .25), (2, .18), (3, .07)))
    drone *= 0.05 * (0.5 + rise) * (1 + 0.25 * np.sin(2 * np.pi * 0.5 * t))
    pulse = (np.sin(2 * np.pi * 2 * t) > 0.95) * np.exp(-((t * 2) % 1) * 30) * 0.08 * rise
    out = (drone + pulse * np.sin(2 * np.pi * 60 * t)).astype(np.float32)
    rng = np.random.default_rng(1)
    for ht in hits:
        i0 = int(max(0.0, ht - 0.35) * sr)
        n = min(int(0.9 * sr), len(out) - i0)
        if n <= 0:
            continue
        tt = np.arange(n) / sr
        whoosh = np.convolve(rng.standard_normal(n), np.ones(9) / 9, mode="same")
        env = np.exp(-((tt - 0.35) ** 2) / (2 * 0.12 ** 2))
        tk = np.clip(tt - 0.33, 0, None)
        thump = np.sin(2 * np.pi * (70 - 30 * tk) * tk) * np.exp(-tk * 9) * (tt > 0.33)
        out[i0:i0 + n] += (0.22 * whoosh * env + 0.35 * thump).astype(np.float32)
    return out


def master(voice, music):
    """Voice + bed, then a soft limiter so it plays loud on a phone without clipping."""
    n = max(len(voice), len(music))
    mix = np.zeros(n, np.float32)
    mix[:len(voice)] += voice
    mix[:len(music)] += music
    mix /= max(1e-6, float(np.abs(mix).max()))
    return (np.tanh(2.2 * mix) / np.tanh(2.2) * 0.95).astype(np.float32)
