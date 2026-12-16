"""04 Carousel machine + 05 repurpose: one idea -> carousel, static post, 7-second reel.

Carousel rules (from the saved "Creativity" reels, see /Instagram/04-carousel-machine):
  cover under 10 words that makes people curious -> 5 slides, one idea each,
  max ~20 words, slide 2 already pays off -> one checklist slide worth saving
  -> last slide asks a 5-word question.

A carousel is a dict:
  {"topic": "surprising facts",
   "cover": "5 facts that sound fake but are true",
   "sub": "Number 4 breaks brains",             (optional small line on the cover)
   "slides": [{"title": "...", "body": "..."}, ... 5 items],
   "checklist_title": "Quick recap",            (optional; items default to slide titles)
   "checklist": ["...", ...],                   (optional)
   "question": "Which one did you know?"}
"""
import datetime as dt
import json
import os
import random
import re

import numpy as np
from PIL import Image, ImageDraw

from .render import ACCENT, BG_BOTTOM, BG_TOP, HANDLE, INK, MUTED, WHITE, font, pill, wrap

W, H = 1080, 1350  # Instagram portrait 4:5
M = 90             # side margin


def _background(seed):
    rng = random.Random(seed)
    y = np.linspace(0, 1, H)[:, None, None]
    top, bot = np.array(BG_TOP, float), np.array(BG_BOTTOM, float)
    img = (top * (1 - y) + bot * y) * np.ones((1, W, 1))
    yy, xx = np.mgrid[0:H, 0:W]
    for color in [(255, 214, 10), (80, 110, 255), (255, 80, 120)]:
        cx, cy, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(320, 520)
        d = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)))[..., None]
        img += d * np.array(color, float) * 0.09
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")


def _frame(seed, label, idx=None, total=None):
    img = _background(seed)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    d.text((M, 80), "THE SCROLL CLUB", font=font("Black", 34), fill=WHITE)
    d.text((M, 124), label.upper(), font=font("Bold", 26), fill=ACCENT)
    if idx is not None:
        t = f"{idx}/{total}"
        f = font("Bold", 30)
        d.text((W - M - d.textlength(t, font=f), 84), t, font=f, fill=MUTED)
        # progress dots
        dot, gap = 12, 14
        x0 = (W - (total * dot + (total - 1) * gap)) / 2
        for i in range(total):
            x = x0 + i * (dot + gap)
            col = ACCENT if i == idx - 1 else (255, 255, 255, 60)
            d.ellipse([x, H - 70, x + dot, H - 70 + dot], fill=col)
    f = font("SemiBold", 28)
    d.text(((W - d.textlength(HANDLE, font=f)) / 2, H - 120), HANDLE, font=f, fill=MUTED)
    return img, layer, d


def _fit(d, text, weight, size, max_w, max_lines, min_size=40):
    """Largest font size (stepping down) at which text fits in max_lines."""
    while size > min_size:
        lines = wrap(d, text, font(weight, size), max_w)
        if len(lines) <= max_lines:
            return font(weight, size), lines
        size -= 4
    return font(weight, size), wrap(d, text, font(weight, size), max_w)


def _lh(fnt, k=1.12):
    a, b = fnt.getmetrics()
    return int((a + b) * k)


def cover_slide(c, total, seed):
    img, layer, d = _frame(seed, c.get("label") or c["topic"], 1, total)
    fnt, lines = _fit(d, c["cover"].upper(), "Black", 116, W - 2 * M, 5)
    lh = _lh(fnt, 1.02)
    block = len(lines) * lh
    y = (H - block) / 2 - 60
    for i, ln in enumerate(lines):
        d.text((M, y + i * lh), ln, font=fnt, fill=ACCENT if i == len(lines) - 1 else WHITE)
    y += block + 40
    if c.get("sub"):
        f = font("SemiBold", 40)
        for ln in wrap(d, c["sub"], f, W - 2 * M):
            d.text((M, y), ln, font=f, fill=MUTED)
            y += _lh(f)
        y += 20
    pill(d, M, y + 10, "SWIPE  >>>", font("Black", 34), ACCENT, INK, pad=(30, 16))
    return Image.alpha_composite(img, layer)


def idea_slide(c, s, n, idx, total, seed):
    img, layer, d = _frame(seed, c.get("label") or c["topic"], idx, total)
    num = f"{n:02d}"
    big = font("Black", 380)
    d.text((W - M - d.textlength(num, font=big) + 20, 150), num, font=big, fill=(255, 255, 255, 20))
    tf, tl = _fit(d, s["title"], "ExtraBold", 88, W - 2 * M, 3)
    bf, bl = _fit(d, s["body"], "SemiBold", 52, W - 2 * M, 6, 34)
    block = 110 + len(tl) * _lh(tf, 1.08) + 80 + len(bl) * _lh(bf, 1.3)
    y = max(260, (H - block) / 2 - 10)
    pill(d, M, y, f"{n:02d}", font("Black", 34), ACCENT, INK, pad=(24, 12))
    y += 110
    for ln in tl:
        d.text((M, y), ln, font=tf, fill=WHITE)
        y += _lh(tf, 1.08)
    y += 30
    d.rounded_rectangle([M, y, M + 90, y + 8], radius=4, fill=ACCENT)
    y += 50
    for ln in bl:
        d.text((M, y), ln, font=bf, fill=(225, 229, 238))
        y += _lh(bf, 1.3)
    return Image.alpha_composite(img, layer)


def checklist_slide(c, idx, total, seed, standalone=False):
    img, layer, d = _frame(seed, c.get("label") or c["topic"], None if standalone else idx, None if standalone else total)
    items = c.get("checklist") or [s["title"] for s in c["slides"]]
    y = 250
    pill(d, M, y, "SAVE THIS", font("Black", 32), ACCENT, INK, pad=(24, 12))
    y += 100
    head = c.get("checklist_title") or c["cover"]
    hf, hl = _fit(d, head, "Black", 84, W - 2 * M, 3)
    for ln in hl:
        d.text((M, y), ln, font=hf, fill=WHITE)
        y += _lh(hf, 1.05)
    y += 40
    room = (H - 190) - y
    f = font("Bold", 48)
    step = min(_lh(f) * 2.2, room / max(len(items), 1))
    for it in items:
        lines = wrap(d, it, f, W - 2 * M - 90)[:2]
        box = 46
        d.rounded_rectangle([M, y + 4, M + box, y + 4 + box], radius=10, fill=ACCENT)
        # tick mark
        d.line([(M + 11, y + 28), (M + 20, y + 38), (M + 36, y + 16)], fill=INK, width=6)
        for j, ln in enumerate(lines):
            d.text((M + 80, y + j * _lh(f)), ln, font=f, fill=WHITE)
        y += max(step, len(lines) * _lh(f) + 26)
    return Image.alpha_composite(img, layer)


def question_slide(c, idx, total, seed):
    img, layer, d = _frame(seed, c.get("label") or c["topic"], idx, total)
    fnt, lines = _fit(d, c["question"].upper(), "Black", 110, W - 2 * M, 4)
    lh = _lh(fnt, 1.02)
    y = (H - len(lines) * lh) / 2 - 120
    for ln in lines:
        lw = d.textlength(ln, font=fnt)
        d.text(((W - lw) / 2, y), ln, font=fnt, fill=WHITE)
        y += lh
    y += 50
    pill(d, W / 2, y, "ANSWER IN THE COMMENTS", font("Black", 34), ACCENT, INK, pad=(30, 16),
         anchor_center=True)
    y += 140
    f = font("SemiBold", 38)
    for ln in [f"Save this. Follow for daily {c['topic']}."]:
        for l2 in wrap(d, ln, f, W - 2 * M):
            d.text(((W - d.textlength(l2, font=f)) / 2, y), l2, font=f, fill=MUTED)
            y += _lh(f)
    return Image.alpha_composite(img, layer)


def _save(im, path):
    im.convert("RGB").save(path, "JPEG", quality=92, optimize=True)
    return path


def render_carousel(c, out_dir, stem, style="classic"):
    """Write slide JPEGs; return their paths in order.
    style "tweet" = plain tweet-screenshot look (scroll_club/tweetcard.py, strategy 19)."""
    if style == "tweet":
        from . import tweetcard
        return tweetcard.render_carousel(c, out_dir, stem)
    os.makedirs(out_dir, exist_ok=True)
    total = len(c["slides"]) + 3
    seed = sum(map(ord, c["cover"]))
    imgs = [cover_slide(c, total, seed)]
    for n, s in enumerate(c["slides"], 1):
        imgs.append(idea_slide(c, s, n, n + 1, total, seed))
    imgs.append(checklist_slide(c, total - 1, total, seed))
    imgs.append(question_slide(c, total, total, seed))
    return [_save(im, os.path.join(out_dir, f"{stem}-{i:02d}.jpg")) for i, im in enumerate(imgs, 1)]


def render_static(c, out_path):
    """05 repurpose (b): the save-worthy checklist as a single image post."""
    return _save(checklist_slide(c, 0, 0, sum(map(ord, c["cover"])), standalone=True), out_path)


def story_image(cover_path, out_path):
    """1080x1920 Story card: the cover slide with a "new post" tag, so followers tap through."""
    bg = Image.new("RGB", (1080, 1920), BG_TOP)
    cover = Image.open(cover_path).convert("RGB").resize((960, 1200), Image.LANCZOS)
    bg.paste(cover, (60, 380))
    d = ImageDraw.Draw(bg)
    pill(d, 540, 220, "NEW CAROUSEL ON OUR PAGE", font("Black", 44), ACCENT, INK, pad=(34, 18),
         anchor_center=True)
    f = font("SemiBold", 40)
    d.text(((1080 - d.textlength(HANDLE, font=f)) / 2, 1660), HANDLE, font=f, fill=MUTED)
    bg.save(out_path, "JPEG", quality=92)
    return out_path


def reel_script(c):
    """05 repurpose (c): 7-second reel = cover as hook + the best slide (slide 1), no outro."""
    s = c["slides"][0]
    label = c["topic"].upper()
    return {"segments": [
        {"kind": "hook", "voice": c["cover"], "headline": c["cover"].upper(),
         "sub": "SWIPE THE CAROUSEL ON OUR PAGE", "label": label},
        {"kind": "story", "n": 1, "total": 1, "tag": label.split()[0], "source": "",
         "label": label, "headline": s["title"], "voice": s["body"]},
    ], "title": "short"}


def caption(c):
    from . import growth
    first = c["cover"].rstrip(".") + "."
    # 20: the caption carries the value too (full list), so people read, save and come back
    lines = [f"{n}. {s['title']}: {s['body']}" for n, s in enumerate(c["slides"], 1)]
    detail = "Swipe through, or read the full list here and save it:\n\n" + "\n".join(lines)
    return growth.caption(c["topic"], first, c["question"] + " Tell me in the comments.", detail)


# ---------------------------------------------------------------- content
PROMPT = """You design a faceless Instagram carousel for "The Scroll Club" on: {topic}.
Rules:
- "cover": under 10 words, makes people curious enough to swipe. No clickbait lies.
- "sub": optional teaser, max 6 words.
- "slides": exactly 5, ONE idea each. "title" max 6 words, "body" max 20 words.
  Slide 1 must already deliver value (no warm-up slide).
- "checklist_title" (max 5 words) + "checklist": 4-6 very short lines worth saving.
- "question": exactly 5 words, easy to answer in a comment.
Everything must be accurate. Plain words. Avoid these recent covers: {recent}
Return ONLY JSON with keys cover, sub, slides, checklist_title, checklist, question."""


def _repeats(data):
    """Slides (or the cover) that repeat something the page already posted."""
    from . import history
    found = []
    for text in [data.get("cover", "")] + [s.get("title", "") for s in data.get("slides", [])]:
        old = history.repeats(text)
        if old:
            found.append(text)
            print(f"[carousel] repeat: \"{text}\" was already posted (\"{old[:70]}\")")
    return found


def write(topic, day_ordinal, recent=""):
    """Claude writes it if ANTHROPIC_API_KEY is set, else the ready-made bank.
    Never repeats a fact the page already posted (checked against old captions)."""
    from . import history, writer
    used = recent or history.recent_text() or "none"
    data, tries = None, 0
    while tries < 3:
        tries += 1
        try:
            from . import roles
            data = writer._claude(PROMPT.format(topic=topic, recent=used)
                                  + "\nNEVER reuse a fact, cover or example the page already posted; "
                                    "every slide must be new to our followers.",
                                  system=roles.CAROUSEL)
            if data:
                data = roles.edit("carousel", data)
        except Exception as e:
            print(f"[carousel] Claude failed ({e}); using the ready-made bank")
            data = None
        if data is None:
            break
        bad = _repeats(data)
        if not bad:
            break
        used = "; ".join(bad) + " | " + used
        if tries == 3:
            print("::warning::Claude kept repeating old facts; trying the ready-made bank")
            data = None
    if data is None:
        from .carousel_bank import CAROUSELS
        items = CAROUSELS[topic]
        start = (day_ordinal // 4) % len(items)
        for k in range(len(items)):  # first bank carousel with nothing already posted
            data = dict(items[(start + k) % len(items)])
            if not _repeats(data):
                break
        else:
            print("::warning::every ready-made carousel for this topic repeats an old post")
        print(f"[carousel] free mode: \"{data['cover']}\"")
    data["topic"] = topic
    return data
