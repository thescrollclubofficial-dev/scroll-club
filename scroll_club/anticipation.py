"""Anticipation hook clips (strategy 26, from @erika.prompts "3 hooks they can't skip").

The trick: open on something that is ABOUT to happen (a domino about to fall, a
wave about to break) and make people wait for it. Their brain wants the ending,
so they keep watching. "Hook first, your video right after."

How it works here:
  - The Reel opens with ~1.8 s of free stock footage (Pixabay / Pexels, the same
    keys as the aesthetic clips) under a "WAIT FOR IT..." tag and a rising sound.
  - Then the normal video plays.
  - The rest of that clip plays at the very end ("...THERE IT IS"), so the
    payoff only comes to people who stay to the end.

It runs every other day, so the weekly report can compare Reels with and
without it ("+ hook clip" in the By format table). Set ANTICIPATION=always or
ANTICIPATION=off to change that. With no footage key, or if anything fails, the
video is simply posted without the hook clip.
"""
import datetime as dt
import os
import random
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw

from .render import ACCENT, INK, W, H, FPS, font

LAUNCH = dt.date(2026, 12, 5)
TEASE, PAYOFF = 1.8, 2.2   # seconds of the clip before and after the video
SR = 48000

# Search words for footage where something is clearly about to happen.
CLIPS = ["dominoes falling", "wave crashing", "balloon pop", "water drop slow motion",
         "rocket launch", "glass breaking slow motion", "paint splash slow motion",
         "lightning strike", "tree falling", "egg breaking slow motion", "cliff jump",
         "skateboard trick", "ice cracking", "volcano eruption", "fireworks launch"]


def mode():
    return (os.environ.get("ANTICIPATION") or "alternate").strip().lower()


def is_hook_day(day):
    m = mode()
    if m in ("off", "false", "0", "no"):
        return False
    if m in ("always", "on", "true", "1", "yes"):
        return True
    return day >= LAUNCH and day.toordinal() % 2 == 0


def _tag(path, text, sub=""):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, 420], fill=(0, 0, 0, 70))
    f = font("Black", 64)
    tw = d.textlength(text, font=f)
    x, y = (W - tw) / 2 - 34, 230
    d.rounded_rectangle([x, y, x + tw + 68, y + 100], radius=50, fill=ACCENT + (255,))
    d.text((x + 34, y + 14), text, font=f, fill=INK + (255,))
    if sub:
        fs = font("Bold", 34)
        sw = d.textlength(sub, font=fs)
        d.text(((W - sw) / 2, y + 130), sub, font=fs, fill=(255, 255, 255, 235),
               stroke_width=3, stroke_fill=(0, 0, 0, 160))
    img.save(path)
    return path


def _sounds(tmp):
    """A rising whoosh under the tease, a soft hit under the payoff. Made in code."""
    from .ambient import _noise
    rng = np.random.default_rng(7)
    out = []
    for name, secs in (("tease", TEASE), ("payoff", PAYOFF)):
        n = int(secs * SR)
        t = np.arange(n) / SR
        x = _noise(n, rng, "pink")
        if name == "tease":
            x = x * (t / secs) ** 2 * 0.5 + np.sin(2 * np.pi * (180 + 260 * t / secs) * t) * (t / secs) * 0.15
        else:
            x = (np.sin(2 * np.pi * 70 * t) * 0.8 + x * 0.3) * np.exp(-t * 4)
        x = (x / (np.abs(x).max() + 1e-9) * 0.45).astype(np.float32)
        path = os.path.join(tmp, f"{name}.wav")
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((x * 32767).astype(np.int16).tobytes())
        out.append(path)
    return out


def _duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def wrap_video(video_path, clip_path, credit=""):
    """Write [tease][video][payoff] over video_path. Returns True when done."""
    tmp = tempfile.mkdtemp()
    if _duration(clip_path) < TEASE + PAYOFF:
        print("[anticipation] clip too short, skipping")
        return False
    tease_png = _tag(os.path.join(tmp, "tease.png"), "WAIT FOR IT...")
    pay_png = _tag(os.path.join(tmp, "payoff.png"), "...THERE IT IS", "follow for more")
    tease_wav, pay_wav = _sounds(tmp)
    out = os.path.join(tmp, "out.mp4")
    cover = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},"
             f"setsar=1,format=yuv420p")
    aud = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
    graph = (
        f"[1:v]{cover},split[c1][c2];"
        f"[c1]trim=0:{TEASE},setpts=PTS-STARTPTS[t0];"
        f"[c2]trim={TEASE}:{TEASE + PAYOFF},setpts=PTS-STARTPTS[p0];"
        f"[t0][2:v]overlay=0:0:format=auto,format=yuv420p[tv];"
        f"[p0][3:v]overlay=0:0:format=auto,format=yuv420p[pv];"
        f"[0:v]scale={W}:{H},fps={FPS},setsar=1,format=yuv420p[mv];"
        f"[4:a]{aud}[ta];[0:a]{aud}[ma];[5:a]{aud}[pa];"
        f"[tv][ta][mv][ma][pv][pa]concat=n=3:v=1:a=1[v][a]")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", video_path, "-i", clip_path,
           "-loop", "1", "-t", str(TEASE), "-i", tease_png,
           "-loop", "1", "-t", str(PAYOFF), "-i", pay_png,
           "-i", tease_wav, "-i", pay_wav,
           "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
           "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    os.replace(out, video_path)
    print(f"[anticipation] added hook clip + payoff ({credit or 'local clip'})")
    return True


def apply(video_path, day=None, salt=0):
    """Add the hook clip on hook days. Never raises: the plain video is the fallback.
    Returns the footage credit line ('' when nothing was added).
    make_video only uses it on the day's plain list reel (one reel a day at most),
    so the grid doesn't fill up with the same opening clip; salt varies the clip."""
    day = day or dt.date.today()
    if not is_hook_day(day):
        return ""
    try:
        from .ambient import find_footage
        rnd = random.Random(day.toordinal() * 7 + salt)
        query = CLIPS[(day.toordinal() // 2 + salt * 5) % len(CLIPS)]
        clip, credit = find_footage(query, rnd)
        if not clip:
            print("[anticipation] no footage (needs PIXABAY_API_KEY or PEXELS_API_KEY): skipped")
            return ""
        return (credit or "stock footage") if wrap_video(video_path, clip, credit) else ""
    except Exception as e:  # never let the hook clip break a post
        print(f"::warning::Hook clip skipped: {e}")
        return ""
