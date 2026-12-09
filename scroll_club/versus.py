"""Fast "PAID vs FREE" list reel (strategy 09, from @shreya.ai.jugaad / @the_hootmedia).

Hook, then 4 quick cards (category: paid tool crossed out -> free alternative),
then the usual engagement ending. About 15-20 seconds, made to be rewatched/saved.

Runs on every 3rd day the "AI and tech tips" topic comes up, or any time with
  python make_video.py --pillar "paid vs free"
Add pairs to PAIRS below; only list free options that really are free.
"""
import datetime as dt

# (category, paid tool, free alternative, short note said aloud)
PAIRS = [
    ("Video editing", "Premiere Pro", "DaVinci Resolve", "its free version is used by pros"),
    ("Photo editing", "Photoshop", "Photopea", "it runs in your browser"),
    ("Office apps", "Microsoft Office", "LibreOffice", "it opens Word and Excel files"),
    ("Audio editing", "Adobe Audition", "Audacity", "free and open source"),
    ("Vector design", "Illustrator", "Inkscape", "free and open source"),
    ("Screen recording", "Camtasia", "OBS Studio", "free, no watermark"),
    ("3D modeling", "Maya", "Blender", "free and open source"),
    ("Passwords", "1Password", "Bitwarden", "its free plan syncs everywhere"),
    ("Writing help", "Grammarly Premium", "LanguageTool", "it has a free version"),
    ("Zip files", "WinZip", "7-Zip", "free and open source"),
    ("Notes", "Evernote", "Obsidian", "free for personal use"),
    ("UI design", "Sketch", "Figma", "it has a free plan"),
]
HOOKS = ["Stop paying for these tools.", "Paid tools vs their free twins.",
         "Save this before you buy software."]
PER_VIDEO = 4
TOPIC = "AI and tech tips"


def is_versus_day(day_ordinal):
    """Every 3rd appearance of the AI-tips topic (it appears every other day)."""
    return (day_ordinal // 2) % 3 == 0


def script(day_ordinal=None, n=None):
    from . import growth
    day = day_ordinal or dt.date.today().toordinal()
    n_sets = len(PAIRS) // PER_VIDEO
    # posts Wednesdays and Fridays: a new set each time (ordinal % 7: 3 = Wed, 5 = Fri)
    k = (2 * (day // 7) + (1 if day % 7 == 5 else 0)) % n_sets
    if n is not None:  # n-th time in make_video.CYCLE: a new set each time
        k = n % n_sets
    picks = PAIRS[k * PER_VIDEO:(k + 1) * PER_VIDEO]
    hook = HOOKS[k % len(HOOKS)]
    label = "PAID VS FREE"
    segs = [{"kind": "hook", "voice": hook, "headline": hook.upper(), "sub": label, "label": label}]
    for i, (cat, paid, free, note) in enumerate(picks, 1):
        segs.append({"kind": "versus", "n": i, "label": label, "category": cat,
                     "paid": paid, "free": free,
                     "voice": f"{cat}? Skip {paid}. Use {free}, {note}."})
    q_text, q_voice = growth.cta(TOPIC, day)
    segs.append({"kind": "outro", "voice": q_voice + " And follow The Scroll Club.",
                 "headline": q_text, "label": label})
    detail = "\n".join(f"{c}: {p} \u2192 {f} (free)" for c, p, f, _ in picks)
    caption = growth.caption(TOPIC, hook, q_voice, detail)
    return {"segments": segs, "caption": caption, "title": "paid-vs-free"}
