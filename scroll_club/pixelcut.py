"""Guess-the-animal pixel cut Reels (from @quietalchemy.studio DhGZuXSswNa, 7.6M plays, 102K likes,
DM'd 19 Dec 2026). We copy the FORMAT, not the video: an animal photo starts as a few big blocks
on a cutting board; a knife keeps slicing it into more and smaller blocks ("10 CUTS / 32 PIXELS")
until the picture is clear, then the answer pops. Viewers comment the cut number where they got it.

Everything is drawn here with PIL + numpy + ffmpeg. The photo is one AI image (~$0.04 via
aivideo.image / OpenRouter) or any local image passed in. No video model, so it is ~30x cheaper
than the AI story Reel.
"""
import math
import os
import random
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .render import font

W, H, FPS = 1080, 1920, 30
SR = 44100
BOARD = (150, 610, 930, 1390)  # flat square the photo lives in before the tilt (780 px)
ANIMALS = ["lion", "tiger", "red panda", "owl", "fox", "koala", "penguin", "giraffe", "zebra",
           "panda", "cheetah", "parrot", "flamingo", "hedgehog", "sloth", "otter", "wolf",
           "elephant", "chameleon", "peacock", "polar bear", "raccoon", "toucan", "lemur",
           "snow leopard", "frog", "octopus", "seal", "deer", "squirrel", "camel", "bulldog",
           "golden retriever", "husky", "cat", "horse", "rabbit", "goat", "kangaroo", "gorilla"]


def grids(steps=15, last=128):
    """(cols, rows) per step: starts at 2x1 blocks and grows ~geometrically to last x last."""
    out = []
    for i in range(steps):
        f = (last / 2) ** (i / (steps - 1))
        c = max(2, int(round(2 * f)))
        r = max(1, int(round(1.25 * f)) if i < steps - 1 else last)
        out.append((min(c, last), min(r, last)))
    out[-1] = (last, last)
    dedup = []
    for g in out:
        if not dedup or g != dedup[-1]:
            dedup.append(g)
    return dedup


def _square(img):
    s = min(img.size)
    x, y = (img.width - s) // 2, (img.height - s) // 2
    return img.crop((x, y, x + s, y + s)).convert("RGB")


def _blocks(photo, cols, rows, size):
    """The photo as cols x rows flat blocks with thin dark gaps, size x size px."""
    small = photo.resize((cols, rows), Image.BOX)
    big = small.resize((size, size), Image.NEAREST)
    a = np.asarray(big).astype(np.float32)
    # gaps + a soft bevel on every block so it reads as a 3D cube
    xs = (np.arange(size) * cols / size) % 1.0
    ys = (np.arange(size) * rows / size) % 1.0
    cw, ch = size / cols, size / rows
    gx = np.clip(1.6 / max(cw, 1e-6), 0.0, 0.25)
    gy = np.clip(1.6 / max(ch, 1e-6), 0.0, 0.25)
    gap = (xs[None, :] < gx) | (ys[:, None] < gy)
    shade = 1.0 + 0.10 * (0.5 - ys[:, None]) + 0.06 * (0.5 - xs[None, :])
    a = a * shade[..., None]
    a[gap] = a[gap] * 0.35
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _tilt(face):
    """Put the square face on the table in perspective (top edge narrower) + its front side."""
    x0, y0, x1, y1 = BOARD
    size = face.width
    top_w, depth_h, side = 0.84, 0.66, 46
    tw = size * top_w
    th = size * depth_h
    out = Image.new("RGBA", (size, int(th) + side), (0, 0, 0, 0))
    # perspective: the square face becomes a trapezoid (narrower far edge)
    coeffs = _persp([(0, 0), (size, 0), (size, size), (0, size)],
                    [((size - tw) / 2, 0), ((size + tw) / 2, 0), (size, th), (0, th)])
    top = face.convert("RGBA").transform((size, int(th)), Image.PERSPECTIVE, coeffs, Image.BICUBIC)
    # front side: last row of the face, stretched down and darkened
    row = face.crop((0, size - 2, size, size)).resize((size, side))
    row = Image.eval(row, lambda v: int(v * 0.55))
    out.paste(row, (0, int(th) - 1))
    out.alpha_composite(top, (0, 0))
    return out


def _persp(dst, src):
    """Coefficients for Image.PERSPECTIVE mapping dst quad -> src quad."""
    m = []
    for (x, y), (u, v) in zip(src, dst):
        m.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        m.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    A = np.array(m, dtype=np.float64)
    b = np.array([c for p in dst for c in p], dtype=np.float64)
    return np.linalg.solve(A, b).tolist()


def _background():
    bg = Image.new("RGB", (W, H), (22, 20, 19))
    d = ImageDraw.Draw(bg)
    for y in range(H):  # dark vignette top/bottom
        k = 1 - abs(y - H * 0.5) / (H * 0.5)
        d.line([(0, y), (W, y)], fill=(int(20 + 18 * k), int(18 + 15 * k), int(17 + 12 * k)))
    # wooden table band
    rng = np.random.default_rng(3)
    t0, t1 = 560, 1500
    wood = np.zeros((t1 - t0, W, 3), np.float32)
    yy = np.arange(t1 - t0)[:, None]
    xx = np.arange(W)[None, :]
    # long planks with fine, nearly straight grain
    grain = np.sin(yy * 0.9 + np.sin(xx * 0.003 + yy * 0.01) * 2.0) * 0.5 + \
        np.sin(yy * 0.13 + xx * 0.0015) * 0.5
    plank = ((yy // 190) % 2) * 0.05 + (yy % 190 < 3) * -0.25
    base = np.array([214, 178, 128], np.float32)
    wood[:] = base
    wood *= (0.93 + 0.04 * grain + plank)[..., None]
    wood *= (0.78 + 0.22 * (1 - yy / (t1 - t0)))[..., None]
    bg.paste(Image.fromarray(np.clip(wood, 0, 255).astype(np.uint8)), (0, t0))
    return bg


def _knife(progress, vertical, box):
    """RGBA layer with the knife at progress 0..1 of its swipe across box (x0,y0,x1,y1)."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = box
    if vertical:  # blade points down, slides left->right... we cut down at a column
        x = x0 + (x1 - x0) * (0.15 + 0.7 * progress)
        lift = 120 * (1 - math.sin(min(1, progress * 1.4) * math.pi / 2)) if progress < 0.7 else 0
        top, bot = y0 - 260 - lift, y1 + 60 - lift
        d.polygon([(x - 7, top), (x + 9, top + 30), (x + 9, bot), (x - 7, bot - 50)], fill=(206, 212, 220, 255))
        d.line([(x - 7, top), (x - 7, bot - 50)], fill=(250, 252, 255, 255), width=3)
        d.rounded_rectangle([x - 12, bot - 10, x + 14, bot + 190], 8, fill=(92, 46, 30, 255))
        for k in (40, 95, 150):
            d.ellipse([x - 4, bot + k - 4, x + 6, bot + k + 6], fill=(210, 200, 180, 255))
    else:
        y = y0 + (y1 - y0) * (0.15 + 0.7 * progress)
        left, right = x0 - 60, x1 + 220
        d.polygon([(left + 180, y - 8), (right, y - 8), (right - 30, y + 10), (left + 180, y + 10)],
                  fill=(206, 212, 220, 255))
        d.line([(left + 180, y - 8), (right, y - 8)], fill=(250, 252, 255, 255), width=3)
        d.rounded_rectangle([left - 20, y - 14, left + 185, y + 16], 8, fill=(92, 46, 30, 255))
    sh = layer.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.45))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow.putalpha(sh)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(shadow, (18, 26))
    out.alpha_composite(layer)
    return out


def _text(img, title, cuts, pixels, answer=None):
    d = ImageDraw.Draw(img)
    f1 = font("Black", 76)
    for i, line in enumerate(title.split("\n")):
        d.text((W // 2, 300 + i * 92), line, font=f1, fill="white", anchor="mm",
               stroke_width=4, stroke_fill=(0, 0, 0))
    if answer:
        d.text((W // 2, 1560), answer, font=font("Black", 120), fill=(255, 205, 40), anchor="mm",
               stroke_width=6, stroke_fill=(0, 0, 0))
    d.text((W // 2, 1500 if not answer else 1660), f"{cuts} CUT{'' if cuts == 1 else 'S'}", font=font("Bold", 44),
           fill="white", anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
    d.text((W // 2, 1575 if not answer else 1725), f"{pixels:,} PIXELS", font=font("Black", 70),
           fill="white", anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))
    d.text((40, 40), "The Scroll Club", font=font("SemiBold", 30), fill=(235, 235, 235))


def _sfx(n_samples, cut_times, end_time):
    t = np.arange(n_samples) / SR
    out = np.zeros(n_samples, np.float32)
    rng = np.random.default_rng(1)
    for ct in cut_times:  # knife "thock": short noise + low thump
        i = int(ct * SR)
        L = int(0.14 * SR)
        if i + L >= n_samples:
            continue
        k = np.arange(L) / SR
        env = np.exp(-k * 38)
        s = (rng.normal(0, 1, L) * 0.35 + np.sin(2 * np.pi * 120 * k) * 0.9) * env
        out[i:i + L] += s.astype(np.float32) * 0.55
    # soft music bed: two detuned pads walking a I-V-vi-IV progression
    bed = np.zeros(n_samples, np.float32)
    roots = [220.0, 329.6, 370.0, 293.7]
    bar = 2.4
    for j in range(int(len(t) / SR / bar) + 1):
        a, b = int(j * bar * SR), min(n_samples, int((j + 1) * bar * SR))
        if a >= b:
            break
        tt = t[a:b] - t[a]
        f = roots[j % 4]
        env = np.minimum(1, tt * 3) * np.minimum(1, (bar - tt) * 3)
        bed[a:b] += (np.sin(2 * np.pi * f * tt) + 0.6 * np.sin(2 * np.pi * f * 1.5 * tt) +
                     0.4 * np.sin(2 * np.pi * f * 2.003 * tt)) * env * 0.06
    out += bed
    i = int(end_time * SR)  # reveal "ding"
    if i < n_samples:
        L = min(n_samples - i, int(1.2 * SR))
        k = np.arange(L) / SR
        out[i:i + L] += (np.sin(2 * np.pi * 1318.5 * k) + 0.5 * np.sin(2 * np.pi * 1975.5 * k)) * \
            np.exp(-k * 4) * 0.35
    return np.tanh(out * 1.4) * 0.85


def render(photo, answer, out_path, title="CAN YOU GUESS\nTHE ANIMAL?"):
    photo = _square(photo)
    seq = grids()
    size = BOARD[2] - BOARD[0]
    bg = _background()
    faces = [_tilt(_blocks(photo, c, r, size)) for c, r in seq]
    clean = _tilt(photo.resize((size, size), Image.LANCZOS))
    # step lengths: slow at first (guessing is hard), faster later
    durs = [2.1 - 1.1 * i / (len(seq) - 1) for i in range(len(seq))]
    swipe = 0.4
    reveal = 3.2
    total = sum(durs) + reveal
    n = int(total * FPS)
    tmp = tempfile.mkdtemp(prefix="pixelcut-")
    starts = np.cumsum([0] + durs)
    pos = (BOARD[0], 700)
    face_box = (BOARD[0], pos[1], BOARD[2], pos[1] + faces[0].height)
    cut_times = []
    for f in range(n):
        t = f / FPS
        img = bg.copy().convert("RGBA")
        if t >= starts[-1]:
            k = min(1, (t - starts[-1]) / 0.25)
            img.alpha_composite(faces[-1], pos)
            if k > 0:
                c2 = clean.copy()
                c2.putalpha(clean.split()[3].point(lambda v: int(v * k)))
                img.alpha_composite(c2, pos)
            img = img.convert("RGB")
            c, r = seq[-1]
            _text(img, title, (c - 1) + (r - 1), c * r, answer.upper() + "!")
        else:
            i = int(np.searchsorted(starts, t, side="right") - 1)
            img.alpha_composite(faces[i], pos)
            c, r = seq[i]
            into = t - starts[i]
            nxt = i + 1 < len(seq)
            if nxt and into > durs[i] - swipe:  # knife swipe before the next, finer grid
                p = (into - (durs[i] - swipe)) / swipe
                img.alpha_composite(_knife(p, i % 2 == 0, face_box))
            if nxt and abs(into - (durs[i] - swipe * 0.35)) < 0.5 / FPS:
                cut_times.append(t)
            img = img.convert("RGB")
            _text(img, title, (c - 1) + (r - 1), c * r)
        img.save(os.path.join(tmp, f"f{f:05d}.png"))
    audio = _sfx(int((total + 0.5) * SR), cut_times, starts[-1])
    import soundfile as sf
    wav = os.path.join(tmp, "a.wav")
    sf.write(wav, audio, SR)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
                    "-i", os.path.join(tmp, "f%05d.png"), "-i", wav, "-c:v", "libx264",
                    "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    "-b:a", "160k", "-shortest", "-movflags", "+faststart", out_path], check=True)
    return out_path


def caption(answer, n_cuts):
    return ("Can you guess the animal before the last cut? \U0001F440\n\n"
            "Every cut reveals a little more. Drop the cut number where you got it \U0001F447\n\n"
            "Follow @thescrollclub.official for a new one every day\n\n"
            "#guesstheanimal #animals #puzzle #brainteaser #satisfying\n.\n.\n.\n"
            f"Answer: {answer} \U0001F43E")


def pick(n=0):
    """Today's animal: rotate through ANIMALS, skipping ones already posted."""
    try:
        from . import history
        posted = " ".join((p.get("caption") or "").lower() for p in history.posts()[:200])
    except Exception:
        posted = ""
    order = ANIMALS[n % len(ANIMALS):] + ANIMALS[:n % len(ANIMALS)]
    for a in order:
        if f"answer: {a}" not in posted:
            return a
    return order[0]


def daily(out_dir, n=0, photo_path=None, animal=None):
    """Make today's guess-the-animal Reel. Returns (video, caption)."""
    import datetime as _dt
    animal = (animal or "").strip().lower() or pick(n)
    if photo_path:
        photo = Image.open(photo_path)
    else:
        from . import aivideo
        photo = aivideo.image(f"Close-up wildlife photograph of a {animal}'s face looking at the "
                              f"camera, the face fills the whole frame, sharp focus, natural light, "
                              f"photorealistic. No text, no watermark.", aspect="1:1")
    out = os.path.join(out_dir, f"{_dt.date.today().isoformat()}-pixelcut.mp4")
    render(photo, animal, out)
    seq = grids()
    cap = caption(animal, (seq[-1][0] - 1) * 2)
    return out, cap
