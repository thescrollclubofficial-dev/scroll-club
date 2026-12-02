"""Which topic goes in which slot, leaning toward what performs best.

weekly_report.py writes state/topic_weights.json every Monday, e.g.
  {"weights": {"surprising facts": 1.4, "motivation": 0.7, ...}}
A weight of 2.0 means "about twice as often", 0.5 "about half as often".

Rules that keep the feed varied:
  - news stays every morning (not tuned)
  - midday and evening are always two different topics
  - a topic used yesterday is not used again today (also avoids repeated
    free-mode scripts, which change every 2 days)
Without a weights file (or all weights 1.0) it is the plain daily rotation.

To undo the leaning: delete state/topic_weights.json, or set every weight to 1.
"""
import datetime as dt
import functools
import json
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEIGHTS_FILE = os.path.join(ROOT, "state", "topic_weights.json")
MIN_W, MAX_W = 0.5, 2.0


@functools.lru_cache(maxsize=1)
def weights():
    try:
        with open(WEIGHTS_FILE) as f:
            w = json.load(f).get("weights", {})
    except (FileNotFoundError, json.JSONDecodeError):
        return {}
    return {k: min(MAX_W, max(MIN_W, float(v))) for k, v in w.items()}


def tuned(options):
    w = weights()
    return any(abs(w.get(o, 1.0) - 1.0) > 1e-6 for o in options)


def _weighted(rnd, options, w):
    total = sum(w.get(o, 1.0) for o in options)
    x = rnd.random() * total
    for o in options:
        x -= w.get(o, 1.0)
        if x <= 0:
            return o
    return options[-1]


ANCHOR = dt.date(2026, 12, 1)  # the day-by-day chain starts here, so every day agrees with its yesterday


def _pair(options, day, banned, w):
    pool = [o for o in options if o not in banned] or list(options)
    rnd = random.Random(f"{day.isoformat()}-video")
    first = _weighted(rnd, pool, w)
    rest = [o for o in pool if o != first] or [o for o in options if o != first]
    return first, _weighted(rnd, rest, w)


def daily_pair(options, day):
    """(midday topic, evening topic) for a day, leaning on the weights."""
    w = weights()
    d, pair = min(ANCHOR, day), ()
    while d <= day:
        pair = _pair(options, d, set(pair), w)
        d += dt.timedelta(days=1)
    return pair


def pick_one(options, day, salt, avoid=()):
    """One weighted topic for a day (used by the carousel)."""
    pool = [o for o in options if o not in avoid] or list(options)
    return _weighted(random.Random(f"{day.isoformat()}-{salt}"), pool, weights())
