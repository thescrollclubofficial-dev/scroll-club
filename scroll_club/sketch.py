"""Visual-metaphor sketch posts (strategy 25, from a 751K-like @jaozolins post shared in DMs).

One simple pen drawing that turns an idea into an object, a line of text on top,
a line underneath. People save and share them because they "get it" in one look.

What this makes, from the same drawing:
  - a 1080x1350 image post (an extra post right after the 4 PM carousel on sketch days)
  - a 7.5-second Reel where the pen draws it live and the bottom line appears last,
    with a quiet pencil-scratch sound made in code (no music rights needed)

All metaphors below are our own drawings. Add one by writing a function that
returns strokes and labels, then add it to METAPHORS.
"""
import datetime as dt
import math
import os
import random
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw

from .render import W, FPS, font, wrap

TOPIC = "motivation"
LAUNCH = dt.date(2026, 12, 8)
IMG_H = 1350                       # 4:5, the tallest feed image
PAPER = (250, 248, 242)
INK = (28, 30, 38)
BLUE = (40, 90, 210)               # one accent colour, like a second pen
GREY = (150, 150, 158)
HIGHLIGHT = (255, 214, 10)         # brand yellow, used as a highlighter
ART_X, ART_Y, ART_W, ART_H = 90, 330, 900, 700   # drawing box inside the 1080x1350 image
MARKER = "#visualthinking"         # lets the weekly report find these posts


def is_sketch_day(day):
    """Tuesdays and Fridays a sketch is posted as well as the 4 PM carousel."""
    return day >= LAUNCH and day.weekday() in (1, 4)


# ---------------------------------------------------------------- tiny drawing kit
# Everything is in art-box coordinates: x 0..900, y 0..700.
def S(pts, color=INK, width=7, dash=False):
    return {"t": "stroke", "pts": [tuple(map(float, p)) for p in pts], "color": color,
            "width": width, "dash": dash}


def T(x, y, text, size=30, color=INK, hl=False, center=True):
    return {"t": "text", "x": x, "y": y, "text": text, "size": size, "color": color, "hl": hl,
            "center": center}


def circle(cx, cy, r, start=0.0, end=360.0, n=60):
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
            for a in np.linspace(start, end, n)]


def wave_line(x0, x1, y, amp, periods, n=120):
    return [(x, y + amp * math.sin((x - x0) / (x1 - x0) * periods * 2 * math.pi))
            for x in np.linspace(x0, x1, n)]


def _smooth(pts, n=8):
    """Catmull-Rom curve through the points, so a scribble looks like one pen movement."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                    + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in (0, 1)))
    out.append(pts[-1])
    return out


def arrow_head(a, b, size=22):
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    l = (b[0] - size * math.cos(ang - 0.45), b[1] - size * math.sin(ang - 0.45))
    r = (b[0] - size * math.cos(ang + 0.45), b[1] - size * math.sin(ang + 0.45))
    return [l, b, r]


def axes():
    return [S([(60, 40), (60, 640), (860, 640)], width=6), S(arrow_head((60, 640), (60, 40)), width=6),
            S(arrow_head((60, 640), (860, 640)), width=6)]


# ---------------------------------------------------------------- the metaphors
def iceberg(rnd):
    sea = S(wave_line(0, 900, 230, 8, 6), BLUE, 5)
    tip = S([(360, 230), (420, 120), (455, 150), (500, 90), (560, 230)])
    body = S([(340, 236), (230, 360), (190, 500), (280, 640), (450, 690), (640, 620), (720, 470),
              (650, 330), (580, 236)])
    return [sea, tip, body, T(460, 185, "success", 30, BLUE),
            T(330, 330, "failure", 30), T(560, 360, "late nights", 30), T(320, 460, "doubt", 30),
            T(560, 480, "practice", 30), T(440, 580, "starting over", 30)], \
        "WHAT PEOPLE SEE", "VS. WHAT IT TOOK"


def messy_progress(rnd):
    a, b = (90, 620), (820, 90)
    straight = S([a, b], GREY, 5, dash=True)
    pts = [a]
    for i in range(1, 12):
        k = i / 12
        tx, ty = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
        pts.append((tx + rnd.uniform(-60, 60), ty + rnd.uniform(-50, 90)))
        if i in (4, 8):  # a loop where it goes backwards for a while
            cx, cy = pts[-1]
            pts += circle(cx, cy - 26, 26, 90, 450, 24)
    pts.append(b)
    pts = _smooth(pts)
    return [*axes(), straight, S(pts, INK, 7), S(circle(*a, 10), BLUE, 6), S(circle(*b, 10), BLUE, 6),
            T(640, 360, "what you planned", 28, GREY), T(230, 140, "what actually happens", 28, BLUE)], \
        "PROGRESS ISN'T A STRAIGHT LINE", "BUT IT STILL GOES UP"


def batteries(rnd):
    out = []
    for x0, bars, label, col in ((110, 1, "yes to everyone", GREY), (520, 4, "yes to yourself", BLUE)):
        out.append(S([(x0, 170), (x0 + 270, 170), (x0 + 270, 560), (x0, 560), (x0, 170)]))
        out.append(S([(x0 + 95, 170), (x0 + 95, 130), (x0 + 175, 130), (x0 + 175, 170)]))
        for i in range(bars):
            y = 520 - i * 90
            out.append(S([(x0 + 35, y), (x0 + 235, y), (x0 + 235, y - 60), (x0 + 35, y - 60),
                          (x0 + 35, y)], col, 6))
        out.append(T(x0 + 135, 620, label, 30, col))
    return out, "PROTECT YOUR ENERGY", "NOT EVERY YES IS FREE"


def step_mountain(rnd):
    pts, x, y = [], 40, 640
    while x < 450:
        pts += [(x, y), (x + 26, y)]
        x, y = x + 26, y - 26
        pts.append((x, y))
    while x < 860:
        pts += [(x, y), (x + 26, y)]
        x, y = x + 26, y + 26
        pts.append((x, y))
    peak = (450, min(p[1] for p in pts))
    flag = [S([peak, (peak[0], peak[1] - 120)], BLUE, 6),
            S([(peak[0], peak[1] - 120), (peak[0] + 70, peak[1] - 95), (peak[0], peak[1] - 70)], BLUE, 6)]
    return [S(pts), *flag, T(120, 470, "1% a day", 30, BLUE)], \
        "SMALL STEPS", "STILL CLIMB MOUNTAINS"


def roots(rnd):
    out = [S(wave_line(30, 870, 200, 4, 3), INK, 6),
           S([(450, 200), (450, 140)], INK, 6),
           S(circle(480, 130, 28, 180, 400, 30), INK, 5), S(circle(420, 130, 28, -220, 0, 30), INK, 5)]

    def branch(x, y, ang, length, depth):
        if depth == 0 or length < 18:
            return
        x2 = x + length * math.cos(ang)
        y2 = y + length * math.sin(ang)
        out.append(S([(x, y), ((x + x2) / 2 + rnd.uniform(-8, 8), (y + y2) / 2), (x2, y2)],
                     BLUE if depth > 3 else INK, max(3, depth + 1)))
        for d in (-0.5, 0.45):
            branch(x2, y2, ang + d + rnd.uniform(-0.2, 0.2), length * rnd.uniform(0.62, 0.78), depth - 1)

    branch(450, 205, math.pi / 2, 150, 6)
    return out + [T(660, 140, "what people see", 28, GREY)], \
        "GROWTH STARTS", "WHERE NOBODY CAN SEE IT"


def compounding(rnd):
    pts = [(x, 620 - 2.2 * math.exp((x - 70) / 140)) for x in np.linspace(70, 840, 90)]
    pts = [(x, max(60, y)) for x, y in pts]
    return [*axes(), S(pts, BLUE, 8), T(300, 570, "feels like nothing", 28, GREY),
            T(500, 470, "keep going", 28, GREY), T(700, 70, "then it's everything", 28, INK)], \
        "CONSISTENCY IS BORING", "UNTIL IT ISN'T"


def worry_pie(rnd):
    cx, cy, r = 450, 360, 270
    out = [S(circle(cx, cy, r, 0, 360, 90), INK, 7)]
    for a in (0, 300, 335):
        out.append(S([(cx, cy), (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))], INK, 6))
    return out + [T(400, 470, "never happens", 40, BLUE), T(740, 80, "happens, but smaller", 26, GREY),
                  T(810, 300, "you handle it", 26, GREY)], \
        "THE THINGS YOU WORRY ABOUT", "MOSTLY NEVER HAPPEN"


def bow(rnd):
    top, bottom, pull = (560, 80), (560, 640), (250, 360)
    limb = [(560 + 170 * math.sin(t), 360 - 280 * math.cos(t)) for t in np.linspace(0, math.pi, 50)]
    return [S(limb, INK, 9), S([top, pull, bottom], GREY, 4),
            S([pull, (860, 360)], INK, 6), S(arrow_head(pull, (860, 360), 34), INK, 6),
            S([(250, 330), (225, 300)], BLUE, 5), S([(250, 390), (225, 420)], BLUE, 5),
            T(170, 470, "the setback", 30, BLUE)], \
        "WHEN LIFE PULLS YOU BACK", "IT CAN LAUNCH YOU FORWARD"


def motivation_vs_discipline(rnd):
    out = list(axes())
    heights = [480, 330, 140, 380, 90, 240, 60]
    for i, h in enumerate(heights):
        x = 120 + i * 105
        out.append(S([(x, 640), (x, 640 - h), (x + 60, 640 - h), (x + 60, 640)], GREY, 5))
        out.append(T(x + 30, 675, "MTWTFSS"[i], 26, GREY))
    out.append(S([(100, 420), (860, 420)], BLUE, 9))
    return out + [T(760, 372, "discipline", 32, BLUE), T(250, 120, "motivation", 32, GREY)], \
        "MOTIVATION COMES AND GOES", "DISCIPLINE SHOWS UP ANYWAY"


def venn(rnd):
    return [S(circle(330, 330, 230), INK, 7), S(circle(570, 330, 230), BLUE, 7),
            T(230, 330, "what you love", 30), T(670, 330, "what you're", 30, BLUE),
            T(670, 368, "good at", 30, BLUE), T(450, 320, "START", 34, INK, hl=True),
            T(450, 362, "HERE", 34, INK, hl=True)], \
        "DON'T KNOW WHERE TO START?", "START WHERE THESE MEET"


def comfort_zone(rnd):
    figure = [S(circle(200, 300, 22), INK, 5), S([(200, 322), (200, 400)], INK, 5),
              S([(170, 350), (230, 350)], INK, 5), S([(200, 400), (180, 450)], INK, 5),
              S([(200, 400), (220, 450)], INK, 5)]
    star = [(720 + (70 if i % 2 == 0 else 30) * math.cos(math.radians(-90 + 36 * i)),
             230 + (70 if i % 2 == 0 else 30) * math.sin(math.radians(-90 + 36 * i))) for i in range(11)]
    path = [(310, 360), (420, 420), (540, 330), (650, 300)]
    return [S(circle(200, 370, 140), GREY, 6), *figure, S(path, BLUE, 5, dash=True),
            S(arrow_head(path[-2], path[-1]), BLUE, 5), S(star, BLUE, 7),
            T(200, 550, "comfort zone", 30, GREY), T(720, 340, "what you want", 30, BLUE)], \
        "EVERYTHING YOU WANT", "IS ONE STEP OUTSIDE THE CIRCLE"


def two_paths(rnd):
    start = (70, 360)
    easy = [start, (250, 400), (430, 440), (560, 470), (560, 660)]
    hard = [start, (180, 150), (300, 90), (860, 90)]
    return [S(easy, GREY, 7), S(hard, BLUE, 7), S(circle(*start, 12), INK, 6),
            T(330, 470, "easy now", 30, GREY), T(640, 570, "hard later", 30, GREY),
            T(180, 70, "hard now", 30, BLUE), T(640, 140, "easy later", 30, BLUE)], \
        "EASY NOW, HARD LATER", "OR HARD NOW, EASY LATER"


METAPHORS = [iceberg, messy_progress, step_mountain, batteries, roots, compounding,
             motivation_vs_discipline, worry_pie, bow, venn, comfort_zone, two_paths]


def pick(day=None, name=None):
    day = day or dt.date.today()
    if name:
        fn = next((f for f in METAPHORS if f.__name__ == name), None)
        if not fn:
            raise SystemExit(f"Unknown sketch {name!r}. Choose from: " +
                             ", ".join(f.__name__ for f in METAPHORS))
    else:  # walk through the list in order, one per sketch day
        n = sum(1 for i in range((day - LAUNCH).days) if is_sketch_day(LAUNCH + dt.timedelta(days=i)))
        fn = METAPHORS[n % len(METAPHORS)]
    items, top, bottom = fn(random.Random(fn.__name__))
    return fn.__name__, items, top, bottom


# ---------------------------------------------------------------- pen rendering
def _densify(pts, step=5.0):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return out


def _handmade(item, seed):
    """A slight wobble so it looks drawn by hand, not by a computer."""
    rnd = random.Random(seed)
    p1, p2, f1, f2 = rnd.uniform(0, 6), rnd.uniform(0, 6), rnd.uniform(0.01, 0.02), rnd.uniform(0.02, 0.04)
    pts = _densify(item["pts"])
    out, s = [], 0.0
    for i, (x, y) in enumerate(pts):
        if i:
            s += math.dist(pts[i - 1], pts[i])
        out.append((ART_X + x + 1.6 * math.sin(s * f1 + p1), ART_Y + y + 1.6 * math.sin(s * f2 + p2)))
    return out


def _length(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def _draw_stroke(d, pts, item, upto=None):
    if upto is not None:  # partial stroke while the pen is moving
        acc, cut = 0.0, [pts[0]]
        for a, b in zip(pts, pts[1:]):
            acc += math.dist(a, b)
            if acc > upto:
                break
            cut.append(b)
        pts = cut
    if len(pts) < 2:
        return pts[-1]
    w = item["width"]
    if item["dash"]:
        for i in range(0, len(pts) - 1, 6):
            seg = pts[i:i + 4]
            if len(seg) > 1:
                d.line(seg, fill=item["color"], width=w, joint="curve")
    else:
        d.line(pts, fill=item["color"], width=w, joint="curve")
        for x, y in (pts[0], pts[-1]):
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=item["color"])
    return pts[-1]


def _label(d, it, alpha=255):
    f = font("SemiBold" if not it["hl"] else "Black", it["size"])
    tw = d.textlength(it["text"], font=f)
    x = ART_X + it["x"] - (tw / 2 if it["center"] else 0)
    y = ART_Y + it["y"] - it["size"] * 0.6
    if it["hl"]:
        d.rectangle([x - 10, y + it["size"] * 0.25, x + tw + 10, y + it["size"] * 1.15],
                    fill=HIGHLIGHT + (int(alpha * 0.85),))
    d.text((x, y), it["text"], font=f, fill=it["color"] + (alpha,))


def _headline(d, text, y, hl=False, alpha=255):
    f = font("ExtraBold", 58)
    for ln in wrap(d, text, f, W - 180):
        lw = d.textlength(ln, font=f)
        if hl:
            d.rectangle([(W - lw) / 2 - 14, y + 18, (W + lw) / 2 + 14, y + 70],
                        fill=HIGHLIGHT + (int(alpha * 0.9),))
        d.text(((W - lw) / 2, y), ln, font=f, fill=INK + (alpha,))
        y += 72
    return y


_PAPER = {}


def _paper(h):
    if h not in _PAPER:
        _PAPER[h] = _make_paper(h)
    return _PAPER[h].copy()


def _make_paper(h):
    img = Image.new("RGBA", (W, h), PAPER + (255,))
    noise = (np.random.default_rng(3).normal(0, 3.5, (h, W, 1)) * np.ones((1, 1, 3)))
    arr = np.clip(np.asarray(img, np.float32)[..., :3] + noise, 0, 255).astype(np.uint8)
    out = Image.fromarray(arr).convert("RGBA")
    return out


def draw(items, top, bottom, progress=1.0, bottom_alpha=255, h=IMG_H, y_off=0):
    """The whole page at a given drawing progress (0..1). Returns an RGB image."""
    img = _paper(h)
    d = ImageDraw.Draw(img, "RGBA")
    strokes = [(i, _handmade(it, i)) for i, it in enumerate(items) if it["t"] == "stroke"]
    total = sum(_length(p) for _, p in strokes) or 1
    budget = progress * total
    pen = None
    layer = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer, "RGBA")
    last_done = -1
    for i, pts in strokes:
        L = _length(pts)
        if budget <= 0:
            break
        pts = [(x, y + y_off) for x, y in pts]
        pen = _draw_stroke(ld, pts, items[i], None if budget >= L else budget)
        if budget >= L:
            last_done = i
        budget -= L
    img = Image.alpha_composite(img, layer)
    d = ImageDraw.Draw(img, "RGBA")
    for i, it in enumerate(items):  # a label appears once the stroke before it is drawn
        if it["t"] == "text" and (progress >= 1 or i <= last_done + 1):
            _label(d, dict(it, y=it["y"] + y_off), 255)
    _headline(d, top, 150 + y_off)
    if bottom_alpha:
        _headline(d, bottom, ART_Y + ART_H + 60 + y_off, hl=True, alpha=bottom_alpha)
    hf = font("Bold", 26)
    tw = d.textlength("@thescrollclub.official", font=hf)
    d.text(((W - tw) / 2, h - 90 - (y_off and 160)), "@thescrollclub.official", font=hf, fill=GREY)
    if pen and progress < 1:  # the pen tip
        x, y = pen
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=BLUE + (255,))
    return img.convert("RGB")


# ---------------------------------------------------------------- outputs
def make_image(out_path, day=None, name=None):
    name, items, top, bottom = pick(day, name)
    draw(items, top, bottom).save(out_path, quality=93)
    print(f"[sketch] {name}: {out_path}")
    return out_path, caption(top, bottom)


def _scratch(seconds, draw_s, seed=1):
    from .ambient import _noise
    sr = 48000
    n = int(seconds * sr)
    rng = np.random.default_rng(seed)
    x = _noise(n, rng, "pink") * 0.25
    t = np.arange(n) / sr
    env = (t < draw_s) * (0.55 + 0.45 * np.abs(np.sin(t * 9.0)))  # pen strokes
    x = x * env
    pop = (t >= draw_s + 0.35) & (t < draw_s + 0.65)               # soft "ding" for the punchline
    x += pop * np.sin(2 * np.pi * 880 * t) * np.exp(-(t - draw_s - 0.35) * 9) * 0.25
    return (x / (np.abs(x).max() + 1e-9) * 0.4).astype(np.float32), sr


def make_reel(out_path, day=None, name=None, seconds=7.5, draw_s=4.6):
    """The pen draws it; the bottom line pops in last (the payoff)."""
    name, items, top, bottom = pick(day, name)
    tmp = tempfile.mkdtemp()
    wav = os.path.join(tmp, "pen.wav")
    audio, sr = _scratch(seconds, draw_s)
    with wave.open(wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((audio * 32767).astype(np.int16).tobytes())
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x1920", "-r", str(FPS), "-i", "-", "-i", wav,
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out_path]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    frames = int(seconds * FPS)
    cache = {}
    for f in range(frames):
        t = f / FPS
        prog = min(1.0, t / draw_s)
        prog = 1 - (1 - prog) ** 1.6 if prog < 1 else 1.0
        b = 0 if t < draw_s + 0.3 else int(255 * min(1, (t - draw_s - 0.3) / 0.25))
        key = (round(prog, 4), b)
        if key not in cache:
            cache = {key: draw(items, top, bottom, prog, b, h=1920, y_off=285)}
        ff.stdin.write(cache[key].tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    print(f"[sketch] reel {name}: {out_path}")
    return out_path, caption(top, bottom)


def caption(top, bottom):
    from . import growth
    first = f"{top[0] + top[1:].lower()}... {bottom.lower()}."
    cap = growth.caption(TOPIC, first, "Save this for the day you need it, and send it to someone who does.")
    return cap + " " + MARKER
