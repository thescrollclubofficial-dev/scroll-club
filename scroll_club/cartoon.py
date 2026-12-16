"""Code-drawn cartoon reels (strategy 37, from @godofprompt's "history cartoon" skill and
@tonistelk's animation looks, DM'd 16 Dec).

Every character, prop and background is drawn with code as SVG shapes: no image files,
no stock art, no image AI. Look: old hand-inked cartoon, thick uneven black outlines, flat
fills from one locked 8-colour palette, light paper grain, a little line "boil" every other
frame so it feels hand drawn, 12 frames per second.

A cartoon is a dict (written by Claude, see PROMPT, or taken from cartoon_bank.py):
  {"title": "...", "palette": {...},
   "defs": {"elephant": "<g>...</g>", ...},     # cast + props, drawn once, feet at (0, 0)
   "shots": [{"say": "voice line",            # spoken; the shot lasts as long as the line
              "bg": "<svg elements, 1080x1920 stage>",
              "items": [{"use": "elephant", "x": 540, "y": 1500, "s": 1.0, "r": 0, "flip": false,
                         "to": {"x": 600, "s": 1.1, "r": -5},   # where it ends (optional)
                         "bob": 0, "shake": 0}],               # px of bobbing / shaking
              "fg": "<svg drawn on top>",
              "camera": [[cx, cy, zoom], [cx, cy, zoom]]}, ...]}
Captions (2-4 words, bold yellow with a black outline, lower third), the voice and a soft
code-made drum on every cut are added here.
"""
import math
import os
import random
import re
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw

W, H, FPS = 1080, 1920, 24
BOIL = 3  # new line-boil pose every 3 frames (8 a second, like hand-drawn "on threes")
SR = 24000
CAPTION = (244, 197, 67)  # #F4C543

PROMPT = """You are my animation director. Turn this story into a {secs}-second vertical cartoon
(1080x1920) for a family-friendly faceless page. Draw every character, prop and background
with code as SVG shapes. No image files, no fonts, no text in the drawings, no stock art.
Never draw a living person or copy a character from an existing show.

Story: {story}

Style: old hand-inked cartoon. Thick black outlines (stroke="#1b1b1b", stroke-width 8-14,
stroke-linejoin="round"), flat colour fills from ONE locked palette of 8 colours with 2 bright
accents, simple angular shapes, long flat shadows, big shapes that read on a phone.

Plan {shots} shots of 2-4 seconds. Start with a close-up, never a wide shot. Each shot has
one camera move (slow push in, pan, or hold) and one thing that moves.
The "say" lines together tell the story in short spoken sentences (about {words} words in
total): open on the strangest moment, then what they want, what goes wrong, the twist, and
end on one short line. The last shot asks a question people can answer in the comments.

Return ONLY JSON:
{{"title": "under 8 words",
  "question": "the comment question from the last shot",
  "moral": "the lesson in under 12 words",
  "palette": {{"name": "#hex", ... 8}},
  "defs": {{"name": "<g>SVG for one character or prop, centred on x=0, standing on y=0</g>"}},
  "shots": [{{"say": "...", "bg": "<rect .../>...", "items": [{{"use": "name", "x": 540, "y": 1500,
             "s": 1, "r": 0, "flip": false, "to": {{"x": 560}}, "bob": 0, "shake": 0}}],
             "fg": "", "camera": [[540, 960, 1.0], [540, 960, 1.15]]}}]}}"""


# ---------------------------------------------------------------- drawing
def _lerp(a, b, k):
    return a + (b - a) * k


def _ease(k):
    return k * k * (3 - 2 * k)


def _item_svg(it, defs, k, t, seed):
    to = it.get("to") or {}
    e = _ease(k)
    x = _lerp(it.get("x", 540), to.get("x", it.get("x", 540)), e)
    y = _lerp(it.get("y", 1500), to.get("y", it.get("y", 1500)), e)
    s = _lerp(it.get("s", 1.0), to.get("s", it.get("s", 1.0)), e)
    r = _lerp(it.get("r", 0), to.get("r", it.get("r", 0)), e)
    y += -abs(math.sin(t * 6.0)) * it.get("bob", 0)
    sh = it.get("shake", 0)
    if sh:
        x += math.sin(t * 40 + seed) * sh
        r += math.sin(t * 33 + seed) * sh * 0.3
    fx = -1 if it.get("flip") else 1
    use = it.get("use", "")
    sy = sx = 1.0
    if it.get("alive", use in ALIVE or use in defs.get("_alive", "")):  # breathing
        sy = 1 + 0.014 * math.sin(t * 2.3 + seed)
        sx = 1 - 0.006 * math.sin(t * 2.3 + seed)
    if use + "_blink" in defs and (t + seed * 0.9) % 3.1 < 0.13:  # blink now and then
        use += "_blink"
    body = defs.get(use, "")
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({r:.2f}) '
            f'scale({fx * s * sx:.3f},{s * sy:.3f})">{body}</g>')


ALIVE = set()  # character names that breathe (cartoon["defs"]["_alive"] = "name1 name2" also works)


def _air(t, seed=0):
    """Specks of pollen/dust drifting up through the light: the frame never sits still."""
    rnd = random.Random(seed)
    out = []
    for i in range(22):
        x0, y0, sp, r = rnd.uniform(-300, 1380), rnd.uniform(0, 2100), rnd.uniform(18, 45), rnd.uniform(3, 7)
        y = (y0 - t * sp) % 2100 - 90
        x = x0 + math.sin(t * 0.9 + i) * 22
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="#fff6d8" opacity="0.45"/>')
    return "".join(out)


LIGHT = ('<defs><radialGradient id="sun" cx="0.75" cy="0.1" r="0.95">'
         '<stop offset="0" stop-color="#fff3c4" stop-opacity="0.38"/>'
         '<stop offset="0.55" stop-color="#fff3c4" stop-opacity="0.08"/>'
         '<stop offset="1" stop-color="#3b2a1a" stop-opacity="0.22"/></radialGradient></defs>'
         f'<rect width="{W}" height="{H}" fill="url(#sun)"/>')


def frame_svg(cartoon, shot, k, t, boil):
    """The SVG for one frame: k = 0..1 through the shot, t = seconds into the shot."""
    defs = cartoon.get("defs", {})
    cam = shot.get("camera") or [[540, 960, 1.0], [540, 960, 1.0]]
    c0, c1 = cam[0], cam[-1]
    e = _ease(k)
    cx, cy, z = (_lerp(c0[i], c1[i], e) for i in range(3))
    # line boil: the whole drawing shifts by a pixel or two every other frame
    rnd = random.Random(boil)
    bx, by, br = rnd.uniform(-2, 2), rnd.uniform(-2, 2), rnd.uniform(-0.25, 0.25)
    items = "".join(_item_svg(it, defs, k, t, n) for n, it in enumerate(shot.get("items", [])))
    # far layer (sky, clouds, distant hills): moves at 40% of the camera and drifts -> depth
    fz = 1 + (z - 1) * 0.4
    fcx, fcy = 540 + (cx - 540) * 0.4 - t * 14, 960 + (cy - 960) * 0.4
    far = (f'<g transform="translate({W / 2:.1f},{H / 2:.1f}) scale({fz:.3f}) translate({-fcx:.1f},{-fcy:.1f})">'
           f'{shot.get("far", "")}</g>') if shot.get("far") else ""
    air = _air(t + k * 0.01, seed=hash(shot.get("say", "")) % 997) if cartoon.get("air", True) else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<rect width="{W}" height="{H}" fill="{cartoon.get("paper", "#f3e9d2")}"/>{far}'
            f'<g transform="translate({W / 2 + bx:.1f},{H / 2 + by:.1f}) rotate({br:.2f}) scale({z:.3f}) '
            f'translate({-cx:.1f},{-cy:.1f})">'
            f'{shot.get("bg", "")}{items}{shot.get("fg", "")}</g>{air}{LIGHT}</svg>')


def _raster(svg):
    import cairosvg
    from io import BytesIO
    png = cairosvg.svg2png(bytestring=svg.encode("utf-8"), output_width=W, output_height=H)
    return Image.open(BytesIO(png)).convert("RGB")


_GRAIN = None


def _grain(img, n):
    """Light paper grain + a soft vignette, like old print."""
    global _GRAIN
    if _GRAIN is None:
        rng = np.random.default_rng(7)
        g = rng.normal(0, 1, (H // 2 + 8, W // 2 + 8)).astype(np.float32)
        yy, xx = np.mgrid[0:H, 0:W]
        v = ((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2
        _GRAIN = (g, np.clip(1 - 0.35 * v, 0.6, 1)[..., None].astype(np.float32))
    g, vig = _GRAIN
    ox, oy = (n * 3) % 8, (n * 5) % 8
    noise = np.kron(g[oy:oy + H // 2, ox:ox + W // 2], np.ones((2, 2), np.float32))[..., None]
    a = np.asarray(img, np.float32) * vig + noise * 6
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _caption(img, words, hot=None):
    """2-4 words, upper case, black outline; the word being spoken is yellow, the rest white."""
    from .render import font
    if not words:
        return img
    d = ImageDraw.Draw(img)
    words = [w.upper() for w in words]
    text = " ".join(words)
    size = 104
    f = font("Black", size)
    while d.textlength(text, font=f) > W - 140 and size > 56:
        size -= 6
        f = font("Black", size)
    x = (W - d.textlength(text, font=f)) / 2
    y = int(H * 0.70)
    sw = max(7, size // 10)
    for i, w in enumerate(words):
        d.text((x + 6, y + 8), w, font=f, fill=(20, 20, 20), stroke_width=sw, stroke_fill=(20, 20, 20))
        d.text((x, y), w, font=f, fill=CAPTION if hot is None or i == hot else (255, 255, 255),
               stroke_width=sw, stroke_fill=(20, 20, 20))
        x += d.textlength(w + " ", font=f)
    return img


def _chunks(words, n=3):
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= n or w[-1] in ".,?!;:":
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


# ---------------------------------------------------------------- sound
def drum(sr=SR):
    """A soft, code-made drum hit (low sine thump + a little noise)."""
    n = int(0.35 * sr)
    t = np.arange(n) / sr
    f = 90 * np.exp(-t * 9) + 45
    body = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 11)
    click = np.random.default_rng(3).normal(0, 1, n) * np.exp(-t * 60) * 0.15
    return ((body + click) * 0.35).astype(np.float32)


def music(n, sr=SR, seed=0):
    """A soft storybook bed made in code: warm pad chords + music-box notes, no samples."""
    t = np.arange(n) / sr
    chords = [(220.0, 277.18, 329.63), (196.0, 246.94, 293.66), (174.61, 220.0, 261.63), (196.0, 246.94, 329.63)]
    bar = 4.0
    out = np.zeros(n, np.float32)
    for i in range(int(n / sr / bar) + 1):
        a, b = int(i * bar * sr), min(n, int((i + 1) * bar * sr + 0.5 * sr))
        if a >= n:
            break
        tt = t[a:b] - i * bar
        env = np.minimum(1, tt / 0.8) * np.minimum(1, np.maximum(0, (bar + 0.5 - tt) / 0.8))
        for f in chords[i % 4]:
            out[a:b] += (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * env * 0.05
    rnd = random.Random(seed)
    scale = [523.25, 587.33, 659.25, 783.99, 880.0]
    for j in range(int(n / sr / 0.5)):  # a music-box note on most half-beats
        if rnd.random() < 0.45:
            continue
        a = int(j * 0.5 * sr)
        b = min(n, a + int(1.2 * sr))
        tt = t[a:b] - j * 0.5
        f = rnd.choice(scale)
        out[a:b] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 4) * 0.06
    return out.astype(np.float32)


def _speak(text):
    from . import voice
    return voice.speak(text)


# ---------------------------------------------------------------- render
def render(cartoon, out_path, speak=None, min_shot=1.8):
    """Draw every frame, add voice, captions and drums, and write an MP4."""
    speak = speak or _speak
    shots = cartoon["shots"]
    clips = []
    for sh in shots:
        a = speak(sh["say"]) if sh.get("say") else np.zeros(int(min_shot * SR), np.float32)
        if len(a) < min_shot * SR:
            a = np.concatenate([a, np.zeros(int(min_shot * SR) - len(a), np.float32)])
        clips.append(a)
    total = sum(len(c) for c in clips)
    mix = np.zeros(total + SR, np.float32)
    hit = drum()
    pos = 0
    tmp = tempfile.mkdtemp(prefix="cartoon-")
    n = 0
    from .voice import word_timings
    for sh, a in zip(shots, clips):
        mix[pos:pos + len(a)] += a
        mix[pos:pos + len(hit)] += hit
        dur = len(a) / SR
        words = word_timings(sh.get("say", ""), dur) if sh.get("say") else []
        groups = _chunks([w for w, _, _ in words])
        starts, i = [], 0
        for g in groups:
            starts.append(words[i][1])
            i += len(g)
        frames = max(1, int(round(dur * FPS)))
        for f in range(frames):
            t = f / FPS
            k = f / max(1, frames - 1)
            img = _raster(frame_svg(cartoon, sh, k, t, boil=n // BOIL))
            img = _grain(img, n // BOIL)
            gi = max([j for j, s in enumerate(starts) if s <= t] or [0])
            spoken = [j for j, (_, s, _) in enumerate(words) if s <= t]
            hot = (spoken[-1] - sum(len(g) for g in groups[:gi])) if spoken else 0
            img = _caption(img, groups[gi] if groups else [], hot)
            img.save(os.path.join(tmp, f"f{n:05d}.png"))
            n += 1
        pos += len(a)
    voice_env = np.convolve(np.abs(mix), np.ones(2400) / 2400, mode="same")
    bed = music(len(mix))
    duck = 1 - 0.55 * np.clip(voice_env / (voice_env.max() or 1) * 4, 0, 1)  # music dips under the voice
    mix = mix + bed * duck
    peak = float(np.max(np.abs(mix))) or 1.0
    mix = np.tanh(mix / peak * 1.3).astype(np.float32) * 0.92
    import soundfile as sf
    wav = os.path.join(tmp, "audio.wav")
    sf.write(wav, mix[:pos + SR // 2], SR)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
                    "-i", os.path.join(tmp, "f%05d.png"), "-i", wav,
                    "-c:v", "libx264", "-preset", "slow", "-tune", "animation", "-crf", "15",
                    "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", out_path], check=True)
    print(f"[cartoon] {n} frames, {pos / SR:.1f}s -> {out_path}")
    return out_path


def contact_sheet(cartoon, out_path, cols=5):
    """One still per shot in a numbered grid (the 'show one still per shot' step)."""
    shots = cartoon["shots"]
    tw, th = 216, 384
    rows = math.ceil(len(shots) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), "white")
    for i, sh in enumerate(shots):
        img = _grain(_raster(frame_svg(cartoon, sh, 0.5, 1.0, boil=i)), i)
        img = _caption(img, sh.get("say", "").split()[:3], 0)
        sheet.paste(img.resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
    sheet.save(out_path)
    return out_path


# ---------------------------------------------------------------- writing
DRAW_MODEL = os.environ.get("CARTOON_MODEL", "claude-sonnet-5-5")  # drawing needs more than Haiku


def _draw_call(prompt):
    """One streamed Claude call (a full cartoon is long: minutes of output). Returns the JSON."""
    import json
    import requests
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    body = {"model": DRAW_MODEL, "max_tokens": 32000, "stream": True,
            "output_config": {"effort": "medium"},
            "messages": [{"role": "user", "content": prompt}]}
    r = requests.post("https://api.anthropic.com/v1/messages", stream=True, timeout=(30, 300),
                      headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                               "content-type": "application/json"}, json=body)
    r.raise_for_status()
    text, stop = [], None
    for line in r.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data:"):
            continue
        ev = json.loads(line[5:])
        if ev.get("type") == "content_block_delta" and ev["delta"].get("type") == "text_delta":
            text.append(ev["delta"]["text"])
        elif ev.get("type") == "message_delta":
            stop = ev["delta"].get("stop_reason")
        elif ev.get("type") == "error":
            raise RuntimeError(ev.get("error"))
    text = "".join(text)
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError(f"no JSON in reply (stop_reason={stop})")
    return json.loads(m.group(0))


def write(story, secs=35, shots=11):
    """Claude draws a new cartoon for this story (needs ANTHROPIC_API_KEY); None if it can't."""
    try:
        data = _draw_call(PROMPT.format(secs=secs, story=story, shots=shots, words=int(secs * 2.4)))
    except Exception as e:
        print(f"[cartoon] Claude failed ({str(e)[:300]})")
        return None
    if not data or not data.get("shots") or not data.get("defs"):
        return None
    for sh in data["shots"]:  # never let a drawing smuggle in text, images or scripts
        for key in ("bg", "fg"):
            sh[key] = _clean(sh.get(key, ""))
        sh["items"] = [it for it in sh.get("items", []) if it.get("use") in data["defs"]]
    data["defs"] = {k: _clean(v) for k, v in data["defs"].items()}
    return data if valid(data) else None


def valid(cartoon):
    """Every shot must draw (start, middle, end) and the voice lines must tell a story."""
    shots = cartoon.get("shots") or []
    if not 6 <= len(shots) <= 16 or sum(len(s.get("say", "").split()) for s in shots) < 40:
        print(f"[cartoon] rejected: {len(shots)} shots / too few words")
        return False
    try:
        for sh in shots:
            for k in (0.0, 0.5, 1.0):
                img = _raster(frame_svg(cartoon, sh, k, k * 2, boil=0))
                if np.asarray(img.convert("L")).std() < 8:  # blank or one flat colour
                    raise ValueError("an empty frame")
    except Exception as e:
        print(f"[cartoon] rejected: a shot doesn't draw ({str(e)[:200]})")
        return False
    return True


# ---------------------------------------------------------------- one a day
START = __import__("datetime").date(2026, 12, 17)  # first daily cartoon Reel (user: "every day")
TAGS = "#animation #3danimation #lifelessons #moralstory #storytime"


def _parable_text(p):
    hook, beats, (pay_h, pay_v), question, _ = p
    return " ".join([hook] + [v for _, v in beats] + [pay_h + ".", pay_v, "Ask: " + question])


def _posted(title):
    from . import history
    t = (title or "").strip().lower()
    return bool(t) and any(t in (p.get("caption") or "").lower() for p in history.posts())


def pick(n, fresh=False):
    """Today's cartoon: the hand-drawn bank first, then the parables, then new fables Claude
    chooses. Skips anything already posted. Returns a cartoon dict or None."""
    from . import story
    from .cartoon_bank import CARTOONS
    for c in ([] if fresh else CARTOONS):  # fresh=True: test a new Claude drawing
        if not _posted(c["title"]):
            return c
    parables = [p for p in story.PARABLES if p[4] != "elephant"]
    order = parables[n % len(parables):] + parables[:n % len(parables)] if n < 3 * len(parables) else []
    tries = 0
    for p in order:
        if tries >= 2:
            break
        if _posted(p[0]) or _posted(p[2][0]):
            continue
        tries += 1
        c = write(_parable_text(p))
        if c and not _posted(c["title"]):
            return c
    from . import history
    seen = "; ".join((p.get("caption") or "").split("\n")[0][:60] for p in history.posts()[:120])
    for _ in range(2):
        c = write("Pick a well-known public-domain moral fable or folk tale (Aesop, Panchatantra, "
                  "Jataka, Zen or a world folk tale) that is NOT one of these past posts: " + seen +
                  ". Retell it in your own words.")
        if c and not _posted(c["title"]):
            return c
    return None


def caption(c):
    q = c.get("question") or (c["shots"][-1].get("say") if c.get("shots") else "")
    lines = [c["title"].strip().rstrip(".") + " \u2728"]
    if c.get("moral"):
        lines.append(c["moral"].strip())
    lines += [q.strip(), "A new animated story every day. Follow @thescrollclub.official", TAGS]
    return "\n\n".join(l for l in lines if l)


def daily(out_dir, n=0, fresh=False):
    """Make today's cartoon Reel. Returns (video, caption, sheet) or None."""
    c = pick(n, fresh)
    if not c:
        print("::warning::No cartoon today (Claude couldn't draw a good one).")
        return None
    import datetime as _dt
    stem = os.path.join(out_dir, f"{_dt.date.today().isoformat()}-cartoon")
    sheet = contact_sheet(c, stem + "-shots.jpg")
    video = render(c, stem + ".mp4")
    import json
    with open(stem + ".json", "w") as f:
        json.dump(c, f)
    cap = caption(c)
    with open(stem + "-caption.txt", "w") as f:
        f.write(cap)
    print("\nCAPTION:\n" + cap)
    return video, cap, sheet


def _clean(svg):
    svg = re.sub(r"<\s*(script|image|foreignObject|text|style)[\s\S]*?(/>|</\s*\1\s*>)", "", svg or "", flags=re.I)
    return re.sub(r"\son\w+\s*=\s*\"[^\"]*\"", "", svg)
