"""Ambient / aesthetic clips (strategy 14): calm stock footage + one quote, no voice.

How it works
  1. Pick today's scene (e.g. "rain on window") and quote, rotating daily.
  2. Download a free vertical clip from Pexels (PEXELS_API_KEY) or Pixabay
     (PIXABAY_API_KEY). Both are free and allow commercial use.
     With no key it still works: it uses a soft animated glow background instead.
  3. Make a seamless 12-second loop (the end blends into the start, so people
     rewatch without noticing), keep the quote on screen from the first frame, and add a calm
     sound bed (rain, waves, wind or a soft pad) made right here in code, so
     there is never a music copyright problem.

Change the look by editing SCENES and QUOTES below.
"""
import datetime as dt
import os
import random
import subprocess
import tempfile
import wave

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter

from .render import ACCENT, W, H, FPS, font, wrap

TOPIC = "aesthetic clips"
SECONDS = float(os.environ.get("AMBIENT_SECONDS", "12"))
BLEND = 1.5  # seconds of cross-fade that hides the loop seam
SR = 48000

# (Pexels/Pixabay search words, sound bed, short on-screen label)
SCENES = [
    ("rain on window", "rain", "RAINY DAY"),
    ("misty forest", "wind", "FOREST"),
    ("ocean waves sunset", "ocean", "OCEAN"),
    ("city night rain", "rain", "CITY NIGHTS"),
    ("snow falling night", "wind", "SNOWFALL"),
    ("clouds timelapse sky", "pad", "SKY"),
    ("mountain lake morning", "pad", "MORNING"),
    ("candle flame dark", "pad", "SLOW DOWN"),
    ("northern lights", "pad", "NIGHT SKY"),
    ("waves on beach aerial", "ocean", "OCEAN"),
    ("coffee rain window", "rain", "COZY"),
    ("forest stream", "ocean", "STREAM"),
    ("starry night sky timelapse", "pad", "STARS"),
    ("golden hour field", "wind", "GOLDEN HOUR"),
]

# Short lines that read in 3 seconds. Original lines, or public-domain authors.
QUOTES = [
    ("You don't have to have it all figured out today.", ""),
    ("Slow progress is still progress.", ""),
    ("Rest is part of the work.", ""),
    ("Breathe in. You made it this far.", ""),
    ("Some days the win is just showing up.", ""),
    ("Be where your feet are.", ""),
    ("Small steps, every day.", ""),
    ("It's okay to start again. As many times as it takes.", ""),
    ("Quiet minds make clear choices.", ""),
    ("Not everything needs an answer tonight.", ""),
    ("Protect your peace like it's rent.", ""),
    ("Your pace is still a pace.", ""),
    ("The view gets better the higher you climb.", ""),
    ("Let it be easy for a minute.", ""),
    ("You are allowed to take up space.", ""),
    ("Nothing in nature blooms all year.", ""),
    ("Calm is a superpower.", ""),
    ("One day or day one. You decide.", ""),
    ("The smell of rain has a name: petrichor.", ""),
    ("Trees can talk to each other through underground fungus networks.", ""),
    ("The sound of rain can help your brain switch off. Let it.", ""),
    ("Light from some stars left them before humans existed.", ""),
    ("Very little is needed to make a happy life.", "Marcus Aurelius"),
    ("The best time to plant a tree was 20 years ago. The second best time is now.", "Proverb"),
    ("Nature does not hurry, yet everything is accomplished.", "Lao Tzu"),
    ("We suffer more often in imagination than in reality.", "Seneca"),
    ("Adopt the pace of nature: her secret is patience.", "Ralph Waldo Emerson"),
    ("Go confidently in the direction of your dreams.", "Henry David Thoreau"),
    ("Well begun is half done.", "Aristotle"),
    ("The soul becomes dyed with the colour of its thoughts.", "Marcus Aurelius"),
    ("Luck is what happens when preparation meets opportunity.", "Seneca"),
    ("A journey of a thousand miles begins with a single step.", "Lao Tzu"),
]

ENDINGS = ["Save this for a calm moment.", "Send this to someone who needs a pause.",
           "Watch it twice. Breathe once.", "Which word stayed with you?"]
KEYWORDS = "Aesthetic videos, calm vibes, relaxing nature clips, rain sounds, motivational quotes"
HASHTAGS = "#aesthetic #calmvibes #naturelovers #quotes #thescrollclub"


def today_pick(day=None, scene_query=None):
    n = (day or dt.date.today()).toordinal()
    rnd = random.Random(n * 13 + 5)
    scene = SCENES[n % len(SCENES)]
    if scene_query:
        scene = next((s for s in SCENES if s[0] == scene_query), (scene_query, "pad", "VIBES"))
    quote = QUOTES[(n * 7) % len(QUOTES)]
    return scene, quote, rnd


# ---------------------------------------------------------------- footage
def _pexels(query, key, rnd):
    r = requests.get("https://api.pexels.com/videos/search",
                     headers={"Authorization": key.strip()},
                     params={"query": query, "orientation": "portrait", "per_page": 20,
                             "size": "medium"}, timeout=30)
    r.raise_for_status()
    vids = [v for v in r.json().get("videos", []) if v.get("duration", 0) >= SECONDS + BLEND]
    rnd.shuffle(vids)
    for v in vids:
        files = [f for f in v.get("video_files", [])
                 if f.get("height") and f.get("width") and f["height"] >= f["width"]
                 and f.get("file_type") == "video/mp4" and 1280 <= f["height"] <= 2160]
        if files:
            f = min(files, key=lambda f: abs(f["height"] - 1920))
            credit = f"Video: {v['user']['name']} on Pexels"
            return f["link"], credit
    return None


def _pixabay(query, key, rnd):
    r = requests.get("https://pixabay.com/api/videos/",
                     params={"key": key.strip(), "q": query, "per_page": 30,
                             "safesearch": "true"}, timeout=30)
    r.raise_for_status()
    hits = [h for h in r.json().get("hits", []) if h.get("duration", 0) >= SECONDS + BLEND]
    rnd.shuffle(hits)
    # prefer tall clips; wide ones get centre-cropped
    hits.sort(key=lambda h: -(h["videos"]["large"].get("height", 0) /
                              max(1, h["videos"]["large"].get("width", 1))))
    for h in hits:
        for size in ("large", "medium"):
            url = h["videos"].get(size, {}).get("url")
            if url:
                return url, f"Video: {h.get('user', 'creator')} on Pixabay"
    return None


def find_footage(query, rnd):
    """Returns (local_path, credit) or (None, '') when no key / nothing found."""
    found = None
    for name, fn in (("PEXELS_API_KEY", _pexels), ("PIXABAY_API_KEY", _pixabay)):
        key = os.environ.get(name)
        if not key:
            continue
        try:
            found = fn(query, key, rnd)
        except Exception as e:
            print(f"[ambient] {name.split('_')[0].title()} search failed: {e}")
        if found:
            break
    if not found:
        if not (os.environ.get("PEXELS_API_KEY") or os.environ.get("PIXABAY_API_KEY")):
            print("[ambient] no PEXELS_API_KEY / PIXABAY_API_KEY: using the built-in glow background")
        return None, ""
    url, credit = found
    path = os.path.join(tempfile.mkdtemp(), "clip.mp4")
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(path, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    print(f"[ambient] footage: {query!r} ({credit})")
    return path, credit


def glow_background(path, seconds, seed):
    """No-key fallback: slow drifting colour glows (loops perfectly)."""
    rnd = random.Random(seed)
    w, h = W // 4, H // 4
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    palette = [(255, 170, 90), (90, 120, 255), (255, 90, 150), (70, 210, 200), (255, 214, 10)]
    blobs = [(rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(60, 110), rnd.choice(palette),
              rnd.uniform(0, 6.28), rnd.uniform(25, 60)) for _ in range(5)]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-vf", f"scale={W}:{H}:flags=bicubic",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", path]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    frames = int(seconds * FPS)
    for i in range(frames):
        ph = 2 * np.pi * i / frames  # one full cycle = seamless loop
        img = np.zeros((h, w, 3), np.float32) + np.array([8, 10, 22], np.float32)
        for cx, cy, r, col, p0, amp in blobs:
            x = cx + amp * np.cos(ph + p0)
            y = cy + amp * np.sin(ph * 1 + p0 * 2)
            d = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * r * r))[..., None]
            img += d * np.array(col, np.float32) * 0.55
        ff.stdin.write(np.clip(img, 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close()
    ff.wait()
    return path


# ---------------------------------------------------------------- sound
def _noise(n, rng, color):
    white = rng.standard_normal(n).astype(np.float32)
    if color == "white":
        return white
    spec = np.fft.rfft(white)
    f = np.arange(len(spec), dtype=np.float32) + 1
    spec /= f ** (0.5 if color == "pink" else 1.0)
    x = np.fft.irfft(spec, n).astype(np.float32)
    return x / (np.abs(x).max() + 1e-9)


def sound_bed(kind, seconds, seed):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n, dtype=np.float32) / SR
    if kind == "rain":
        x = _noise(n, rng, "pink") * 0.55
        drops = np.zeros(n, np.float32)
        for pos in rng.integers(0, n - 400, int(seconds * 18)):
            drops[pos:pos + 400] += np.exp(-np.arange(400) / 60) * rng.uniform(0.05, 0.25)
        x += drops * _noise(n, rng, "white")
    elif kind == "ocean":
        swell = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * np.pi * t / 6.0)) ** 2
        x = _noise(n, rng, "brown") * swell * 0.9
    elif kind == "wind":
        gust = 0.5 + 0.5 * np.sin(2 * np.pi * t / 9.0 + 1.3) * np.sin(2 * np.pi * t / 4.1)
        x = _noise(n, rng, "brown") * (0.4 + 0.6 * gust) * 0.8
    else:  # soft pad: a slow major-7 chord with a little air
        x = np.zeros(n, np.float32)
        for hz in (130.81, 164.81, 196.0, 246.94, 329.63):
            x += np.sin(2 * np.pi * hz * t + rng.uniform(0, 6)) * (0.6 + 0.4 * np.sin(2 * np.pi * t / rng.uniform(5, 9)))
        x = x / 5 * 0.5 + _noise(n, rng, "pink") * 0.06
    return (x / (np.abs(x).max() + 1e-9) * 0.5).astype(np.float32)


def _loop_audio(x, seconds):
    """Cross-fade the tail into the head so the sound loops without a click."""
    main, b = int(seconds * SR), int(BLEND * SR)
    out = x[:main].copy()
    ramp = np.linspace(0, 1, b, dtype=np.float32)
    out[:b] = x[main:main + b] * (1 - ramp) + x[:b] * ramp
    return out


def _write_wav(path, audio):
    pcm = (np.clip(audio, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


# ---------------------------------------------------------------- overlay
def quote_overlay(path, quote, author, label):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # soft dark band behind the text so it reads on any footage
    shade = Image.new("L", (W, H), 0)
    ImageDraw.Draw(shade).rectangle([0, 620, W, 1300], fill=175)
    shade = shade.filter(ImageFilter.GaussianBlur(160))
    img.putalpha(shade)
    d = ImageDraw.Draw(img, "RGBA")
    size = 84 if len(quote) < 45 else 70 if len(quote) < 80 else 60
    fnt = font("ExtraBold", size)
    lines = wrap(d, quote, fnt, W - 200)
    lh = int(size * 1.25)
    y = 960 - (len(lines) * lh) // 2 - (40 if author else 0)
    small = font("Bold", 30)
    lw = d.textlength(label, font=small)
    d.text(((W - lw) / 2, y - 90), label, font=small, fill=ACCENT + (255,))
    for ln in lines:
        w = d.textlength(ln, font=fnt)
        d.text(((W - w) / 2, y), ln, font=fnt, fill=(255, 255, 255, 255),
               stroke_width=2, stroke_fill=(0, 0, 0, 90))
        y += lh
    if author:
        a = f"— {author}"
        aw = d.textlength(a, font=font("SemiBold", 38))
        d.text(((W - aw) / 2, y + 30), a, font=font("SemiBold", 38), fill=(255, 255, 255, 210))
    hf = font("Black", 30)
    handle = "THE SCROLL CLUB"
    hw = d.textlength(handle, font=hf)
    d.text(((W - hw) / 2, H - 260), handle, font=hf, fill=(255, 255, 255, 170))
    img.save(path)
    return path


# ---------------------------------------------------------------- build
def make(out_path, scene_query=None, day=None):
    """Render today's ambient clip. Returns (video_path, caption)."""
    (query, sound, label), (quote, author), rnd = today_pick(day, scene_query)
    print(f"[ambient] scene={query!r} sound={sound} quote={quote!r}")
    tmp = tempfile.mkdtemp()
    seed = (day or dt.date.today()).toordinal()
    clip, credit = find_footage(query, rnd)
    if clip is None:
        clip = glow_background(os.path.join(tmp, "glow.mp4"), SECONDS + BLEND, seed)
    overlay = quote_overlay(os.path.join(tmp, "quote.png"), quote, author, label)
    wav = os.path.join(tmp, "bed.wav")
    _write_wav(wav, _loop_audio(sound_bed(sound, SECONDS + BLEND, seed), SECONDS))

    D, F = SECONDS, BLEND
    cover = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
             f"fps={FPS},eq=brightness=-0.04:saturation=1.08,format=yuv420p")
    graph = (
        f"[0:v]{cover},split[a][b];"
        f"[a]trim=0:{D},setpts=PTS-STARTPTS[main];"
        f"[b]trim={D}:{D + F},setpts=PTS-STARTPTS,format=yuva420p,"
        f"fade=t=out:st=0:d={F}:alpha=1[tail];"
        f"[main][tail]overlay=eof_action=pass[v0];"
        f"[1:v]format=rgba[q];"  # quote visible from frame 1: works as cover + sound-off hook
        f"[v0][q]overlay=0:0:format=auto,format=yuv420p[v]")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", clip,
           "-loop", "1", "-t", str(D), "-i", overlay, "-i", wav,
           "-filter_complex", graph, "-map", "[v]", "-map", "2:a", "-t", str(D),
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-r", str(FPS),
           "-c:a", "aac", "-b:a", "160k", "-ar", str(SR), "-movflags", "+faststart", out_path]
    subprocess.run(cmd, check=True)
    print(f"[ambient] saved {out_path}")

    who = f" — {author}" if author else ""
    parts = [f"{quote}{who}", ENDINGS[seed % len(ENDINGS)],
             f"Follow @thescrollclub.official for daily calm in your feed.",
             KEYWORDS + "."]
    if credit:
        parts.append(credit)
    parts.append(HASHTAGS)
    return out_path, "\n\n".join(parts)


def long_version(loop_path, minutes, out_path):
    """Repeat the seamless loop for N minutes (for YouTube 'rain sounds' videos)."""
    n = max(1, int(minutes * 60 / SECONDS))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", str(n - 1),
                    "-i", loop_path, "-c", "copy", "-movflags", "+faststart", out_path],
                   check=True)
    print(f"[ambient] saved {minutes}-minute version {out_path}")
    return out_path
