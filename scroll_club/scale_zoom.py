"""Scale-zoom reel: the camera never stops moving.

Built from what actually got views on the page (Dec 12): the two journey reels
("What if you dug straight down?" 132 views, sketch metaphor 131) beat every
text-over-background reel (2-30 views). So this format keeps the screen moving
the whole time: objects stand side by side at true scale and the camera zooms
out from one to the next, with a size counter, a whoosh on every new object and
a low music bed that rises to the end.

  python -c "from scroll_club import scale_zoom; scale_zoom.make('out.mp4')"
"""
import math
import os
import random
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import fx, render, voice
from .render import HANDLE, INK, WHITE, W, H, FPS, font, pill, wrap

ACCENT = (255, 214, 10)
TOPIC = "surprising facts"
GROUND = 1330          # screen y of the ground line
FILL = 0.42            # the current object fills this share of the screen height

# Each object: (name, width m, height m, shape, colour, line read out).
# Sizes are well-known values (rounded): keep every fact solid. One set per reel, in turn
# (make_video.CYCLE passes n). Objects must go steadily bigger (zoom out) or smaller (zoom in).
SCALES = [{
    "hook": "How small are you, really?",
    "objects": [
        ("Ant", 0.005, 0.002, "ant", (40, 30, 26), "This is an ant. About five millimeters long."),
        ("You", 0.45, 1.7, "human", ACCENT, "This is you. Hundreds of times longer than that ant."),
        ("Blue whale", 30, 5, "whale", (70, 120, 190),
         "A blue whale is thirty meters. The biggest animal that has ever lived."),
        ("Statue of Liberty", 20, 93, "statue", (90, 170, 140),
         "The Statue of Liberty, ninety three meters with her base."),
        ("Burj Khalifa", 80, 828, "tower", (190, 200, 215),
         "The Burj Khalifa. Eight hundred twenty eight meters. Nine statues stacked up."),
        ("Mount Everest", 20000, 8849, "mountain", (120, 110, 105),
         "Mount Everest, almost nine kilometers into the sky."),
        ("Earth", 12742000, 12742000, "earth", (40, 110, 200),
         "And Everest is just a wrinkle on Earth."),
        ("Jupiter", 139820000, 139820000, "jupiter", (210, 150, 100),
         "Eleven Earths fit across Jupiter."),
        ("The Sun", 1392700000, 1392700000, "sun", (255, 200, 60),
         "And about ten Jupiters fit across the Sun."),
    ],
    "outro": "Still feel big?",
}, {
    "hook": "How big are the planets, really?",
    "objects": [
        ("The Moon", 3474000, 3474000, "ball", (190, 190, 195),
         "The Moon is only about a quarter as wide as Earth."),
        ("Mars", 6779000, 6779000, "ball", (200, 90, 50), "Mars is about half as wide as Earth."),
        ("Earth", 12742000, 12742000, "earth", (40, 110, 200), "Here is home. Twelve thousand kilometers across."),
        ("Neptune", 49244000, 49244000, "ball", (60, 90, 220), "Neptune, almost four Earths across."),
        ("Saturn", 116460000, 116460000, "saturn", (220, 190, 130),
         "Saturn is more than nine Earths across, and that's without the rings."),
        ("Jupiter", 139820000, 139820000, "jupiter", (210, 150, 100), "Jupiter, eleven Earths across."),
        ("The Sun", 1392700000, 1392700000, "sun", (255, 200, 60),
         "And the Sun is one hundred nine Earths across."),
    ],
    "outro": "Which one surprised you?", "bg": "space",
}, {
    "hook": "How big do living things get?",
    "objects": [
        ("Ant", 0.005, 0.002, "ant", (40, 30, 26), "An ant. Five millimeters."),
        ("Mouse", 0.08, 0.035, "blob", (150, 140, 135), "A house mouse. About eight centimeters, without the tail."),
        ("You", 0.45, 1.7, "human", ACCENT, "You. About one point seven meters."),
        ("Giraffe", 2.5, 5.5, "giraffe", (220, 170, 80), "A giraffe can stand five and a half meters tall."),
        ("T. rex", 12, 4, "blob", (90, 120, 70), "A T rex was about twelve meters long."),
        ("Blue whale", 30, 5, "whale", (70, 120, 190), "The blue whale. Thirty meters. Bigger than any dinosaur."),
        ("Hyperion", 20, 116, "tree", (40, 120, 60),
         "And the tallest living tree, a redwood called Hyperion, is one hundred sixteen meters."),
    ],
    "outro": "Did you expect the tree?",
}, {
    "hook": "How tall can we build?",
    "objects": [
        ("You", 0.45, 1.7, "human", ACCENT, "Start with you."),
        ("House", 10, 8, "house", (200, 120, 90), "A two story house is about eight meters."),
        ("Big Ben", 15, 96, "box", (180, 150, 100), "Big Ben's tower in London is ninety six meters."),
        ("Great Pyramid", 230, 139, "pyramid", (210, 180, 120),
         "The Great Pyramid of Giza. Still one hundred thirty nine meters after four and a half thousand years."),
        ("Eiffel Tower", 125, 330, "tower", (140, 110, 90), "The Eiffel Tower, three hundred thirty meters."),
        ("Empire State", 60, 443, "box", (170, 175, 190),
         "The Empire State Building, four hundred forty three meters with its antenna."),
        ("Burj Khalifa", 80, 828, "tower", (190, 200, 215),
         "The Burj Khalifa, eight hundred twenty eight meters. Still the tallest building on Earth."),
        ("Mount Everest", 20000, 8849, "mountain", (120, 110, 105),
         "Stack ten Burj Khalifas and you still don't reach the top of Everest."),
    ],
    "outro": "Would you go to the top?",
}, {
    "hook": "How small can things get?",
    "objects": [
        ("You", 0.45, 1.7, "human", ACCENT, "This is you."),
        ("Grain of rice", 0.006, 0.0025, "ball", (240, 235, 220), "A grain of rice. About six millimeters."),
        ("Grain of sand", 0.0005, 0.0005, "ball", (220, 190, 130), "A grain of sand. Around half a millimeter."),
        ("Human hair", 0.00007, 0.0006, "box", (90, 60, 40),
         "A human hair is about seventy micrometers wide. Seven of them side by side make half a millimeter."),
        ("Red blood cell", 0.000007, 0.000002, "ball", (210, 40, 50),
         "A red blood cell. Seven micrometers. You have trillions of them."),
        ("Bacterium", 0.000002, 0.0000006, "blob", (90, 200, 120),
         "A typical bacterium is about two micrometers long."),
        ("Virus", 0.0000001, 0.0000001, "virus", (230, 90, 160),
         "And a flu virus is about one hundred nanometers. Twenty fit across one bacterium."),
    ],
    "outro": "Still feel small?", "bg": "micro",
}]


def _fmt(m):
    if m < 1e-6:
        return f"{m * 1e9:,.0f} nm"
    if m < 1e-3:
        return f"{m * 1e6:,.0f} " + chr(181) + "m"
    if m < 0.01:
        return f"{m * 1000:.1f} mm".replace(".0 mm", " mm")
    if m < 1:
        return f"{m * 100:.0f} cm"
    if m < 1000:
        return f"{m:,.1f} m".replace(".0 m", " m")
    return f"{m / 1000:,.0f} km"


def _ppm(obj):
    """Pixels per meter that frames this object nicely."""
    _, w, h, *_ = obj
    return min(FILL * H / h, 0.62 * W / w)


def _lerp(a, b, k):
    return a + (b - a) * k


def _shape(d, kind, x0, x1, y_ground, h, color, alpha=255):
    """Draw one object with its bottom-left at (x0, ground) and right edge x1."""
    w = x1 - x0
    top = y_ground - h
    c = color + (alpha,)
    if w < 1.2 and h < 1.2:
        return
    if kind == "ant":
        lw = max(1, int(h * 0.12))
        body_top = y_ground - h * 0.75
        for k in (0.3, 0.5, 0.7):  # legs
            cx = x0 + w * k
            d.line([cx, body_top + h * 0.3, cx - w * 0.12, y_ground], fill=c, width=lw)
            d.line([cx, body_top + h * 0.3, cx + w * 0.12, y_ground], fill=c, width=lw)
        d.ellipse([x0, body_top, x0 + w * 0.45, y_ground - h * 0.1], fill=c)           # abdomen
        d.ellipse([x0 + w * 0.42, body_top + h * 0.12, x0 + w * 0.68, y_ground - h * 0.22], fill=c)
        d.ellipse([x0 + w * 0.68, body_top + h * 0.02, x1, y_ground - h * 0.2], fill=c)  # head
        d.line([x1 - w * 0.08, body_top + h * 0.1, x1 + w * 0.08, top - h * 0.1], fill=c, width=lw)
    elif kind == "human":
        hr = w * 0.28
        d.ellipse([x0 + w / 2 - hr, top, x0 + w / 2 + hr, top + 2 * hr], fill=c)
        d.rounded_rectangle([x0 + w * 0.15, top + 2.2 * hr, x1 - w * 0.15, y_ground],
                            radius=max(1, w * 0.25), fill=c)
    elif kind == "whale":
        d.ellipse([x0, top, x0 + w * 0.85, y_ground], fill=c)
        d.polygon([(x0 + w * 0.8, top + h * 0.5), (x1, top), (x1, y_ground)], fill=c)
        d.ellipse([x0 + w * 0.12, top + h * 0.3, x0 + w * 0.12 + h * 0.12, top + h * 0.42],
                  fill=(255, 255, 255, alpha))
    elif kind == "statue":
        d.rectangle([x0, y_ground - h * 0.5, x1, y_ground], fill=(150, 140, 120, alpha))
        d.polygon([(x0 + w * 0.3, y_ground - h * 0.5), (x1 - w * 0.3, y_ground - h * 0.5),
                   (x0 + w * 0.55, top + h * 0.12), (x0 + w * 0.45, top + h * 0.12)], fill=c)
        d.line([x0 + w * 0.62, top + h * 0.25, x0 + w * 0.72, top], fill=c, width=max(1, int(w * 0.08)))
        d.ellipse([x0 + w * 0.66, top - w * 0.1, x0 + w * 0.8, top + w * 0.04], fill=ACCENT + (alpha,))
    elif kind == "tower":
        d.polygon([(x0, y_ground), (x1, y_ground), (x0 + w * 0.55, top + h * 0.2),
                   (x0 + w * 0.5, top), (x0 + w * 0.45, top + h * 0.2)], fill=c)
    elif kind == "mountain":
        d.polygon([(x0, y_ground), (x1, y_ground), (x0 + w * 0.5, top)], fill=c)
        d.polygon([(x0 + w * 0.5, top), (x0 + w * 0.39, top + h * 0.22), (x0 + w * 0.46, top + h * 0.18),
                   (x0 + w * 0.52, top + h * 0.25), (x0 + w * 0.61, top + h * 0.22)],
                  fill=(245, 248, 255, alpha))
    elif kind in ("earth", "jupiter", "sun", "ball", "saturn", "virus"):
        box = [x0, top, x1, y_ground]
        d.ellipse(box, fill=c)
        if kind == "earth":
            for (a, b, s) in ((0.25, 0.3, 0.22), (0.55, 0.55, 0.28), (0.35, 0.72, 0.15)):
                d.ellipse([x0 + w * (a - s / 2), top + h * (b - s / 2), x0 + w * (a + s / 2),
                           top + h * (b + s / 2)], fill=(60, 160, 80, alpha))
        if kind == "jupiter":
            for b in (0.3, 0.45, 0.62, 0.75):
                half = math.sqrt(max(0, 0.25 - (b - 0.5) ** 2)) * w
                d.rectangle([x0 + w / 2 - half, top + h * b, x0 + w / 2 + half, top + h * (b + 0.05)],
                            fill=(170, 105, 70, alpha))
        if kind == "saturn":
            d.ellipse([x0 - w * 0.35, top + h * 0.42, x1 + w * 0.35, top + h * 0.58],
                      outline=(235, 215, 165, alpha), width=max(1, int(h * 0.03)))
        if kind == "virus":
            for a_ in range(12):
                ang = a_ * math.pi / 6
                cx, cy, r = x0 + w / 2, top + h / 2, w / 2
                d.line([cx + r * math.cos(ang), cy + r * math.sin(ang), cx + r * 1.3 * math.cos(ang),
                        cy + r * 1.3 * math.sin(ang)], fill=c, width=max(1, int(w * 0.05)))
    elif kind == "blob":   # simple animal / cell: body + head
        d.ellipse([x0, top + h * 0.15, x0 + w * 0.8, y_ground], fill=c)
        d.ellipse([x0 + w * 0.68, top, x1, top + h * 0.6], fill=c)
    elif kind == "giraffe":
        d.ellipse([x0, y_ground - h * 0.55, x0 + w * 0.75, y_ground - h * 0.3], fill=c)
        for k in (0.1, 0.6):
            d.rectangle([x0 + w * k, y_ground - h * 0.35, x0 + w * (k + 0.08), y_ground], fill=c)
        d.polygon([(x0 + w * 0.55, y_ground - h * 0.5), (x0 + w * 0.7, y_ground - h * 0.5),
                   (x1 - w * 0.08, top + h * 0.08), (x1 - w * 0.2, top + h * 0.08)], fill=c)
        d.ellipse([x1 - w * 0.3, top, x1, top + h * 0.12], fill=c)
    elif kind == "tree":
        d.rectangle([x0 + w * 0.42, top + h * 0.3, x0 + w * 0.58, y_ground], fill=(110, 70, 40, alpha))
        d.polygon([(x0, top + h * 0.75), (x1, top + h * 0.75), (x0 + w * 0.5, top)], fill=c)
    elif kind == "house":
        d.rectangle([x0, top + h * 0.45, x1, y_ground], fill=(235, 225, 205, alpha))
        d.polygon([(x0 - w * 0.05, top + h * 0.47), (x1 + w * 0.05, top + h * 0.47), (x0 + w / 2, top)], fill=c)
    elif kind == "box":
        d.rectangle([x0, top + h * 0.06, x1, y_ground], fill=c)
        d.polygon([(x0 + w * 0.3, top + h * 0.06), (x1 - w * 0.3, top + h * 0.06), (x0 + w / 2, top)], fill=c)
    elif kind == "pyramid":
        d.polygon([(x0, y_ground), (x1, y_ground), (x0 + w / 2, top)], fill=c)
        d.polygon([(x0 + w / 2, top), (x1, y_ground), (x0 + w * 0.62, y_ground)],
                  fill=(170, 140, 90, alpha))


def _stars(seed=3):
    rng = random.Random(seed)
    return [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1, 3.2), rng.uniform(0.3, 1))
            for _ in range(260)]


STARS = _stars()


def _sky(space, micro=False):
    """Blend from a daytime-blue gradient to black space (0..1); micro = microscope teal."""
    y = np.linspace(0, 1, H)[:, None]
    if micro:
        col = np.array([8, 40, 48.]) * (1 - y) + np.array([20, 80, 90.]) * y
        img = np.repeat(col[:, None, :], W, axis=1)
        return Image.fromarray(img.astype(np.uint8)).convert("RGBA")
    day_top, day_bot = np.array([70, 140, 220.]), np.array([185, 220, 245.])
    sp_top, sp_bot = np.array([4, 6, 16.]), np.array([12, 14, 34.])
    top = _lerp(day_top, sp_top, space)
    bot = _lerp(day_bot, sp_bot, space)
    col = top * (1 - y) + bot * y
    img = np.repeat(col[:, None, :], W, axis=1)
    return Image.fromarray(img.astype(np.uint8)).convert("RGBA")


def make(out_path, n=0):
    """Render scale set n (wraps around). Returns (video path, caption)."""
    from . import growth
    sc = SCALES[(n or 0) % len(SCALES)]
    sgn = 1 if objs_grow(sc) else -1
    objs = sc["objects"]
    segs = [{"kind": "hook", "voice": sc["hook"]}]
    segs += [{"kind": "obj", "i": i, "voice": o[5]} for i, o in enumerate(objs)]
    segs.append({"kind": "outro", "voice": sc["outro"] + " Follow The Scroll Club for more."})
    audios = [voice.speak(s["voice"]) for s in segs]
    durs = [len(a) / voice.SR for a in audios]
    total = sum(durs)
    starts = np.cumsum([0] + durs)
    timings = [voice.word_timings(s["voice"], dd) for s, dd in zip(segs, durs)]
    print(f"[scale] {len(segs)} segments, {total:.1f}s")

    # world x of each object's left edge (side by side, small gap)
    xs = [0.0]
    for o in objs[:-1]:
        xs.append(xs[-1] + o[1] * 1.15)

    def cam_for(i):
        o = objs[i]
        return math.log(_ppm(o)), xs[i] + o[1] / 2

    hits = [starts[s_i] for s_i in range(1, len(objs) + 1)]
    mix = fx.master(np.concatenate(audios), fx.bed(total, hits, voice.SR))
    tmp = tempfile.mkdtemp()
    wav = os.path.join(tmp, "a.wav")
    render._write_wav(wav, mix)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest", "-movflags", "+faststart",
           out_path]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    bg = sc.get("bg", "earth")
    space_from = 0 if bg == "space" else next(
        (i for i, o in enumerate(objs) if o[3] == "earth"), len(objs) + 1)
    for f in range(int(total * FPS) + 1):
        t = f / FPS
        si = min(int(np.searchsorted(starts, t, side="right") - 1), len(segs) - 1)
        lt = t - starts[si]
        seg = segs[si]
        if seg["kind"] == "hook":
            # start zoomed IN on the ant and slowly push in: motion from frame one
            lp, cx = cam_for(0)
            lp += 0.25 * sgn * (lt / durs[0])
            cur_i, k = 0, 1.0
        elif seg["kind"] == "obj":
            i = seg["i"]
            a_lp, a_cx = cam_for(max(0, i - 1))
            b_lp, b_cx = cam_for(i)
            k = render.ease(lt / 1.2) if i else 1.0
            lp = _lerp(a_lp, b_lp, k) - 0.06 * sgn * (lt / durs[si])   # keep drifting
            # move the centre in screen space so nothing jumps off screen
            # move the anchor (new object's left edge) in screen space so nothing jumps
            pa, pb = math.exp(a_lp), math.exp(b_lp)
            sa = W / 2 + (xs[i] - a_cx) * pa
            sb = W / 2 + (xs[i] - b_cx) * pb
            cx = xs[i] - (_lerp(sa, sb, k) - W / 2) / math.exp(lp)
            cur_i = i
        else:
            lp, cx = cam_for(len(objs) - 1)
            lp -= (0.35 if sgn > 0 else 0.12) * sgn * render.ease(lt / durs[si])
            cur_i, k = len(objs) - 1, 1.0
        ppm = math.exp(lp)
        if bg == "space" or (space_from < len(objs) and (cur_i > space_from or seg["kind"] == "outro")):
            space = 1.0
        elif cur_i == space_from:
            space = k
        else:
            space = 0.0
        base = _sky(space, micro=bg == "micro")
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer, "RGBA")
        if space > 0:
            for sx, sy, r, b in STARS:
                yy = (sy + t * 6 * r) % H
                d.ellipse([sx - r, yy - r, sx + r, yy + r], fill=(255, 255, 255, int(200 * b * space)))
        # ground (fades out in space)
        if bg == "micro":
            d.rectangle([0, GROUND, W, H], fill=(6, 26, 32, 255))
            d.line([0, GROUND, W, GROUND], fill=(120, 220, 230, 120), width=3)
        elif space < 1:
            d.rectangle([0, GROUND, W, H], fill=(52, 64, 40, int(255 * (1 - space))))
        for j, o in enumerate(objs):
            if j > cur_i + (1 if seg["kind"] == "obj" and k < 1 else 0) and j != cur_i:
                continue
            x0 = W / 2 + (xs[j] - cx) * ppm
            x1 = W / 2 + (xs[j] + o[1] - cx) * ppm
            if x1 < -50 or x0 > W + 50:
                continue
            _shape(d, o[3], x0, x1, GROUND, o[2] * ppm, o[4])
            if j == cur_i and o[2] * ppm > 40 and seg["kind"] != "outro":
                lab = o[0].upper()
                fl = font("Black", 46)
                lw = d.textlength(lab, font=fl) + 44
                lx = max(30, min(W - lw - 30, (x0 + x1) / 2 - lw / 2))
                ly = max(430, GROUND - o[2] * ppm - 90)
                a = render.ease((lt - 0.6) / 0.3) if seg["kind"] == "obj" else 1
                d.rounded_rectangle([lx, ly, lx + lw, ly + 66], radius=33, fill=ACCENT + (int(255 * a),))
                d.text((lx + 22, ly + 8), lab, font=fl, fill=INK + (int(255 * a),))
        # top band + size counter
        for yb in range(0, 420, 10):
            d.rectangle([0, yb, W, yb + 10], fill=(5, 7, 14, int(170 * (1 - yb / 420) ** 0.7)))
        size_m = W / ppm
        d.text((80, 130), "THE SCROLL CLUB", font=font("Black", 40), fill=WHITE)
        d.text((80, 180), "SCREEN WIDTH", font=font("Bold", 30), fill=ACCENT)
        cnt = _fmt(size_m)
        fc = font("Black", 120)
        d.text(((W - d.textlength(cnt, font=fc)) / 2, 240), cnt, font=fc, fill=WHITE,
               stroke_width=8, stroke_fill=INK)
        render.draw_brand(d, t, 0)
        if seg["kind"] == "hook":
            fh = font("Black", 112)
            y = 470
            for ln in wrap(d, sc["hook"].upper(), fh, W - 160):
                d.text(((W - d.textlength(ln, font=fh)) / 2, y), ln, font=fh, fill=WHITE,
                       stroke_width=9, stroke_fill=INK)
                y += 130
        elif seg["kind"] == "obj":
            render.draw_captions(d, timings[si], lt, y=1350)
        else:
            fo = font("Black", 120)
            y = 470
            for ln in wrap(d, sc["outro"].upper(), fo, W - 160):
                d.text(((W - d.textlength(ln, font=fo)) / 2, y), ln, font=fo, fill=WHITE,
                       stroke_width=9, stroke_fill=INK)
                y += 140
            pill(d, W / 2, y + 30, HANDLE, font("Bold", 44), ACCENT, INK, anchor_center=True)
        frame = Image.alpha_composite(base, layer)
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    print(f"[scale] saved {out_path}")
    q = sc["outro"] + " Tell me in the comments."
    detail = "\n".join(f"{o[0]}: {o[5]}" for o in objs)
    return out_path, growth.caption(TOPIC, sc["hook"], q, detail)


def objs_grow(sc):
    o = sc["objects"]
    return o[-1][2] > o[0][2]
