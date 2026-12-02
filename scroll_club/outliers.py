"""06 Viral outlier research: copy the system, not the video.

For every page in competitors.txt, pull its last posts with Instagram's
Business Discovery API (public numbers of other business/creator accounts,
using our own token), and flag the posts that did 3x or more that page's
normal (median) engagement. Then look at what the winners have in common:
format, hook style, caption length, call to action, posting day.

Output (in research/):
  outliers-YYYY-MM-DD.md   readable report
  latest.json              top outlier hooks per topic; growth.py feeds these
                           into the Claude script prompt as inspiration

Needs the same IG_USER_ID / IG_ACCESS_TOKEN secrets as posting.
Only works with a Facebook-login / system-user token (starts with EAA).
Other pages must be business or creator accounts, or Instagram hides them.
"""
import datetime as dt
import json
import os
import re
import statistics
import time
from collections import Counter

import requests

VERSION = os.environ.get("IG_API_VERSION", "v23.0")
HOST = os.environ.get("IG_GRAPH_HOST", "https://graph.facebook.com")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "research")
THRESHOLD = float(os.environ.get("OUTLIER_X", "3"))
POSTS = int(os.environ.get("OUTLIER_POSTS", "50"))

FIELDS = ("business_discovery.username({u}){{username,name,followers_count,media_count,"
          "media.limit({n}){{caption,like_count,comments_count,media_type,"
          "media_product_type,timestamp,permalink}}}}")


# ---------------------------------------------------------------- inputs
def load_competitors(path=None):
    """competitors.txt: '[topic]' headers, then one @handle per line."""
    path = path or os.path.join(ROOT, "competitors.txt")
    topic, out = "general", []
    for line in open(path, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            topic = line[1:-1].strip()
            continue
        out.append((topic, line.lstrip("@").strip()))
    return out


def fetch(username, uid, tok):
    url = f"{HOST}/{VERSION}/{uid}"
    params = {"fields": FIELDS.format(u=username, n=POSTS), "access_token": tok}
    r = requests.get(url, params=params, timeout=60)
    if r.status_code >= 400:
        try:
            msg = r.json()["error"]["message"]
        except Exception:
            msg = r.text[:200]
        raise RuntimeError(msg)
    return r.json()["business_discovery"]


# ---------------------------------------------------------------- scoring
def score(p):
    """Comments count double: they are harder to get and the algorithm rewards them.
    Returns None when the page hides like counts on that post."""
    if "like_count" not in p:
        return None
    return p.get("like_count", 0) + 2 * p.get("comments_count", 0)


def find_outliers(media, x=THRESHOLD):
    scored = [(score(p), p) for p in media]
    scored = [(s, p) for s, p in scored if s is not None]
    if len(scored) < 8:
        return None, []
    med = statistics.median(s for s, _ in scored) or 1
    hits = [dict(p, score=s, x=round(s / med, 1)) for s, p in scored if s >= x * med]
    return med, sorted(hits, key=lambda p: -p["x"])


# ---------------------------------------------------------------- patterns
def first_line(caption):
    for line in (caption or "").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            return line[:140]
    return ""


HOOK_RULES = [
    ("number / list", r"^\W*\d+|\b(top \d+|\d+ (ways|things|tools|apps|facts|habits|tips|prompts|websites|signs|steps))\b"),
    ("money / dollar figure", r"[$₹€£]\s?\d|\b\d+k\b|\bmillion|\bbillion|\bsalary|\bincome|\brich\b"),
    ("question", r"\?"),
    ("counterintuitive / secret", r"\b(nobody|no one|secret|they don'?t|stop|never|wrong|actually|myth|truth|hidden)\b"),
    ("you-focused", r"^\W*(you|your|if you)\b"),
    ("how-to", r"\bhow (to|i)\b"),
    ("free / paid", r"\bfree\b|\bpaid\b|\bvs\.?\b"),
]


def hook_types(text):
    t = text.lower()
    hits = [name for name, rx in HOOK_RULES if re.search(rx, t)]
    return hits or ["statement"]


def has_comment_cta(caption):
    return bool(re.search(r"\b[Cc]omment\s+[\"'“]?[A-Z0-9]{2,}", caption or ""))


def length_bucket(caption):
    n = len((caption or "").split())
    return "short (<40 words)" if n < 40 else "medium (40-120)" if n <= 120 else "long (120+)"


def fmt(p):
    if p.get("media_product_type") == "REELS":
        return "Reel"
    return {"CAROUSEL_ALBUM": "Carousel", "IMAGE": "Photo", "VIDEO": "Video"}.get(p.get("media_type"), "Other")


def traits(p):
    cap = p.get("caption") or ""
    day = dt.datetime.strptime(p["timestamp"][:19], "%Y-%m-%dT%H:%M:%S").strftime("%A")
    t = [f"format: {fmt(p)}", f"caption: {length_bucket(cap)}", f"day: {day}"]
    t += [f"hook: {h}" for h in hook_types(first_line(cap))]
    t.append("cta: comment-keyword" if has_comment_cta(cap) else "cta: none/other")
    return t


def lift_table(all_posts, winners, min_count=2):
    """How over-represented each trait is among winners vs all posts."""
    base = Counter(t for p in all_posts for t in set(traits(p)))
    win = Counter(t for p in winners for t in set(traits(p)))
    rows = []
    for t, w in win.items():
        if w < min_count:
            continue
        share_w = w / len(winners)
        share_b = base[t] / len(all_posts)
        rows.append((share_w / share_b if share_b else 0, t, share_w, share_b))
    return sorted(rows, reverse=True)


# ---------------------------------------------------------------- Claude (optional)
def claude_summary(winners):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key or not winners:
        return None
    listing = "\n".join(
        f"- [{w['topic']}] @{w['account']} {w['x']}x, {fmt(w)}: {first_line(w.get('caption'))}"
        for w in winners[:40])
    prompt = (
        "These Instagram posts did 3x+ their own page's normal engagement. "
        "For a faceless page that posts short Reels about facts, AI tips, money hacks, "
        "motivation and world news: 1) list the 5 patterns they share (hook, topic angle, "
        "format), one line each; 2) write 6 new hooks (max 8 words) that use those patterns "
        "for our topics. Do not copy any hook word for word. Plain text, short.\n\n" + listing)
    try:
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=90,
                          headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                                   "content-type": "application/json"},
                          json={"model": os.environ.get("SCROLL_CLUB_MODEL", "claude-haiku-5-5"),
                                "max_tokens": 1200,
                                "messages": [{"role": "user", "content": prompt}]})
        r.raise_for_status()
        return "".join(b.get("text", "") for b in r.json()["content"]).strip()
    except Exception as e:
        print(f"[outliers] Claude summary skipped: {e}")
        return None


# ---------------------------------------------------------------- used by writer.py
def trending(topic, n=5):
    """Hooks that recently did 3x+ on competitor pages (research/latest.json,
    written weekly by find_outliers.py). Only used when Claude writes scripts."""
    path = os.path.join(OUT, "latest.json")
    try:
        hooks = json.load(open(path, encoding="utf-8"))["hooks"].get(topic, [])[:n]
    except Exception:
        return ""
    if not hooks:
        return ""
    lines = "\n".join(f'- "{h["hook"]}" ({h["x"]}x their usual)' for h in hooks)
    return ("\n\nHooks that are breaking out on similar pages this week. Copy the PATTERN "
            "(structure, angle), never the words:\n" + lines)


# ---------------------------------------------------------------- report
def run(competitors=None, uid=None, tok=None):
    uid = uid or os.environ.get("IG_USER_ID")
    tok = (tok or os.environ.get("IG_ACCESS_TOKEN") or "").strip()
    if not uid or not tok:
        raise SystemExit("Missing IG_USER_ID / IG_ACCESS_TOKEN (same secrets as posting).")
    competitors = competitors or load_competitors()

    accounts, all_posts, winners, skipped = [], [], [], []
    for topic, user in competitors:
        try:
            bd = fetch(user, uid, tok)
        except Exception as e:
            print(f"[outliers] @{user}: skipped ({e})")
            skipped.append((user, str(e)[:120]))
            continue
        media = bd.get("media", {}).get("data", [])
        med, hits = find_outliers(media)
        for p in media:
            p.update(topic=topic, account=user)
        all_posts += [p for p in media if score(p) is not None]
        for h in hits:
            h.update(topic=topic, account=user)
        winners += hits
        accounts.append({"topic": topic, "user": user, "followers": bd.get("followers_count"),
                         "posts": len(media), "median": med, "outliers": len(hits)})
        print(f"[outliers] @{user}: {len(media)} posts, median {med}, {len(hits)} outliers")
        time.sleep(1)  # be gentle with the rate limit

    winners.sort(key=lambda p: -p["x"])
    today = dt.date.today().isoformat()
    os.makedirs(OUT, exist_ok=True)
    md = render_md(today, accounts, all_posts, winners, skipped, claude_summary(winners))
    path = os.path.join(OUT, f"outliers-{today}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(md)

    latest = {"date": today, "hooks": {}}
    for w in winners:
        hook = first_line(w.get("caption"))
        if hook:
            latest["hooks"].setdefault(w["topic"], [])
            if len(latest["hooks"][w["topic"]]) < 8:
                latest["hooks"][w["topic"]].append(
                    {"hook": hook, "x": w["x"], "format": fmt(w), "url": w["permalink"]})
    with open(os.path.join(OUT, "latest.json"), "w", encoding="utf-8") as f:
        json.dump(latest, f, indent=2, ensure_ascii=False)
    print(f"[outliers] report: {path}")
    return path


def _n(v):
    return "?" if v is None else f"{v:,.0f}"


def render_md(today, accounts, all_posts, winners, skipped, summary):
    L = [f"# Viral outliers, {today}", "",
         f"Posts that did **{THRESHOLD:g}x or more** their own page's median engagement "
         f"(likes + 2 x comments), last {POSTS} posts per page. Copy the *system*, never the video.", ""]
    if summary:
        L += ["## Patterns (Claude)", "", summary, ""]
    if all_posts and winners:
        L += ["## What the winners have in common", "",
              "| Trait | Share of outliers | Share of all posts | Lift |", "|---|---|---|---|"]
        for lift, t, sw, sb in lift_table(all_posts, winners)[:15]:
            L.append(f"| {t} | {sw:.0%} | {sb:.0%} | {lift:.1f}x |")
        L += ["", "Lift above 1.0x means the trait shows up more often in breakout posts than usual.", ""]
    L += ["## Top outliers", "", "| x median | Page | Format | Hook (first caption line) |", "|---|---|---|---|"]
    for w in winners[:40]:
        hook = first_line(w.get("caption")).replace("|", "/")
        L.append(f"| [{w['x']}x]({w['permalink']}) | @{w['account']} ({w['topic']}) | {fmt(w)} | {hook} |")
    if not winners:
        L.append("| - | none found | | |")
    L += ["", "## Pages checked", "", "| Page | Topic | Followers | Posts read | Median score | Outliers |",
          "|---|---|---|---|---|---|"]
    for a in accounts:
        L.append(f"| @{a['user']} | {a['topic']} | {_n(a['followers'])} | {a['posts']} | {_n(a['median'])} | {a['outliers']} |")
    if skipped:
        L += ["", "## Skipped", "", "Usually: the page is a personal account, private, or the name changed. "
              "Edit competitors.txt.", ""]
        L += [f"- @{u}: {e}" for u, e in skipped]
        if any("permission" in e for _, e in skipped):
            L += ["", "**\"Application does not have permission\"** means the Instagram key can post but "
                  "can't read other pages. It needs a key made with the Facebook-login permissions "
                  "`instagram_basic`, `pages_show_list` and `pages_read_engagement` (see README)."]
    return "\n".join(L) + "\n"
