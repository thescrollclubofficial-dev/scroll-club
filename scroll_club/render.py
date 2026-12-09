"""Render a 1080x1920 vertical video from script segments + voice audio."""
import glob
import os
import random
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import voice

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "assets", "fonts")

BG_TOP, BG_BOTTOM = (10, 13, 24), (22, 28, 48)
ACCENT = (255, 214, 10)
WHITE = (255, 255, 255)
MUTED = (154, 163, 181)
INK = (10, 13, 24)
# Each reel format gets its own colours (script["theme"], set in make_video.py), so the
# grid stops looking like one template: (background top, background bottom, accent).
THEMES = {
    "classic":    ((10, 13, 24), (22, 28, 48), (255, 214, 10)),   # news + plain list reels
    "true story": ((26, 12, 6), (60, 30, 12), (255, 150, 50)),    # warm amber
    "parable":    ((8, 22, 14), (16, 48, 30), (130, 235, 150)),   # forest green
    "fake fact":  ((22, 8, 38), (56, 18, 84), (255, 95, 180)),    # purple + pink
    "paid vs free": ((4, 24, 26), (8, 54, 58), (70, 235, 210)),   # teal + mint
    "trend":      ((20, 6, 8), (52, 10, 18), (255, 72, 72)),      # black + red
}


def use_theme(name):
    """Switch colours for the next render (unknown name = classic)."""
    global BG_TOP, BG_BOTTOM, ACCENT
    BG_TOP, BG_BOTTOM, ACCENT = THEMES.get(name or "classic", THEMES["classic"])
HANDLE = os.environ.get("SCROLL_CLUB_HANDLE", "@thescrollclub.official")
# Strategy 23 (Mathis / Bolt Motivation): a strong, always-the-same look works like a
# thumbnail in the feed: glowing captions + a fixed watermark, plus a small pop-up
# that slides out just above the watermark (his "want to edit like this? link in bio"
# spot). Set SCROLL_CLUB_POPUP to change the text, or to "" to turn the pop-up off.
POPUP = os.environ.get("SCROLL_CLUB_POPUP", "FOLLOW FOR MORE")
WATERMARK_Y = 1545   # kept above Instagram's bottom caption/username overlay
POPUP_WINDOW = (0.45, 0.70)  # share of the video when the pop-up shows

_font_cache = {}


def font(weight, size):
    key = (weight, size)
    if key not in _font_cache:
        name = f"Inter-{weight}.otf"
        for d in (FONTS, "/usr/share/fonts/opentype/inter"):
            if os.path.exists(os.path.join(d, name)):
                _font_cache[key] = ImageFont.truetype(os.path.join(d, name), size)
                break
        else:
            raise SystemExit(f"Font {name} not found: add it to assets/fonts or install fonts-inter")
    return _font_cache[key]


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def wrap(draw, text, fnt, max_w):
    if "\n" in text:
        return [l for part in text.split("\n") for l in wrap(draw, part, fnt, max_w)]
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def make_background(seed=7):
    """A tall gradient with soft glows; we pan through it for gentle motion."""
    rng = random.Random(seed)
    h2 = H + 600
    y = np.linspace(0, 1, h2)[:, None, None]
    top, bot = np.array(BG_TOP, float), np.array(BG_BOTTOM, float)
    img = (top * (1 - y) + bot * y) * np.ones((1, W, 1))
    yy, xx = np.mgrid[0:h2, 0:W]
    for color in [(255, 214, 10), (80, 110, 255), (255, 80, 120), (60, 200, 255)]:
        cx, cy = rng.uniform(0, W), rng.uniform(0, h2)
        r = rng.uniform(380, 620)
        d = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)))[..., None]
        img += d * np.array(color, float) * 0.10
    return np.clip(img, 0, 255).astype(np.uint8)


def pill(draw, x, y, text, fnt, fill, color, pad=(22, 12), anchor_center=False):
    tw = draw.textlength(text, font=fnt)
    asc, desc = fnt.getmetrics()
    w, h = tw + pad[0] * 2, asc + desc + pad[1] * 2
    if anchor_center:
        x = x - w / 2
    draw.rounded_rectangle([x, y, x + w, y + h], radius=h / 2, fill=fill)
    draw.text((x + pad[0], y + pad[1]), text, font=fnt, fill=color)
    return w, h


def draw_header(d, progress, label):
    d.text((80, 130), "THE SCROLL CLUB", font=font("Black", 40), fill=WHITE)
    d.text((80, 180), label, font=font("Bold", 30), fill=ACCENT)
    # overall progress bar
    d.rounded_rectangle([80, 240, W - 80, 248], radius=4, fill=(255, 255, 255, 40))
    d.rounded_rectangle([80, 240, 80 + (W - 160) * progress, 248], radius=4, fill=ACCENT)


def draw_captions(d, words, t, y=1240):
    """Karaoke-style captions: show the current 3-4 word group, highlight current word."""
    if not words:
        return
    idx = 0
    for i, (_, s, e) in enumerate(words):
        if t >= s:
            idx = i
    start = (idx // 4) * 4
    group = words[start:start + 4]
    fnt = font("Black", 76)
    text_words = [g[0].upper() for g in group]
    space = d.textlength(" ", font=fnt)
    widths = [d.textlength(w, font=fnt) for w in text_words]
    # wrap the group onto up to two lines
    lines, cur, cur_w = [], [], 0
    for i, wdt in enumerate(widths):
        if cur and cur_w + space + wdt > W - 180:
            lines.append((cur, cur_w))
            cur, cur_w = [], 0
        cur_w = cur_w + (space if cur else 0) + wdt
        cur.append(i)
    lines.append((cur, cur_w))
    glow = None
    for li, (ids, lw) in enumerate(lines):
        x = (W - lw) / 2
        for i in ids:
            gi = start + i
            col = ACCENT if gi == idx else WHITE
            d.text((x, y + li * 96), text_words[i], font=fnt, fill=col,
                   stroke_width=6, stroke_fill=INK)
            if gi == idx:
                glow = (x, y + li * 96, text_words[i], fnt)
            x += widths[i] + space
    return glow


def add_glow(base, glow, color=None, radius=16, strength=2):
    """Soft neon glow behind the highlighted caption word (drawn under the text)."""
    if not glow:
        return base
    color = color or ACCENT  # the current theme's accent
    x, y, text, fnt = glow
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((x, y), text, font=fnt, fill=color + (255,), stroke_width=10,
                               stroke_fill=color + (255,))
    layer = layer.filter(ImageFilter.GaussianBlur(radius))
    for _ in range(strength):
        base = Image.alpha_composite(base, layer)
    return base


def draw_brand(d, t_total, total):
    """Fixed watermark + the pop-up above it (not on the outro, which shows the handle)."""
    fw = font("Bold", 32)
    tw = d.textlength(HANDLE, font=fw)
    d.text(((W - tw) / 2, WATERMARK_Y), HANDLE, font=fw, fill=(255, 255, 255, 150),
           stroke_width=3, stroke_fill=(10, 13, 24, 160))
    if not POPUP or not total:
        return
    p0, p1 = POPUP_WINDOW[0] * total, POPUP_WINDOW[1] * total
    if not (p0 <= t_total <= p1):
        return
    k = min(ease((t_total - p0) / 0.3), ease((p1 - t_total) / 0.3))
    fp = font("Black", 34)
    pw = d.textlength(POPUP, font=fp) + 48
    py = WATERMARK_Y - 70 + int((1 - k) * 30)
    d.rounded_rectangle([(W - pw) / 2, py, (W + pw) / 2, py + 56], radius=28,
                        fill=ACCENT + (int(255 * k),))
    d.text(((W - pw) / 2 + 24, py + 9), POPUP, font=fp, fill=INK + (int(255 * k),))


def draw_segment(base, seg, t, dur, words, progress, t_total=0.0, total=0.0):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    kind = seg["kind"]
    glow = None
    if kind != "outro":
        draw_brand(d, t_total, total)
    label = seg.get("label") or "DAILY BRIEFING"
    draw_header(d, progress, label)
    a = ease(t / 0.35)
    off = int((1 - a) * 70)

    if kind == "hook":
        s = 0.85 + 0.15 * ease(t / 0.3)
        fnt = font("Black", int(118 * s))
        lines = wrap(d, seg["headline"], fnt, W - 160)
        y = 760 - len(lines) * 70
        for ln in lines:
            lw = d.textlength(ln, font=fnt)
            d.text(((W - lw) / 2, y), ln, font=fnt, fill=WHITE)
            y += int(140 * s)
        if seg.get("sub"):
            pill(d, W / 2, y + 30, seg["sub"], font("Bold", 36), ACCENT, INK, anchor_center=True)
    elif kind == "story":
        y0 = 560 + off
        num = f"{seg['n']:02d}"
        d.text((W - 60 - d.textlength(num, font=font("Black", 420)), 300), num,
               font=font("Black", 420), fill=(255, 255, 255, int(22 * a)))
        tag = f"{seg['n']:02d}  ·  {seg.get('tag', 'WORLD')}"
        pill(d, 80, y0, tag, font("Bold", 34), ACCENT, INK)
        fnt = font("ExtraBold", 92)
        y = y0 + 110
        for ln in wrap(d, seg["headline"], fnt, W - 160)[:4]:
            d.text((80, y), ln, font=fnt, fill=(255, 255, 255, int(255 * a)))
            y += 108
        if seg.get("source"):
            pill(d, 80, y + 24, f"SOURCE: {seg['source'].upper()}", font("SemiBold", 30),
                 (255, 255, 255, 34), MUTED)
        glow = draw_captions(d, words, t)
    elif kind == "versus":
        # PAID tool (crossed out) vs FREE alternative, free side pops in after 0.6s
        y0 = 640 + off
        pill(d, W / 2, y0, seg["category"].upper(), font("Bold", 42), ACCENT, INK, anchor_center=True)
        colw = (W - 200) / 2
        xl, xr = 80, 80 + colw + 40
        d.text((xl, y0 + 130), "PAID", font=font("Bold", 36), fill=MUTED)
        d.text((xr, y0 + 130), "FREE", font=font("Bold", 36), fill=ACCENT)
        fp = font("ExtraBold", 72)
        y = y0 + 190
        for ln in wrap(d, seg["paid"], fp, colw)[:3]:
            lw = d.textlength(ln, font=fp)
            d.text((xl, y), ln, font=fp, fill=MUTED)
            d.line([xl - 6, y + 48, xl + lw + 6, y + 48], fill=(255, 90, 90, 230), width=8)
            y += 88
        b = ease((t - 0.6) / 0.3) if t > 0.6 else 0
        if b > 0:
            ff = font("Black", int(78 + 8 * b))
            y = y0 + 190
            for ln in wrap(d, seg["free"], ff, colw)[:3]:
                d.text((xr, y), ln, font=ff, fill=(255, 255, 255, int(255 * b)))
                y += 96
        glow = draw_captions(d, words, t)
    elif kind == "payoff":
        # the moment it all pays off (story.py): big glowing yellow text, pops in
        pill(d, W / 2, 470 + off, seg.get("tag", "THE PAYOFF"), font("Bold", 34), WHITE, INK,
             anchor_center=True)
        s_ = 0.9 + 0.1 * ease(t / 0.25)
        fnt = font("Black", int(110 * s_))
        lines = wrap(d, seg["headline"], fnt, W - 160)[:4]
        y = 760 - len(lines) * 62
        for ln in lines:
            lw = d.textlength(ln, font=fnt)
            glow_ln = ((W - lw) / 2, y, ln, fnt)
            base = add_glow(base, glow_ln, radius=22, strength=1)
            d.text(((W - lw) / 2, y), ln, font=fnt, fill=ACCENT)
            y += int(128 * s_)
        glow = draw_captions(d, words, t)
    elif kind == "outro":
        fnt = font("Black", 96)
        y = 700 + off
        for ln in wrap(d, seg["headline"], fnt, W - 160):
            lw = d.textlength(ln, font=fnt)
            d.text(((W - lw) / 2, y), ln, font=fnt, fill=WHITE)
            y += 116
        pill(d, W / 2, y + 40, HANDLE, font("Bold", 44), ACCENT, INK, anchor_center=True)
    if glow:
        base = add_glow(base, glow)
    return Image.alpha_composite(base, img)


class Footage:
    """Stock clip as the moving background (darkened so the text stays readable).
    Used by the parable reels (story.py): script["footage"] = search words."""

    def __init__(self, clip):
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},"
              f"eq=saturation=0.8,colorlevels=romax=0.5:gomax=0.5:bomax=0.5,boxblur=2:1")
        self.p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-stream_loop", "-1", "-i", clip,
                                   "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                  stdout=subprocess.PIPE)
        self.n = W * H * 3

    def frame(self):
        buf = self.p.stdout.read(self.n)
        if len(buf) < self.n:
            raise RuntimeError("footage ended")
        return Image.frombuffer("RGB", (W, H), buf).convert("RGBA")

    def close(self):
        self.p.kill()


def footage_for(script):
    """(Footage or None, credit). Never raises: no key or no clip = normal background."""
    q = script.get("footage")
    if not q:
        return None, ""
    for query in ([q] if isinstance(q, str) else q):  # a list = try each search in turn
        try:
            from .ambient import find_footage
            clip, credit = find_footage(query, random.Random(query))
            if clip:
                return Footage(clip), credit
            print(f"[render] no footage found for {query!r}")
        except Exception as e:
            print(f"[render] footage skipped: {e}")
    return None, ""


def _write_wav(path, audio):
    pcm = (np.clip(audio, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(voice.SR)
        w.writeframes(pcm.tobytes())


def render(script, out_path):
    segs = script["segments"]
    use_theme(script.get("theme"))
    audios = []
    for s in segs:
        print(f"[voice] {s['voice']}")
        audios.append(voice.speak(s["voice"]))
    durs = [len(a) / voice.SR for a in audios]
    total = sum(durs)
    print(f"[render] {len(segs)} segments, {total:.1f}s")

    tmp = tempfile.mkdtemp()
    wav = os.path.join(tmp, "voice.wav")
    _write_wav(wav, np.concatenate(audios))

    bg = make_background()
    clip, credit = footage_for(script)
    if credit:
        script["footage_credit"] = credit
    n_frames = int(total * FPS) + 1
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav]
    music = sorted(glob.glob(os.path.join(ROOT, "assets", "music", "*.mp3")))
    if music:
        cmd += ["-stream_loop", "-1", "-i", random.choice(music),
                "-filter_complex", "[2:a]volume=0.12[m];[1:a][m]amix=inputs=2:duration=first[a]",
                "-map", "0:v", "-map", "[a]"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest",
            "-movflags", "+faststart", out_path]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    card_style = script.get("style") == "newscard"  # bold news-card look (newscard.py)
    if card_style:
        from . import newscard
        n_stories = sum(1 for s in segs if s["kind"] == "story")
        date_label = script.get("date_label", "")
        try:  # dry-run every segment once; any problem -> classic look, never a missed post
            for s, d in zip(segs, durs):
                for lt in (0.0, d / 2, max(d - 0.05, 0.0)):
                    newscard.draw(s, lt, d, voice.word_timings(s["voice"], d), lt, total, n_stories, date_label)
        except Exception as e:
            print(f"[render] news card failed ({e!r}), using the classic look")
            card_style = False
    seg_starts = np.cumsum([0] + durs)
    timings = [voice.word_timings(s["voice"], d) for s, d in zip(segs, durs)]
    for f in range(n_frames):
        t = f / FPS
        i = min(int(np.searchsorted(seg_starts, t, side="right") - 1), len(segs) - 1)
        lt = t - seg_starts[i]
        pan = int(300 + 280 * np.sin(t / total * np.pi * 1.5))
        base = None
        if clip:
            try:
                base = clip.frame()
            except Exception as e:
                print(f"[render] footage stopped, using the plain background: {e}")
                clip.close()
                clip = None
        if base is None:
            base = Image.fromarray(bg[pan:pan + H]).convert("RGBA")
        if card_style:
            frame = newscard.draw(segs[i], lt, durs[i], timings[i], t, total, n_stories, date_label)
        else:
            frame = draw_segment(base, segs[i], lt, durs[i], timings[i], t / total, t, total)
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    if clip:
        clip.close()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    print(f"[render] saved {out_path}")
    return out_path
