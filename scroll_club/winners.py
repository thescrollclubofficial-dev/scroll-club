"""32 Double down on our own winners (DM'd 6-10 Dec: @thehighset "give your Instagram to
Claude" audit prompts, @swastik.nandakumar "look at your data, find what's working, do
more of it", @scottsmithyta "a Part 2 while the first one is still getting views").

Every Monday the weekly report (weekly_report.py) calls refresh(): it ranks our own
Reels from the last 3 weeks (views when the key allows it, else likes + comments),
asks Claude what our best ones have in common that the worst ones don't, and saves
state/winners.json. The script writer then adds lesson(topic) to every reel prompt:
our own best hooks (as patterns, never repeated word for word) plus what repeats.
When one reel clearly beat the rest (2x the median), Claude is also told it may make
a follow-up reel on it ("Part 2: ...") the next time that topic comes up in the
1-3 days after the report.
Without ANTHROPIC_API_KEY it still saves the ranking (no lessons).
"""
import datetime as dt
import json
import os
import statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "state", "winners.json")
DAYS = 21
MIN_POSTS = 6  # fewer than this and the numbers mean nothing yet

PROMPT = """These are Instagram Reels from our faceless page "The Scroll Club", ranked by
{measure} (best first). Each line: score | topic | format | first caption line (the hook).

BEST:
{best}

WORST:
{worst}

Act as our Instagram strategist and be honest. Compare the best with the worst: hook
style, topic, format, length of the hook, wording. What keeps repeating in the best
ones that the worst ones lack? Only claim what these lines show.
Return ONLY JSON:
{{"repeat": ["3 short lessons: what to do more of, as reusable patterns"],
  "drop": ["up to 2 short lessons: what to stop doing"],
  "ideas": ["5 new reel ideas built on what repeats, one line each, each naming which
            best reel it comes from"]}}"""


def _measure(p):
    return p["views"] if p.get("views") is not None else p["likes"] + 2 * p["comments"]


def _banned(text):
    return "fake" in (text or "").lower()


def rank(posts):
    # Spot-the-fake reels are retired (user, 9 Dec): never hold them up as a model.
    reels = [p for p in posts if (p.get("format") or "").startswith("reel") and p.get("topic")
             and not _banned(p.get("first_line"))]
    return sorted(reels, key=_measure, reverse=True)


def refresh(posts=None, api=None, now=None):
    """posts: insights.collect() rows. Returns the saved dict, or None if too few posts."""
    from . import insights, writer
    now = now or dt.datetime.now(dt.timezone.utc)
    if posts is None or not posts or min(p["when"] for p in posts) > now - dt.timedelta(days=DAYS - 1):
        posts = insights.collect(api or insights.Api(), DAYS, now)
    ranked = rank(posts)
    if len(ranked) < MIN_POSTS:
        print(f"[winners] only {len(ranked)} reels with numbers; need {MIN_POSTS}. Skipped.")
        return None
    views = any(p.get("views") is not None for p in ranked)
    measure = "views" if views else "likes + 2x comments"
    line = lambda p: f"{_measure(p)} | {p['topic']} | {p['format']} | {p['first_line']}"
    k = max(3, min(5, len(ranked) // 3))
    best, worst = ranked[:k], ranked[-k:]
    med = statistics.median(_measure(p) for p in ranked) or 0
    # Only written reels can get a Part 2 (news and aesthetic clips are made another way).
    top = next((p for p in ranked if p["topic"] not in ("news", "aesthetic clips")), ranked[0])
    out = {"date": now.date().isoformat(), "measure": measure, "median": med,
           "best": [{"hook": p["first_line"], "topic": p["topic"], "format": p["format"],
                     "score": _measure(p), "link": p.get("link", "")} for p in best],
           "part2": ({"hook": top["first_line"], "topic": top["topic"], "score": _measure(top)}
                     if top["topic"] not in ("news", "aesthetic clips")
                     and _measure(top) >= 2 * max(med, 1) else None),
           "repeat": [], "drop": [], "ideas": []}
    try:
        got = writer._claude(PROMPT.format(measure=measure, best="\n".join(map(line, best)),
                                           worst="\n".join(map(line, worst))))
        for key in ("repeat", "drop", "ideas"):
            if isinstance((got or {}).get(key), list):
                out[key] = [str(x) for x in got[key]][:5]
    except Exception as e:
        print(f"[winners] Claude analysis skipped ({e})")
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print(f"[winners] saved {len(best)} best reels, {len(out['repeat'])} lessons"
          + (f", part 2 idea: {out['part2']['hook']}" if out["part2"] else ""))
    return out


def load():
    try:
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def lesson(topic, today=None):
    """Extra prompt text for the script writer, or '' when there is nothing yet."""
    w = load()
    if not w.get("best"):
        return ""
    today = today or dt.date.today()
    try:
        age = (today - dt.date.fromisoformat(w["date"])).days
    except (KeyError, ValueError):
        return ""
    if age > 14:  # stale: the weekly report stopped running
        return ""
    best = [b for b in w["best"] if not _banned(b.get("hook"))]
    if not best:
        return ""
    hooks = "\n".join(f"- \"{b['hook']}\" ({b['topic']})" for b in best[:3])
    text = ("\n\nOur OWN best reels lately (by " + w.get("measure", "views") + "). Build on "
            "what they share; never reuse their words:\n" + hooks)
    rep = [x for x in w.get("repeat", []) if not _banned(x)]
    drop = [x for x in w.get("drop", []) if not _banned(x)]
    if rep:
        text += "\nWhat keeps working for us:\n" + "\n".join(f"- {x}" for x in rep[:3])
    if drop:
        text += "\nStop doing:\n" + "\n".join(f"- {x}" for x in drop[:2])
    p2 = w.get("part2")
    # One "Part 2" per week, on the first day of the week after the report that the
    # winner's topic comes up (topics rotate every other day, so it's day 2 or 3).
    if p2 and p2.get("topic") == topic and 1 <= age <= 3 and not w.get("part2_done"):
        text += (f"\nOur reel \"{p2['hook']}\" beat everything else this week. Make THIS reel "
                 "its follow-up: a NEW true point on the same subject, hook starting with "
                 "\"Part 2:\". Do not repeat what part 1 said.")
    return text


def report_md(w):
    if not w:
        return ""
    lines = ["", "## What works for us (double down)", "",
             f"Ranked by {w['measure']} over the last {DAYS} days. The script writer now builds on these.", ""]
    lines += [f"{i}. [{b['hook']}]({b['link']}) ({b['topic']}, {b['score']})" if b.get("link")
              else f"{i}. {b['hook']} ({b['topic']}, {b['score']})" for i, b in enumerate(w["best"], 1)]
    if w.get("repeat"):
        lines += ["", "**Repeat**", ""] + [f"- {x}" for x in w["repeat"]]
    if w.get("drop"):
        lines += ["", "**Stop**", ""] + [f"- {x}" for x in w["drop"]]
    if w.get("ideas"):
        lines += ["", "**Ideas built on our winners**", ""] + [f"- {x}" for x in w["ideas"]]
    if w.get("part2"):
        lines += ["", f"Part 2 coming this week for: {w['part2']['hook']}"]
    return "\n".join(lines) + "\n"
