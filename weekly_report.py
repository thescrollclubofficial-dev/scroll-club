"""The Scroll Club weekly performance report (runs Mondays ~8 AM Central).

Looks at every post from the last 7 days: likes, comments, saves, shares,
reach, views, and how many people commented a DM keyword (TOOLS, BUDGET...).
Writes reports/weekly-YYYY-MM-DD.md and nudges the topic mix toward what works
(state/topic_weights.json, read by make_video.py and make_carousel.py).

Examples:
  python weekly_report.py               # report + update the topic weights
  python weekly_report.py --no-tune     # report only, leave the weights alone
  python weekly_report.py --days 14     # look at the last 2 weeks
  python weekly_report.py --check       # just test the key and permissions

Needs IG_USER_ID and IG_ACCESS_TOKEN (same as posting).
"""
import argparse
import datetime as dt
import json
import os
import sys

from make_video import ROTATION, VIDEO_ROTATION
from scroll_club import insights, winners
from scroll_club.rotation import MAX_W, MIN_W, WEIGHTS_FILE

ROOT = os.path.dirname(os.path.abspath(__file__))
REPORTS = os.path.join(ROOT, "reports")
DM_LOG = os.path.join(ROOT, "state", "dm_log.json")
TUNED = list(dict.fromkeys(VIDEO_ROTATION + ROTATION))  # news stays fixed every morning
MIN_POSTS = 2      # a topic needs this many posts in the week before its weight moves
SMOOTH = 0.5       # how much of last week's weight to keep (0.5 = move halfway)


def load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def dms_sent(since):
    log = load_json(DM_LOG, {}).get("people", {})
    return sum(1 for v in log.values() if v.get("status") == "sent" and v.get("at", "") >= since.isoformat())


def by_group(posts, key):
    groups = {}
    for p in posts:
        groups.setdefault(p[key], []).append(p)
    rows = []
    for name, ps in groups.items():
        n = len(ps)
        rows.append({"name": name, "posts": n, "avg_score": sum(p["score"] for p in ps) / n,
                     "likes": sum(p["likes"] for p in ps), "comments": sum(p["comments"] for p in ps),
                     "saved": sum(p["saved"] for p in ps), "shares": sum(p["shares"] for p in ps),
                     "reach": sum(p["reach"] or 0 for p in ps),
                     "keyword_hits": sum(p["keyword_hits"] for p in ps)})
    return sorted(rows, key=lambda r: -r["avg_score"])


def new_weights(posts, old):
    """Topics that beat the weekly average get shown more, others less."""
    scored = [p for p in posts if p["topic"] in TUNED]
    if not scored:
        return dict(old), {}
    avg = sum(p["score"] for p in scored) / len(scored) or 1.0
    out, why = {}, {}
    for t in TUNED:
        ps = [p for p in scored if p["topic"] == t]
        prev = float(old.get(t, 1.0))
        if len(ps) < MIN_POSTS:
            out[t], why[t] = prev, f"only {len(ps)} post(s), kept"
            continue
        ratio = (sum(p["score"] for p in ps) / len(ps)) / avg
        target = min(MAX_W, max(MIN_W, ratio))
        out[t] = round(min(MAX_W, max(MIN_W, SMOOTH * prev + (1 - SMOOTH) * target)), 2)
        why[t] = f"{ratio:.2f}x the average"
    return out, why


def fmt(n):
    return "-" if n is None else f"{n:,}"


def write_report(day, acct, posts, prev_followers, sent, insights_ok, insights_error,
                 topics, formats, slots, old_w, new_w, why, tuned):
    L = [f"# The Scroll Club weekly report: week ending {day:%a %b %-d, %Y}", ""]
    total = lambda k: sum(p[k] or 0 for p in posts)
    follow = acct.get("followers_count")
    delta = "" if prev_followers is None or follow is None else f" ({follow - prev_followers:+,} this week)"
    L += [f"- **Followers:** {fmt(follow)}{delta}",
          f"- **Posts this week:** {len(posts)}",
          f"- **Likes:** {total('likes'):,} | **Comments:** {total('comments'):,}"
          + (f" | **Saves:** {total('saved'):,} | **Shares:** {total('shares'):,}"
             f" | **Reach:** {total('reach'):,}" if insights_ok else ""),
          f"- **DM keyword comments:** {total('keyword_hits'):,} | **DMs sent by the bot:** {sent:,}", ""]
    if not insights_ok:
        L += ["> Reach, saves and shares are missing: the Instagram key doesn't have the",
              "> *instagram_manage_insights* permission yet. Ranking uses likes, comments",
              "> and DM keywords until then (see README, Weekly report).", ""]
        if insights_error:
            L += [f"<!-- {insights_error} -->", ""]
    if not posts:
        L += ["No posts in this window, so nothing to rank and the topic mix was left alone.", ""]
        return "\n".join(L)

    L += ["## Top posts", "",
          "| # | Topic | Type | Posted (CT) | Likes | Comments | Saves | Shares | Reach | DM kw | Score |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    best = sorted(posts, key=lambda p: -p["score"])
    for i, p in enumerate(best[:5], 1):
        when = p["when"].astimezone(insights.CENTRAL)
        L.append(f"| {i} | [{p['topic']}]({p['link']}) | {p['format']} | {when:%a %-I %p} | {p['likes']} | "
                 f"{p['comments']} | {fmt(p['saved']) if insights_ok else '-'} | "
                 f"{fmt(p['shares']) if insights_ok else '-'} | {fmt(p['reach'])} | {p['keyword_hits']} | {p['score']} |")
    if len(best) > 5:
        w = best[-1]
        L += ["", f"Weakest: {w['topic']} {w['format']} \"{w['first_line']}\" ({w['score']} points): {w['link']}"]

    for title, rows in (("By topic", topics), ("By format", formats), ("By time slot", slots)):
        L += ["", f"## {title}", "", "| | Posts | Avg score | Likes | Comments | Saves | Shares | DM kw |",
              "|---|---|---|---|---|---|---|---|"]
        for r in rows:
            L.append(f"| {r['name']} | {r['posts']} | {r['avg_score']:.1f} | {r['likes']} | {r['comments']} | "
                     f"{r['saved'] if insights_ok else '-'} | {r['shares'] if insights_ok else '-'} | {r['keyword_hits']} |")

    L += ["", "## Topic mix for next week", ""]
    if not tuned:
        L.append("Not changed (run with tuning off).")
    else:
        L += ["| Topic | Last week | Next week | Why |", "|---|---|---|---|"]
        for t in TUNED:
            a, b = float(old_w.get(t, 1.0)), new_w.get(t, 1.0)
            arrow = "more" if b > a + 0.01 else "less" if b < a - 0.01 else "same"
            L.append(f"| {t} | {a:.2f} | {b:.2f} ({arrow}) | {why.get(t, '')} |")
        L += ["", "1.00 = normal share of slots, 2.00 = about twice as often, 0.50 = about half."
              " News stays every morning."]
    L += ["", "Score = likes + 2 x comments + 3 x saves + 4 x shares + 2 x DM keyword comments.", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--no-tune", action="store_true", help="don't change the topic weights")
    ap.add_argument("--check", action="store_true", help="only test the key and permissions")
    args = ap.parse_args()

    api = insights.Api()
    acct = api.account()
    if args.check:
        print(f"OK   key works for @{acct.get('username')} ({fmt(acct.get('followers_count'))} followers)")
        media = api.media_since(dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=args.days))
        print(f"OK   {len(media)} post(s) in the last {args.days} days")
        if media:
            got = api.media_insights(media[0]["id"])
            print("OK   insights: " + str(got) if api.insights_ok else
                  f"MISSING insights (reach/saves/shares): {api.insights_error}")
        return

    now = dt.datetime.now(dt.timezone.utc)
    day = now.astimezone(insights.CENTRAL).date()
    posts = insights.collect(api, args.days, now)
    stored = load_json(WEIGHTS_FILE, {})
    old_w = stored.get("weights", {})
    tune = not args.no_tune and bool(posts)
    new_w, why = new_weights(posts, old_w) if tune else (dict(old_w), {})

    topics = by_group(posts, "topic")
    report = write_report(day, acct, posts, stored.get("followers"), dms_sent(now - dt.timedelta(days=args.days)),
                          bool(api.insights_ok), api.insights_error, topics, by_group(posts, "format"),
                          by_group(posts, "slot"), old_w, new_w, why, tune)
    try:  # strategy 32: rank our own reels and tell the writer what to repeat
        won = winners.refresh(None, api, now) if posts else winners.load()
        report += winners.report_md(won)
    except Exception as e:
        print(f"::warning::winners: {e}")
    os.makedirs(REPORTS, exist_ok=True)
    path = os.path.join(REPORTS, f"weekly-{day.isoformat()}.md")
    with open(path, "w") as f:
        f.write(report)
    with open(os.path.join(REPORTS, "latest.md"), "w") as f:
        f.write(report)
    print(report)
    print(f"[report] saved {path}")

    history = stored.get("history", [])[-11:]
    history.append({"date": day.isoformat(), "weights": new_w,
                    "followers": acct.get("followers_count"), "posts": len(posts)})
    stored.update({"updated": day.isoformat(), "followers": acct.get("followers_count"),
                   "history": history, "insights": bool(api.insights_ok)})
    if tune:
        stored["weights"] = new_w
    os.makedirs(os.path.dirname(WEIGHTS_FILE), exist_ok=True)
    with open(WEIGHTS_FILE, "w") as f:
        json.dump(stored, f, indent=1)
        f.write("\n")
    print(f"[report] topic weights {'updated' if tune else 'unchanged'}: {stored.get('weights', {})}")


if __name__ == "__main__":
    sys.exit(main())
