"""No-repeat guard: what the page has already posted, read from Instagram itself.

Two jobs:
- posted_today(): was a post of this type already published today (Central time)?
  Stops a late backup run from posting the same carousel twice.
- repeats(): does a new fact/hook match one we already posted? Every caption carries
  the full list (strategy 20), so old captions show every fact we've used.
Never breaks a run: if Instagram can't be read, it just says "nothing posted".
"""
import datetime as dt
import os
import re

import requests

_CACHE = None
STOP = set("""about after again also always another around because been before being
between both could does doing down each even every from have here into just like
look make many more most much never only other over same should some still such
than that their them then there these they thing things this those through very
want were what when where which while will with would your yours you're it's that's
follow comments comment tell save swipe scroll club thescrollclub read full list
here's the and are has was its for not but all any can did how why who our out
get got let too off yet now new one two own per via""".split())
NUM = {"1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six",
       "7": "seven", "8": "eight", "9": "nine", "10": "ten"}


def _words(text):
    out = set()
    for w in re.findall(r"[a-z0-9']+", (text or "").lower()):
        w = NUM.get(w.strip("'"), w.strip("'"))
        if len(w) < 3 or w in STOP:
            continue
        # plurals: octopuses -> octopus, boxes -> box, hearts -> heart (not octopus/bus/this)
        if len(w) >= 6 and w.endswith(("sses", "uses", "xes", "ches", "shes")):
            w = w[:-2]
        elif len(w) >= 5 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
            w = w[:-1]
        out.add(w)
    return out


def posts(limit=250, fresh=False):
    """Newest first: [{"caption", "timestamp", "media_type"}]. Cached per run."""
    global _CACHE
    if _CACHE is not None and not fresh:
        return _CACHE
    from . import instagram
    found = []
    try:
        uid, tok = instagram._env()
        url = f"{instagram._host(tok)}/{instagram.VERSION}/{uid}/media"
        params = {"fields": "caption,timestamp,media_type", "limit": 50, "access_token": tok}
        while url and len(found) < limit:
            r = requests.get(url, params=params, timeout=30)
            if r.status_code >= 400:
                raise RuntimeError(f"{r.status_code} {r.text[:150]}")
            j = r.json()
            found += j.get("data", [])
            url, params = (j.get("paging") or {}).get("next"), None
    except BaseException as e:  # SystemExit too: no secrets locally
        print(f"[history] couldn't read past posts ({str(e)[:160]}); no repeat check this time")
        if not found:
            return []
    _CACHE = found
    print(f"[history] read {len(found)} past posts")
    return found


def _ct_date(ts):
    try:
        from zoneinfo import ZoneInfo
        t = dt.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S%z")
        return t.astimezone(ZoneInfo("America/Chicago")).date()
    except Exception:
        return None


def posted_today(media_type="CAROUSEL_ALBUM", fresh=True, hours=None):
    """Did a post of this type go out today (Central)? hours=(from, to) limits it to
    that part of the day, e.g. (0, 13) for the 10 AM carousel, (13, 24) for the 4 PM one."""
    from zoneinfo import ZoneInfo
    tz = ZoneInfo("America/Chicago")
    today = dt.datetime.now(tz).date()
    for p in posts(limit=50, fresh=fresh):
        if p.get("media_type") != media_type or _ct_date(p.get("timestamp", "")) != today:
            continue
        if hours is None:
            return True
        try:
            h = dt.datetime.strptime(p["timestamp"], "%Y-%m-%dT%H:%M:%S%z").astimezone(tz).hour
        except Exception:
            return True  # can't tell when: play safe and count it
        if hours[0] <= h < hours[1]:
            return True
    return False


def _facts():
    """Every line of every past caption, as (word set, text)."""
    out = []
    for p in posts():
        for line in re.split(r"[\n]+", p.get("caption") or ""):
            line = re.sub(r"^\s*\d+[.)]\s*", "", line).strip()
            w = _words(line)
            if len(w) >= 2 and not line.startswith("#") and "swipe through" not in line.lower():
                out.append((w, line))
    return out


def repeats(text, min_share=0.75):
    """The past caption line this text repeats, or None. Counts as a repeat when most
    of its key words (at least 2) sit in one line we already posted."""
    w = _words(text)
    if len(w) < 2:
        return None
    for past, line in _facts():
        hit = len(w & past)
        if hit >= 2 and hit / len(w) >= min_share:
            return line
    return None


def recent_text(max_chars=2500):
    """Past fact lines for a prompt ("never reuse these")."""
    seen, out, size = set(), [], 0
    for _, line in _facts():
        short = line.split(":")[0][:80]
        if short.lower() in seen:
            continue
        seen.add(short.lower())
        out.append(short)
        size += len(short) + 3
        if size > max_chars:
            break
    return " | ".join(out)
