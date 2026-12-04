"""Read @thescrollclub.official's own post stats from the Instagram API.

Always available with the posting key: likes, comments, followers, and the
comment keywords people typed (TOOLS, BUDGET, FACTS, READY).
Needs the extra permission instagram_manage_insights (Facebook-login key) or
instagram_business_manage_insights (Instagram-login key): reach, views,
saves, shares. Without it the report still works on likes and comments.
"""
import datetime as dt
import re
from zoneinfo import ZoneInfo

import requests

from . import instagram
from .offers import BY_KEYWORD

CENTRAL = ZoneInfo("America/Chicago")

# Every caption ends with this topic's hashtags (growth.py / ambient.py), so the
# first matching tag tells us the topic.
TOPIC_TAGS = [
    ("news", "#worldnews"),
    ("aesthetic clips", "#calmvibes"),
    ("surprising facts", "#didyouknow"),
    ("AI and tech tips", "#aitools"),
    ("money and life hacks", "#moneytips"),
    ("motivation", "#selfimprovement"),
]
METRICS = ["reach", "views", "saved", "shares"]

# Points per action. Shares and saves are what Instagram rewards most.
POINTS = {"likes": 1, "comments": 2, "saved": 3, "shares": 4, "keyword_hits": 2}


def topic_of(caption):
    text = (caption or "").lower()
    for topic, tag in TOPIC_TAGS:
        if tag in text:
            return topic
    return "other"


def keyword_of(text):
    words = set(re.findall(r"[a-z0-9]+", (text or "").lower()))
    for kw in BY_KEYWORD:
        if kw.lower() in words:
            return kw
    return None


def parse_time(s):
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S%z")


def slot_of(when):
    h = when.astimezone(CENTRAL).hour
    if h < 11:
        return "morning"
    if h < 15:
        return "midday"
    if h < 18:
        return "afternoon"
    return "evening"


# First caption lines of the special reel formats, so the report can compare them.
STYLES = [
    ("depth", ("what if you",)),                                   # scroll_club/depth.py
    ("spot the fake", ("one of these facts is fake",)),            # scroll_club/fakefact.py
    ("paid vs free", ("stop paying for these tools", "paid tools vs their free twins",
                      "save this before you buy software")),       # scroll_club/versus.py
]


def format_of(m):
    """Post type plus its style, e.g. "reel: depth" or "carousel: tweet"."""
    cap = (m.get("caption") or "").strip().lower()
    if m.get("media_type") == "CAROUSEL_ALBUM":
        try:  # the 4 PM carousel alternates looks by date (make_carousel.py --style auto)
            from .tweetcard import is_tweet_day
            day = parse_time(m["timestamp"]).astimezone(CENTRAL).date()
            tweet = day >= dt.date(2026, 12, 3) and is_tweet_day(day.toordinal())  # tweet look began Dec 3
            return "carousel: tweet" if tweet else "carousel: classic"
        except (KeyError, ValueError, ImportError):
            return "carousel"
    if m.get("media_type") == "IMAGE":
        return "image: sketch" if "#visualthinking" in cap else "image"
    if "#visualthinking" in cap:  # scroll_club/sketch.py
        return "reel: sketch"
    # "+ hook clip" = the reel opened with a "wait for it" clip (scroll_club/anticipation.py)
    hook = " + hook clip" if "hook clip:" in cap else ""
    if "#lifelessons" in cap:  # scroll_club/story.py parables
        return "reel: parable" + hook
    if "#truestory" in cap:  # scroll_club/story.py
        return "reel: true story" + hook
    if topic_of(cap) == "aesthetic clips":
        return "reel: aesthetic"
    for name, starts in STYLES:
        if cap.startswith(starts):
            return f"reel: {name}" + hook
    return "reel" + hook


class Api:
    def __init__(self):
        self.uid, self.tok = instagram._env()
        self.base = f"{instagram._host(self.tok)}/{instagram.VERSION}"
        self.insights_ok = None   # unknown until the first try
        self.insights_error = ""

    def get(self, path, **params):
        params["access_token"] = self.tok
        return instagram._check(requests.get(f"{self.base}/{path}", params=params, timeout=30))

    def pages(self, path, **params):
        data = self.get(path, **params)
        while True:
            yield from data.get("data", [])
            nxt = data.get("paging", {}).get("next")
            if not nxt:
                return
            data = instagram._check(requests.get(nxt, timeout=30))

    def account(self):
        return self.get(self.uid, fields="username,followers_count,media_count")

    def media_since(self, since):
        out = []
        fields = ("id,timestamp,caption,media_type,media_product_type,permalink,"
                  "like_count,comments_count")
        for m in self.pages(f"{self.uid}/media", fields=fields, limit=50):
            if parse_time(m["timestamp"]) < since:
                break  # newest first
            out.append(m)
        return out

    def media_insights(self, media_id):
        """{'reach': .., 'views': .., 'saved': .., 'shares': ..} or {} if not allowed."""
        if self.insights_ok is False:
            return {}
        # Some metrics don't exist for every post type, so fall back to smaller sets.
        for metrics in (METRICS, ["reach", "saved", "shares"], ["reach"]):
            try:
                d = self.get(f"{media_id}/insights", metric=",".join(metrics))
            except RuntimeError as e:
                msg = str(e)
                if "(#10)" in msg or "permission" in msg.lower() or "(#200)" in msg or "OAuth" in msg:
                    self.insights_ok, self.insights_error = False, msg[:300]
                    return {}
                continue
            self.insights_ok = True
            out = {}
            for row in d.get("data", []):
                vals = row.get("values") or [{}]
                out[row["name"]] = row.get("total_value", {}).get("value", vals[0].get("value", 0)) or 0
            return out
        return {}

    def keyword_hits(self, media_id):
        hits = {}
        try:
            for c in self.pages(f"{media_id}/comments", fields="text,username", limit=50):
                kw = keyword_of(c.get("text"))
                if kw:
                    hits[kw] = hits.get(kw, 0) + 1
        except RuntimeError:
            pass
        return hits


def collect(api, days, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    posts = []
    for m in api.media_since(now - dt.timedelta(days=days)):
        when = parse_time(m["timestamp"])
        ins = api.media_insights(m["id"])
        hits = api.keyword_hits(m["id"]) if m.get("comments_count") else {}
        p = {
            "id": m["id"], "link": m.get("permalink", ""), "when": when,
            "topic": topic_of(m.get("caption")), "format": format_of(m), "slot": slot_of(when),
            "first_line": (m.get("caption") or "").strip().split("\n")[0][:80],
            "likes": m.get("like_count", 0) or 0, "comments": m.get("comments_count", 0) or 0,
            "reach": ins.get("reach"), "views": ins.get("views"),
            "saved": ins.get("saved", 0), "shares": ins.get("shares", 0),
            "keyword_hits": sum(hits.values()), "keywords": hits,
        }
        p["score"] = sum(POINTS[k] * (p.get(k) or 0) for k in POINTS)
        posts.append(p)
    return posts
