"""Bold "news card" look for the morning Briefing (strategy 19, tweet style, made louder).

Every other day the 8 AM news uses this look instead of the dark classic one:
each story is a white post card (avatar, name, handle, coloured category tag,
headline with yellow highlighter on the key words, the spoken line as body text,
source) tilted slightly over a glowing background in the story's colour, with the
karaoke captions underneath. Samples: /mnt/project-files/Instagram/28-news-tweet-reel/.

Switch: environment variable NEWS_STYLE = "card" (always), "classic" (never), or empty
(every other day, on the days the carousel is NOT in tweet style).
"""
import datetime as dt
import functools
import os

from PIL import Image, ImageDraw, ImageFilter

from .render import ACCENT, INK, W, H, font, wrap, ease, draw_captions, add_glow, draw_brand

TEXT, GREY, LINE = (15, 20, 25), (70, 80, 92), (230, 233, 236)
COLORS = {"WORLD": (230, 57, 70), "POLITICS": (155, 89, 255), "TECH": (58, 134, 255),
          "SCIENCE": (6, 190, 140), "ECONOMY": (255, 140, 0), "BUSINESS": (255, 140, 0),
          "HEALTH": (0, 180, 200), "CLIMATE": (40, 170, 90), "SPORTS": (255, 90, 160)}
OTHER = [(230, 57, 70), (58, 134, 255), (6, 190, 140)]
STOP = set("a an the of to in on for and or but with from by at as is are was were be has have "
           "had will would after over into its it this that new says say said".split())
CARD_W, CARD_X, CARD_TOP, CARD_MAX_H = 900, 90, 330, 900
CAPTION_Y = 1270


def is_card_day(day=None):
    mode = os.environ.get("NEWS_STYLE", "").strip().lower()
    if mode in ("card", "tweet", "bold"):
        return True
    if mode in ("classic", "dark", "off"):
        return False
    return (day or dt.date.today()).toordinal() % 2 == 1  # carousel tweet days are the even ones


def color_for(seg):
    if seg.get("color"):
        return tuple(seg["color"])
    return COLORS.get(str(seg.get("tag", "")).upper(), OTHER[(seg.get("n", 1) - 1) % len(OTHER)])


def assign_colors(segments):
    """Give each story its own colour, even when two share a tag (e.g. two WORLD stories)."""
    used = []
    for s in segments:
        if s["kind"] != "story":
            continue
        c = color_for(s)
        if c in used:
            c = next((o for o in list(COLORS.values()) + OTHER if o not in used), c)
        s["color"] = list(c)
        used.append(c)


@functools.lru_cache(maxsize=8)
def background(color):
    im = Image.new("RGB", (W, H), (11, 14, 26))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse([-300, -200, 900, 1000], fill=tuple(int(c * .55) for c in color))
    g.ellipse([400, 1100, 1500, 2300], fill=(60, 50, 10))
    im = Image.blend(im, glow.filter(ImageFilter.GaussianBlur(220)), .9).convert("RGBA")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=(255, 255, 255, 10), width=1)
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, 10), width=1)
    im.alpha_composite(ov)
    return im


def _highlights(seg):
    hl = seg.get("highlight")
    if isinstance(hl, str):
        hl = hl.split()
    if hl:
        return {w.strip(".,:;!?'\"").lower() for w in hl}
    words = [w.strip(".,:;!?'\"") for w in seg["headline"].split()]
    words = [w for w in words if w.lower() not in STOP and len(w) > 2]
    return {w.lower() for w in sorted(words, key=len, reverse=True)[:2]}


def _fit(d, text, weight, size, max_w, max_lines, min_size):
    while True:
        f = font(weight, size)
        lines = wrap(d, text, f, max_w)
        if len(lines) <= max_lines or size <= min_size:
            return f, lines[:max_lines]
        size -= 4


@functools.lru_cache(maxsize=8)
def _card(n, total, tag, headline, hl_key, body, source, color):
    from .tweetcard import avatar
    hl_words = set(hl_key.split("|")) if hl_key else set()
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    inner = CARD_W - 120
    hf, hl = _fit(probe, headline, "ExtraBold", 74, inner, 3, 54)
    bf, bl = _fit(probe, body, "SemiBold", 40, inner, 4, 32)
    hlh, blh = int(hf.size * 1.2), int(bf.size * 1.4)
    h = 60 + 96 + 40 + 58 + 40 + len(hl) * hlh + 26 + len(bl) * blh + 20 + 44 + 30 + 3 + 30 + 40 + 50
    c = Image.new("RGBA", (CARD_W, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, CARD_W - 1, h - 1], 48, fill=color)      # colour strip on top
    d.rounded_rectangle([0, 16, CARD_W - 1, h - 1], 48, fill=(255, 255, 255))
    d.rectangle([0, 16, CARD_W - 1, 60], fill=(255, 255, 255))
    y = 60
    c.alpha_composite(avatar(96), (60, y))
    d.text((176, y + 6), "The Scroll Club", font=font("Bold", 38), fill=TEXT)
    d.text((176, y + 52), "@thescrollclub.official · Today", font=font("SemiBold", 28), fill=(110, 120, 130))
    pf = font("Black", 28)
    cnt = f"{n}/{total}"
    tw = d.textlength(cnt, font=pf)
    d.rounded_rectangle([CARD_W - 100 - tw, y + 20, CARD_W - 60, y + 76], 28, fill=(240, 242, 245))
    d.text((CARD_W - 80 - tw, y + 32), cnt, font=pf, fill=TEXT)
    y += 96 + 40
    tf = font("Black", 30)
    tt = "● " + tag
    tw = d.textlength(tt, font=tf)
    d.rounded_rectangle([60, y, 60 + tw + 44, y + 58], 29, fill=color)
    d.text((82, y + 12), tt, font=tf, fill=(255, 255, 255))
    y += 58 + 40
    sp = d.textlength(" ", font=hf)
    for ln in hl:
        x = 60
        for w in ln.split():
            ww = d.textlength(w, font=hf)
            if w.strip(".,:;!?'\"").lower() in hl_words:
                d.rounded_rectangle([x - 8, y + int(hf.size * .25), x + ww + 8, y + int(hf.size * 1.17)],
                                    10, fill=ACCENT)
            d.text((x, y), w, font=hf, fill=TEXT)
            x += ww + sp
        y += hlh
    y += 26
    for ln in bl:
        d.text((60, y), ln, font=bf, fill=GREY)
        y += blh
    y += 20
    if source:
        sf = font("Bold", 30)
        st = f"Source: {source}"
        sw = d.textlength(st, font=sf)
        d.rounded_rectangle([60, y, 60 + sw + 36, y + 44], 22, fill=(240, 242, 245))
        d.text((78, y + 6), st, font=sf, fill=GREY)
    y += 44 + 30
    d.line([(60, y), (CARD_W - 60, y)], fill=LINE, width=3)
    y += 30
    d.text((60, y), "♡ Like       Share       ⊕ Save", font=font("SemiBold", 30), fill=(110, 120, 130))
    if h > CARD_MAX_H:
        c = c.resize((int(CARD_W * CARD_MAX_H / h), CARD_MAX_H), Image.LANCZOS)
    c = c.rotate(-1.2, resample=Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", (c.width + 120, c.height + 120), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([70, 90, c.width + 50, c.height + 70], 48, fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(30))
    sh.alpha_composite(c, (60, 60))
    return sh


def _header(d, progress, n_done, total, sub):
    d.text((90, 120), "THE SCROLL CLUB BRIEFING", font=font("Black", 40), fill=(255, 255, 255))
    d.text((90, 172), sub, font=font("Bold", 28), fill=ACCENT)
    gap, x0, x1 = 20, 90, W - 90
    seg_w = (x1 - x0 - gap * (total - 1)) / max(1, total)
    for i in range(total):
        a = x0 + i * (seg_w + gap)
        d.rounded_rectangle([a, 230, a + seg_w, 240], 5, fill=(255, 255, 255, 60))
        fill = 1.0 if i < n_done else (progress if i == n_done else 0)
        if fill > 0:
            d.rounded_rectangle([a, 230, a + seg_w * fill, 240], 5, fill=ACCENT)


def draw(seg, t, dur, words, t_total, total, stories, date_label):
    kind = seg["kind"]
    color = color_for(seg) if kind == "story" else (255, 214, 10)
    base = background(color).copy()
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    n = seg.get("n", 0) if kind == "story" else (0 if kind == "hook" else stories)
    _header(d, min(1.0, t / max(dur, 0.1)), n - 1 if kind == "story" else n, stories,
            f"{date_label}  ·  {stories} STORIES  ·  30 SECONDS")
    a = ease(t / 0.4)
    glow = None
    if kind != "outro":
        draw_brand(d, t_total, total)
    if kind == "hook":
        s = 0.85 + 0.15 * ease(t / 0.3)
        lines = seg["headline"].split("\n")
        f = font("Black", int(150 * s))
        y = 640
        for i, ln in enumerate(lines):
            d.text((90, y), ln, font=f, fill=ACCENT if i == len(lines) - 1 else (255, 255, 255))
            y += int(160 * s)
        tags = [str(x.get("tag", "WORLD")).upper() for x in seg.get("_stories", [])] or ["WORLD", "TECH", "SCIENCE"]
        tf = font("Black", 32)
        x = 90
        for i, tg in enumerate(tags):
            if t < 0.3 + 0.2 * i:
                break
            tw = d.textlength("● " + tg, font=tf)
            st = seg.get("_stories", [])
            col = tuple(st[i]["color"]) if i < len(st) and st[i].get("color") else COLORS.get(tg, OTHER[i % len(OTHER)])
            d.rounded_rectangle([x, y + 70, x + tw + 50, y + 140], 35, fill=col)
            d.text((x + 25, y + 86), "● " + tg, font=tf, fill=(255, 255, 255))
            x += tw + 80
        glow = draw_captions(d, words, t, y=CAPTION_Y)
    elif kind == "story":
        card = _card(seg["n"], stories, str(seg.get("tag", "WORLD")).upper(), seg["headline"],
                     "|".join(sorted(_highlights(seg))), seg.get("voice", ""), seg.get("source", ""),
                     color)
        off = int((1 - a) * 120)
        if a < 1:
            card = card.copy()
            card.putalpha(card.getchannel("A").point(lambda v: int(v * a)))
        base.alpha_composite(card, (CARD_X - 70, CARD_TOP - 70 + off))
        glow = draw_captions(d, words, t, y=CAPTION_Y)
    else:  # outro
        f = font("Black", 104)
        y = 640
        for i, ln in enumerate(["WHICH STORY", "MATTERS MOST?"]):
            d.text((90, y), ln, font=f, fill=ACCENT if i else (255, 255, 255))
            y += 140
        d.text((90, y + 40), "Comment 1, 2 or 3", font=font("Bold", 56), fill=(220, 225, 235))
        bf = font("Black", 40)
        bt = "FOLLOW FOR DAILY BRIEFINGS"
        bw = d.textlength(bt, font=bf)
        d.rounded_rectangle([90, y + 180, 90 + bw + 100, y + 280], 50, fill=ACCENT)
        d.text((140, y + 202), bt, font=bf, fill=INK)
        d.text((90, y + 330), "@thescrollclub.official", font=font("Bold", 44), fill=(255, 255, 255))
    if glow:
        base = add_glow(base, glow)
    return Image.alpha_composite(base, img)
