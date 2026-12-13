"""21 "What if you dug straight down?" depth / scale reel.

From the saved @issac_posts reel (14.5K likes, 5.7K shares): a 3D "what if you kept
digging" explainer with a depth counter going down. Those 3D clips need paid AI video
tools, so this is the free version: the camera scrolls down (or up) a log scale, a big
counter ticks, and each stop is one real record read out by the free voice.

Runs on some "surprising facts" days (see is_depth_day), or any time with
  python make_video.py --pillar depth
Facts must be solid: each stop is a well-known record. Add more scales to SCALES.
"""
import datetime as dt
import math
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw

from . import fx, render, voice
from .render import ACCENT, HANDLE, INK, MUTED, WHITE, W, H, FPS, font, pill, wrap

TOPIC = "surprising facts"
PX = 820          # pixels per factor of 10 on the scale
CY = 860          # where the "you are here" marker sits on screen

SCALES = [
    {"hook": "What if you dug straight down?", "dir": "down",
     "colors": [(0, (104, 78, 52)), (0.25, (84, 66, 56)), (0.6, (52, 44, 46)),
                (0.8, (150, 52, 18)), (1, (255, 170, 40))],
     "stops": [
         (1.8, "1.8 m", "Six feet under", "A typical grave is about 1.8 meters deep."),
         (105, "105 m", "Deepest metro station",
          "Arsenalna station in Kyiv sits 105 meters underground."),
         (2200, "2,200 m", "Deepest known cave",
          "Veryovkina Cave in Georgia goes more than 2,200 meters down."),
         (4000, "4 km", "Deepest mine",
          "Mponeng gold mine in South Africa reaches about 4 kilometers down."),
         (12262, "12,262 m", "Deepest hole ever drilled",
          "The Kola Superdeep Borehole took about 20 years to drill, and it's only 23 centimeters wide."),
         (35000, "35 km", "The crust ends",
          "Around 35 kilometers under the continents, the crust ends and the mantle begins."),
         (6371000, "6,371 km", "The center of the Earth",
          "The center of the Earth is about as hot as the surface of the Sun."),
     ], "question": "Which depth shocked you most?"},
    {"hook": "What if you sank to the bottom of the ocean?", "dir": "down",
     "colors": [(0, (40, 150, 220)), (0.35, (14, 70, 140)), (0.6, (6, 22, 60)), (1, (2, 4, 14))],
     "stops": [
         (40, "40 m", "Scuba limit", "Most recreational scuba divers stop at 40 meters."),
         (214, "214 m", "One breath", "The deepest free dive ever, on a single breath, reached 214 meters."),
         (332, "332 m", "Deepest scuba dive", "The deepest scuba dive ever recorded is about 332 meters."),
         (1000, "1,000 m", "Total darkness", "Below 1,000 meters, no sunlight reaches at all."),
         (2992, "2,992 m", "Deepest-diving mammal",
          "A Cuvier's beaked whale was tracked diving to 2,992 meters."),
         (3800, "3,800 m", "The Titanic", "The Titanic rests about 3,800 meters down."),
         (10900, "10,900 m", "Challenger Deep",
          "The deepest point on Earth, in the Mariana Trench, is about 10,900 meters down."),
     ], "question": "Would you go past 1,000 meters?"},
    {"hook": "What if you kept flying straight up?", "dir": "up",
     "colors": [(0, (120, 190, 255)), (0.35, (50, 100, 190)), (0.55, (14, 26, 70)), (1, (2, 3, 12))],
     "stops": [
         (828, "828 m", "Tallest building", "The Burj Khalifa in Dubai is 828 meters tall."),
         (8849, "8,849 m", "Mount Everest", "The top of Mount Everest is 8,849 meters above sea level."),
         (11000, "11 km", "Passenger jets", "Passenger jets usually cruise around 11 kilometers up."),
         (41400, "41 km", "Highest skydive",
          "In 2014 Alan Eustace jumped from about 41 kilometers up, the highest skydive ever."),
         (100000, "100 km", "Space starts", "At 100 kilometers, the Karman line, space officially begins."),
         (400000, "400 km", "Space station", "The International Space Station circles Earth about 400 kilometers up."),
         (384400000, "384,400 km", "The Moon", "The Moon is about 384,400 kilometers away."),
     ], "question": "How high would you go?"},
    {"hook": "How high can things fly?", "dir": "up",
     "colors": [(0, (120, 190, 255)), (0.35, (50, 100, 190)), (0.6, (14, 26, 70)), (1, (2, 3, 12))],
     "stops": [
         (330, "330 m", "Eiffel Tower", "The top of the Eiffel Tower is about 330 meters up."),
         (2000, "2 km", "Puffy clouds", "Low puffy clouds often start around 2 kilometers up."),
         (8849, "8,849 m", "Mount Everest", "Everest's summit, 8,849 meters. Climbers need bottled oxygen."),
         (11300, "11.3 km", "Highest bird",
          "In 1973 a Ruppell's vulture hit a plane at 11,300 meters, the highest bird ever recorded."),
         (18000, "18 km", "Concorde", "Concorde cruised about 18 kilometers up, high enough to see Earth curve."),
         (35000, "35 km", "Weather balloons", "Weather balloons climb to around 35 kilometers before they pop."),
         (400000, "400 km", "Space station", "And the space station orbits about 400 kilometers up."),
     ], "question": "Which height surprised you?"},
    {"hook": "How deep can animals dive?", "dir": "down",
     "colors": [(0, (40, 150, 220)), (0.35, (14, 70, 140)), (0.6, (6, 22, 60)), (1, (2, 4, 14))],
     "stops": [
         (214, "214 m", "Deepest human", "The deepest a human has gone on one breath is 214 meters."),
         (564, "564 m", "Emperor penguin", "Emperor penguins have been recorded diving to 564 meters."),
         (2000, "2,000 m", "Sperm whale", "Sperm whales hunt giant squid more than 2,000 meters down."),
         (2388, "2,388 m", "Elephant seal", "An elephant seal was tracked at 2,388 meters."),
         (2992, "2,992 m", "Record holder",
          "The record belongs to a Cuvier's beaked whale. 2,992 meters, on one breath."),
         (8336, "8,336 m", "Deepest fish",
          "And the deepest fish ever filmed, a snailfish, was swimming at 8,336 meters."),
     ], "question": "Which animal shocked you?"},
]


def is_depth_day(day_ordinal):
    """Shares the facts days with the fake-fact game: normal, fake, depth, normal, ..."""
    return (day_ordinal // 2) % 3 == 2


def today_scale(day=None, n=None):
    day = day or dt.date.today()
    k = (day.toordinal() // 6) if n is None else n  # n-th time in make_video.CYCLE
    return SCALES[k % len(SCALES)]


def _w(m):
    return math.log10(1 + m)


def _fmt(m):
    if m >= 100000:
        return f"{m / 1000:,.0f} km"
    return f"{m:,.0f} m"


def _color(colors, frac):
    frac = max(0.0, min(1.0, frac))
    for (f0, c0), (f1, c1) in zip(colors, colors[1:]):
        if frac <= f1:
            k = (frac - f0) / max(f1 - f0, 1e-6)
            return tuple(c0[i] + (c1[i] - c0[i]) * k for i in range(3))
    return colors[-1][1]


def _background(sc, cam, wmax, sgn):
    rows = np.arange(H)
    world = cam + (rows - CY) / PX * sgn
    frac = np.clip(world / wmax, 0, 1)
    pal = np.array([_color(sc["colors"], f) for f in np.linspace(0, 1, 256)])
    col = pal[(frac * 255).astype(int)]
    above = world < 0  # sky above the ground / air above the water / ground below the sky
    col[above] = (170, 210, 245) if sc["dir"] == "down" else (60, 120, 60)
    img = np.repeat(col[:, None, :], W, axis=1)
    return Image.fromarray(img.astype(np.uint8)).convert("RGBA")


_SPECKS = {}


def _specks(sc):
    key = sc["hook"]
    if key not in _SPECKS:
        import random
        rng = random.Random(key)
        top = _w(sc["stops"][-1][0]) + 2
        _SPECKS[key] = [(rng.uniform(40, W - 40), rng.uniform(-1, top), rng.uniform(3, 9))
                        for _ in range(int(top * 60))]
    return _SPECKS[key]


def _frame(sc, cam, wmax, sgn, seg, lt, words, progress, cur_m, show_from):
    base = _background(sc, cam, wmax, sgn)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    # drifting specks (bubbles, stones, stars) so the motion is easy to feel
    for x, wy, r in _specks(sc):
        y = CY + (wy - cam) * PX * sgn
        if -10 < y < H + 10:
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 38))
    # ruler: a tick at every power of ten
    fr = font("Bold", 34)
    for p in range(0, 10):
        m = 10 ** p
        y = CY + (_w(m) - cam) * PX * sgn
        if -40 < y < H + 40:
            d.line([0, y, 70, y], fill=(255, 255, 255, 170), width=4)
            d.text((84, y - 18), _fmt(m), font=fr, fill=(255, 255, 255, 170))
    # the stops already reached: dashed line + label
    for i, (m, lab, title, _) in enumerate(sc["stops"]):
        if i > show_from:
            break
        y = CY + (_w(m) - cam) * PX * sgn
        if -80 < y < H + 80:
            for x in range(260, W - 60, 40):
                d.line([x, y, x + 22, y], fill=(255, 214, 10, 200), width=4)
            if i >= show_from - 1:  # label only the newest two, so text never piles up
                pill(d, W - 70 - d.textlength(lab, font=font("Black", 40)) - 44, y - 70, lab,
                     font("Black", 40), ACCENT, INK)
    # dark band behind the header and counter so labels never clash
    for k in range(0, 470, 10):
        d.rectangle([0, k, W, k + 10], fill=(5, 7, 14, int(210 * (1 - k / 470) ** 0.6)))
    # "you are here" marker
    d.polygon([(220, CY - 26), (220, CY + 26), (256, CY)], fill=ACCENT)
    render.draw_header(d, progress, sc["dir"] == "down" and "HOW DEEP?" or "HOW HIGH?")
    # big counter
    cnt = _fmt(cur_m)
    fc = font("Black", 120)
    d.text(((W - d.textlength(cnt, font=fc)) / 2, 300), cnt, font=fc, fill=WHITE,
           stroke_width=8, stroke_fill=INK)
    a = render.ease(lt / 0.35)
    if seg["kind"] == "hook":
        fh = font("Black", 104)
        lines = wrap(d, seg["headline"], fh, W - 160)
        y = 980
        for ln in lines:
            d.text(((W - d.textlength(ln, font=fh)) / 2, y), ln, font=fh, fill=WHITE,
                   stroke_width=8, stroke_fill=INK)
            y += 124
        pill(d, W / 2, y + 30, seg["sub"], font("Bold", 36), ACCENT, INK, anchor_center=True)
    elif seg["kind"] == "stop":
        ft = font("ExtraBold", 74)
        y = 1060 + int((1 - a) * 60)
        for ln in wrap(d, seg["title"].upper(), ft, W - 160)[:2]:
            d.text(((W - d.textlength(ln, font=ft)) / 2, y), ln, font=ft,
                   fill=(255, 255, 255, int(255 * a)), stroke_width=6, stroke_fill=INK)
            y += 90
        render.draw_captions(d, words, lt, y=1420)
    else:
        fo = font("Black", 92)
        y = 1000
        for ln in wrap(d, seg["headline"], fo, W - 160):
            d.text(((W - d.textlength(ln, font=fo)) / 2, y), ln, font=fo, fill=WHITE,
                   stroke_width=8, stroke_fill=INK)
            y += 112
        pill(d, W / 2, y + 30, HANDLE, font("Bold", 44), ACCENT, INK, anchor_center=True)
    return Image.alpha_composite(base, layer)


def segments(sc):
    from . import writer
    label = "SURPRISING FACTS"
    segs = [{"kind": "hook", "voice": sc["hook"], "headline": sc["hook"].upper(),
             "sub": f"{label} #{writer.series_number()}"}]
    for i, (m, lab, title, line) in enumerate(sc["stops"]):
        segs.append({"kind": "stop", "i": i, "m": m, "title": title, "voice": line})
    segs.append({"kind": "outro", "headline": sc["question"].upper(),
                 "voice": sc["question"] + " Tell me in the comments, and follow The Scroll Club."})
    return segs


def make(out_path, day=None, n=None):
    """Render today's scale reel. Returns (video path, caption)."""
    from . import growth
    sc = today_scale(day, n)
    segs = segments(sc)
    audios = [voice.speak(s["voice"]) for s in segs]
    durs = [len(a) / voice.SR for a in audios]
    total = sum(durs)
    starts = np.cumsum([0] + durs)
    timings = [voice.word_timings(s["voice"], dd) for s, dd in zip(segs, durs)]
    print(f"[depth] \"{sc['hook']}\" {len(segs)} segments, {total:.1f}s")

    tmp = tempfile.mkdtemp()
    wav = os.path.join(tmp, "voice.wav")
    # music bed + whoosh on every new stop + louder mix (Dec 12 "reels are boring" fix)
    hits = [starts[i] for i, s in enumerate(segs) if s["kind"] != "hook"]
    render._write_wav(wav, fx.master(np.concatenate(audios), fx.bed(total, hits, voice.SR)))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest", "-movflags", "+faststart",
           out_path]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    sgn = 1 if sc["dir"] == "down" else -1
    ms = [0.0] + [m for m, *_ in sc["stops"]]
    wmax = _w(ms[-1])
    for f in range(int(total * FPS) + 1):
        t = f / FPS
        i = min(int(np.searchsorted(starts, t, side="right") - 1), len(segs) - 1)
        lt = t - starts[i]
        seg = segs[i]
        if seg["kind"] == "hook":
            k, a_m, b_m, show = 0, 0.0, 0.0, -1
        elif seg["kind"] == "stop":
            k = render.ease(lt / 1.1)
            a_m, b_m, show = ms[seg["i"]], ms[seg["i"] + 1], seg["i"]
        else:
            k, a_m, b_m, show = 1, ms[-1], ms[-1], len(sc["stops"])
        cam = _w(a_m) + (_w(b_m) - _w(a_m)) * k
        cur = 10 ** cam - 1
        frame = _frame(sc, cam, wmax, sgn, seg, lt, timings[i], t / total, cur, show)
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg failed")

    q_voice = sc["question"] + " Tell me in the comments."
    detail = "\n".join(f"{lab}: {line}" for _, lab, _, line in sc["stops"])
    cap = growth.caption(TOPIC, sc["hook"], q_voice, detail)
    print(f"[depth] saved {out_path}")
    return out_path, cap
