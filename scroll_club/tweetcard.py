"""19 Tweet-style carousel: the same carousel content drawn as plain "tweet screenshot" slides.

From the saved posts by @makemoneywben ("7 prompts") and @scottsmithyta ("5 steps"):
white card, round profile picture, name + handle, then big plain text. It looks like
a post from a person rather than an ad, so people stop and read. One idea per slide.

No blue check mark: we don't fake verification. Same dict as scroll_club/carousel.py.
"""
import os

from PIL import Image, ImageDraw

from .render import ACCENT, HANDLE, INK, font, wrap

W, H = 1080, 1350
M = 96
PAPER = (255, 255, 255)
TEXT = (15, 20, 25)
GREY = (83, 100, 113)
LINE = (230, 233, 236)
NAME = os.environ.get("SCROLL_CLUB_NAME", "The Scroll Club")


def _f(weight, size):
    """Regular/Medium come from fonts-inter; fall back to SemiBold if missing."""
    try:
        return font(weight, size)
    except SystemExit:
        return font("SemiBold", size)


def _lh(fnt, k=1.25):
    a, b = fnt.getmetrics()
    return int((a + b) * k)


def avatar(size):
    """Brand icon (option 4): navy circle with a yellow S."""
    big = size * 4
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, big - 1, big - 1], fill=INK)
    f = font("Black", int(big * 0.62))
    l, t, r, b = d.textbbox((0, 0), "S", font=f)
    d.text(((big - (r - l)) / 2 - l, (big - (b - t)) / 2 - t), "S", font=f, fill=ACCENT)
    return im.resize((size, size), Image.LANCZOS)


def _fit(d, text, weight, size, max_w, max_lines, min_size=36):
    while size > min_size:
        lines = wrap(d, text, _f(weight, size), max_w)
        if len(lines) <= max_lines:
            return _f(weight, size), lines
        size -= 4
    return _f(weight, size), wrap(d, text, _f(weight, size), max_w)


def _slide(blocks, idx, total, footer=None):
    """blocks: list of (font, lines, color, gap_after), drawn under the header."""
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    head_h = 130
    y = 190  # same spot on every slide, like a real screenshot
    # header: avatar, name, handle
    av = 112
    img.paste(avatar(av), (M, int(y)), avatar(av))
    d.text((M + av + 28, y + 14), NAME, font=_f("Bold", 44), fill=TEXT)
    d.text((M + av + 28, y + 66), HANDLE, font=_f("Regular", 36), fill=GREY)
    # the three-dot menu, like a real post
    for i in range(3):
        cx = W - M - 8 - i * 18
        d.ellipse([cx - 5, y + 40, cx + 5, y + 50], fill=(190, 196, 202))
    y += head_h + 40
    for f, lines, color, gap in blocks:
        for ln in lines:
            d.text((M, y), ln, font=f, fill=color)
            y += _lh(f)
        y += gap
    # footer: slide counter + swipe hint
    d.line([M, H - 120, W - M, H - 120], fill=LINE, width=2)
    fs = _f("Medium", 32)
    d.text((M, H - 92), f"{idx}/{total}", font=fs, fill=GREY)
    if footer:
        d.text((W - M - d.textlength(footer, font=fs), H - 92), footer, font=fs, fill=GREY)
    return img


def render_carousel(c, out_dir, stem):
    os.makedirs(out_dir, exist_ok=True)
    total = len(c["slides"]) + 3
    d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    mw = W - 2 * M
    slides = []

    hf, hl = _fit(d, c["cover"].upper(), "ExtraBold", 100, mw, 5)
    blocks = [(hf, hl, TEXT, 40)]
    if c.get("sub"):
        sf, sl = _fit(d, c["sub"], "Regular", 66, mw, 3)
        blocks.append((sf, sl, GREY, 0))
    slides.append(_slide(blocks, 1, total, "Swipe for all of it  >"))

    for n, s in enumerate(c["slides"], 1):
        tf, tl = _fit(d, f"{n} | {s['title']}", "ExtraBold", 82, mw, 3)
        bf, bl = _fit(d, s["body"], "Regular", 66, mw, 8, 40)
        slides.append(_slide([(tf, tl, TEXT, 36), (bf, bl, TEXT, 0)], n + 1, total))

    items = c.get("checklist") or [s["title"] for s in c["slides"]]
    tf, tl = _fit(d, "Save this: " + (c.get("checklist_title") or c["cover"]), "ExtraBold", 70, mw, 3)
    room = (H - 150) - (190 + 130 + 40) - len(tl) * _lh(tf) - 36
    for size in range(58, 34, -4):  # shrink until the whole list fits above the footer
        lf = _f("Regular", size)
        lines = []
        for it in items:
            w = wrap(d, it, lf, mw - 60)[:2]
            lines += ["+  " + w[0]] + ["    " + x for x in w[1:]]
        if len(lines) * _lh(lf) <= room:
            break
    slides.append(_slide([(tf, tl, TEXT, 36), (lf, lines, TEXT, 0)], total - 1, total))

    qf, ql = _fit(d, c["question"], "ExtraBold", 96, mw, 4)
    cf, cl = _fit(d, f"Reply in the comments. Follow for daily {c['topic']}.", "Regular", 52, mw, 3)
    slides.append(_slide([(qf, ql, TEXT, 40), (cf, cl, GREY, 0)], total, total))

    paths = []
    for i, im in enumerate(slides, 1):
        p = os.path.join(out_dir, f"{stem}-{i:02d}.jpg")
        im.save(p, "JPEG", quality=92, optimize=True)
        paths.append(p)
    return paths


def is_tweet_day(day_ordinal):
    """Alternate with the classic dark design: every other day is tweet style."""
    return day_ordinal % 2 == 0
