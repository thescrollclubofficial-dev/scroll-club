"""The Scroll Club daily post check (runs every evening in GitHub's cloud).

Looks at what actually went out today (Central time) and compares it with the
schedule:
  8 AM   news Story only      (from 13 Dec; before that a news Reel + Story + YouTube Short)
  Dec 20-29: ONLY the 3 AI niche Reels (scroll_club/niches.py): 12 PM + 7 PM, + 9 PM on Sat/Sun;
         no news Story on those days (owner, Dec 19)
  12 PM  topic Reel           (+ Story + YouTube Short)
         parable Reel, 1 day in 4 from 6 Dec (+ Story + YouTube Short)
  10 AM  story carousel (true story / life lesson), from 16 Dec (+ Story)  } OFF from 16 Dec unless
  4 PM   carousel             (+ Story)                                     } repo variable CAROUSELS=true
         sketch image, Tue + Fri from 8 Dec (+ Story)
  7 PM   topic Reel           (+ Story + YouTube Short)
  9 PM   trend Reel, when TREND_REELS=true (+ Story + YouTube Short)
Mondays also: 6:13 AM copy-the-system research run (systems.yml, posts nothing).

Each slot is started by GitHub's own schedule and by the outside timer
(cron-job.org, 8 AM / 10 AM / 12 PM / 4 PM / 7 PM / 9 PM trend); the second one skips, so skipped
runs are normal and not reported.

Sources: Instagram API (posts + live Stories), the YouTube channel's public
feed, and today's GitHub Actions runs (errors and warnings in their logs).
It only reads: it never re-posts anything.

Writes the report to the job summary and as a comment on the issue
"Daily post check" (GitHub emails you about it), and exits with an error when
something is missing, so the run shows red and GitHub sends a failure email.

  python check_posts.py                   # today (before 6 AM: yesterday)
  python check_posts.py --date 2026-12-03 # another day (Stories only exist for 24 h)
  python check_posts.py --no-issue        # print only
"""
import argparse
import datetime as dt
import os
import re
import sys
from zoneinfo import ZoneInfo

import requests

CT = ZoneInfo("America/Chicago")
UTC = dt.timezone.utc
YT_CHANNEL = os.environ.get("YT_CHANNEL_ID", "UCdX88FwrgeknheqbkNdwPlw")
REPO = os.environ.get("GITHUB_REPOSITORY", "thescrollclubofficial-dev/scroll-club")
ISSUE_TITLE = "Daily post check"
OWNER = REPO.split("/")[0]
ON_TIME_MIN = 60          # later than this after the slot's time counts as late
PARABLE_START = dt.date(2026, 12, 6)   # scroll_club/story.py
CYCLE_START = dt.date(2026, 12, 9)     # make_video.CYCLE: parables became a normal slot format
TREND_ONCE = dt.date(2026, 12, 10)     # trends.yml: only the 9:07 PM trend Reel from this day
SKETCH_START = dt.date(2026, 12, 8)    # scroll_club/sketch.py
MORNING_CAROUSEL_START = dt.date(2026, 12, 16)  # carousel.yml slot "morning" (strategy 36)
CAROUSELS_OFF = dt.date(2026, 12, 16)  # user: "stop all carousels" (carousel.yml, var CAROUSELS)
AI_SWAP_START = dt.date(2026, 12, 20) # make_video.py: 12 PM AI story, 7 PM sketch, 9 PM 2nd AI story (owner, Dec 19)
NIGHT_AI_START = dt.date(2026, 12, 19) # trends.yml: the 9 PM run makes an AI story (var NIGHT_REEL=trend = old trend reel)
NICHE_START = dt.date(2026, 12, 20)  # scroll_club/niches.py: only the 3 AI niches, 2 Reels Mon-Fri, 3 Sat-Sun, no news Story (owner, Dec 19)
NICHE_END = dt.date(2026, 12, 29)
CARTOON_START = dt.date(2026, 12, 17)  # scroll_club/cartoon.py: extra cartoon Reel daily after 12 PM (var CARTOONS)


# ------------------------------------------------------------------ the plan
NEWS_STORY_START = dt.date(2026, 12, 13)  # make_video.py: the morning news is a Story only


GUESS_START = dt.date(2026, 12, 21)  # make_video.guess_after: guess-the-animal Reel right after the 7 PM run (owner, Dec 20)


def expected(day):
    """All slots for one day, with the guess-the-animal Reel added to the 7 PM slot."""
    slots = list(_expected(day))
    if day >= GUESS_START and os.environ.get("HAS_AI_KEY", "").strip().lower() == "true":
        for i, s in enumerate(slots):
            if s[1] == 19 and s[2] == "REEL":
                slots[i] = (s[0] + " + guess-the-animal Reel", s[1], s[2], s[3] + 1) + tuple(s[4:])
                break
    return slots


def _expected(day):
    """Slots for one day: (label, hour, kind, how many, story?, youtube?)."""
    if NICHE_START <= day <= NICHE_END:  # 12 PM + 7 PM niche Reels; the 9 PM one (trends.yml) Sat/Sun only
        slots = [("12 PM AI niche Reel", 12, "REEL", 1, True, True),
                 ("7 PM AI niche Reel", 19, "REEL", 1, True, True)]
        if day.weekday() >= 5 and os.environ.get("TREND_REELS", "").strip().lower() == "true":
            slots.append(("9 PM AI niche Reel", 21, "REEL", 1, True, True))
        return slots
    parable = PARABLE_START <= day < CYCLE_START and day.toordinal() % 4 == 2
    cartoon = (day >= CARTOON_START and os.environ.get("CARTOONS", "").strip().lower() != "false"
               and os.environ.get("HAS_AI_KEY", "").strip().lower() == "true")  # AI story Reel needs the OpenRouter key
    sketch = day >= SKETCH_START and day.weekday() in (1, 4)
    slots = [("8 AM news Reel", 8, "REEL", 1, True, True)] if day < NEWS_STORY_START else []
    carousels = day < CAROUSELS_OFF or os.environ.get("CAROUSELS", "").strip().lower() == "true"
    if carousels and day >= MORNING_CAROUSEL_START:
        slots.append(("10 AM story carousel", 10, "CAROUSEL_ALBUM", 1, True, False))
    if day >= AI_SWAP_START: # midday is the AI story Reel only (no zoom/depth reel)
        slots.append(("12 PM AI story Reel", 12, "REEL", 1, True, True))
    else:
        slots.append(("12 PM Reel" + (" + parable Reel" if parable else "") + (" + cartoon Reel" if cartoon else ""),
                      12, "REEL", 1 + parable + cartoon, True, True))
    if carousels:
        slots.append(("4 PM carousel", 16, "CAROUSEL_ALBUM", 1, True, False))
    if sketch:
        slots.append(("4 PM sketch image", 16, "IMAGE", 1, True, False))
    slots.append(("7 PM sketch Reel" if day >= AI_SWAP_START else "7 PM Reel", 19, "REEL", 1, True, True))
    # Strategy 29 (trends.yml): a trending-topic Reel at 9:07 AM and 9:07 PM when TREND_REELS=true
    if os.environ.get("TREND_REELS", "").strip().lower() == "true":
        if day < TREND_ONCE:
            slots.insert(1, ("9 AM trend Reel", 9, "REEL", 1, True, True))
        night_ai = day >= NIGHT_AI_START and os.environ.get("NIGHT_REEL", "").strip().lower() != "trend"
        slots.append(("9 PM AI story Reel" if night_ai else "9 PM trend Reel", 21, "REEL", 1, True, True))
    return slots


def kind_of(m):
    if m.get("media_product_type") == "REELS" or m.get("media_type") == "VIDEO":
        return "REEL"
    return m.get("media_type")  # CAROUSEL_ALBUM / IMAGE


def to_ct(ts):
    ts = ts.replace("Z", "+00:00")
    if re.search(r"[+-]\d{4}$", ts):
        ts = ts[:-2] + ":" + ts[-2:]
    return dt.datetime.fromisoformat(ts).astimezone(CT)


def hm(t):
    return t.strftime("%-I:%M %p")


# ------------------------------------------------------------------ sources
def ig_get(path, **params):
    tok = os.environ["IG_ACCESS_TOKEN"].strip()
    host = os.environ.get("IG_GRAPH_HOST") or (
        "https://graph.instagram.com" if tok.startswith("IG") else "https://graph.facebook.com")
    params["access_token"] = tok
    r = requests.get(f"{host}/v23.0/{path}", params=params, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"Instagram API {r.status_code}: {r.text[:300]}")
    return r.json()


def ig_posts(day):
    uid = os.environ["IG_USER_ID"].strip()
    data = ig_get(f"{uid}/media", fields="id,timestamp,media_type,media_product_type,permalink,caption",
                  limit=30).get("data", [])
    return [m for m in data if to_ct(m["timestamp"]).date() == day]


def ig_stories():
    uid = os.environ["IG_USER_ID"].strip()
    return ig_get(f"{uid}/stories", fields="id,timestamp,media_type", limit=50).get("data", [])


def yt_videos(day):
    r = requests.get("https://www.youtube.com/feeds/videos.xml",
                     params={"channel_id": YT_CHANNEL}, timeout=30)
    r.raise_for_status()
    out = []
    for vid, title, pub in re.findall(
            r"<yt:videoId>([^<]+)</yt:videoId>.*?<title>([^<]*)</title>.*?<published>([^<]+)</published>",
            r.text, re.S):
        t = to_ct(pub)
        if t.date() == day:
            out.append({"id": vid, "title": title, "time": t})
    return out


def gh(path, **params):
    tok = os.environ.get("GITHUB_TOKEN")
    if not tok:
        return None
    r = requests.get(f"https://api.github.com/repos/{REPO}/{path}", params=params, timeout=60,
                     headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
    r.raise_for_status()
    return r


LOG_PATTERNS = [
    (r"Skipping: GitHub started this run too long after", "GitHub started it too late, so it skipped"),
    (r"##\[warning\](.*)", None),
    (r"##\[error\](.*)", None),
    (r"\[youtube\] upload failed: (.*)", "YouTube upload failed: {}"),
    (r"upload attempt \d failed \((Instagram API error \d+)", "{} (retried)"),
]


def output_only(log):
    """Drop the echoed workflow script (between '##[group]Run' and '##[endgroup]')."""
    keep, inside = [], False
    for line in log.splitlines():
        if "##[group]Run " in line:
            inside = True
        elif "##[endgroup]" in line:
            inside = False
        elif not inside:
            keep.append(line)
    return "\n".join(keep)


def gh_runs(day):
    """Today's video/carousel/trend runs, with any problems found in their logs."""
    start = dt.datetime.combine(day, dt.time(0), CT).astimezone(UTC)
    end = start + dt.timedelta(days=1, hours=6)
    runs = []
    for wf in ("daily.yml", "carousel.yml", "trends.yml", "systems.yml"):
        r = gh(f"actions/workflows/{wf}/runs", per_page=50,
               created=f"{start:%Y-%m-%dT%H:%M:%SZ}..{end:%Y-%m-%dT%H:%M:%SZ}")
        if r is None:
            return None
        for run in r.json().get("workflow_runs", []):
            item = {"name": run["name"], "n": run["run_number"], "event": run["event"],
                    "status": run["status"], "conclusion": run["conclusion"], "url": run["html_url"],
                    "time": to_ct(run["created_at"]), "notes": []}
            try:
                for job in gh(f"actions/runs/{run['id']}/jobs").json().get("jobs", []):
                    raw = gh(f"actions/jobs/{job['id']}/logs").text
                    if re.search(r"^\S*\s+TIMER: true\s*$", raw, re.M):
                        item["timer"] = True  # started by the outside timer (cron-job.org)
                    log = output_only(raw)
                    for pat, msg in LOG_PATTERNS:
                        for m in re.finditer(pat, log):
                            g = m.group(1) if m.groups() else ""
                            if "Node.js" in g or "exit code" in g:
                                continue
                            note = (msg.format(g) if msg else g).strip()[:200]
                            if note and note not in item["notes"]:
                                item["notes"].append(note)
            except requests.RequestException:
                pass
            runs.append(item)
    return sorted(runs, key=lambda x: x["time"])


# ------------------------------------------------------------------ compare
def assign(items, slots, kind):
    """Each post fills the slot whose window it falls in (from 30 min before that slot to 30 min
    before the next one). Leftovers (early/extra posts) fill a still-empty earlier slot, e.g. a
    late manual post; anything else is an extra."""
    order = sorted((i for i, s in enumerate(slots) if s[2] == kind), key=lambda i: slots[i][1])
    got = {i: [] for i in order}
    left = []
    for it in sorted(items, key=lambda x: x["time"]):
        mins = it["time"].hour * 60 + it["time"].minute
        home = [i for n, i in enumerate(order) if slots[i][1] * 60 - 30 <= mins and
                (n + 1 == len(order) or mins < slots[order[n + 1]][1] * 60 - 30)]
        if home and len(got[home[0]]) < slots[home[0]][3]:
            got[home[0]].append(it)
        else:
            left.append(it)
    extra = []
    for it in left:
        empty = [i for i in order if len(got[i]) < slots[i][3] and slots[i][1] <= it["time"].hour]
        if empty:
            got[empty[-1]].append(it)
        else:
            extra.append(it)
    return got, extra


def check(day, now):
    slots = expected(day)
    lines, problems, late_list = [], [], []
    is_today = day == now.date()

    posts = [{"time": to_ct(m["timestamp"]), "kind": kind_of(m), "link": m.get("permalink", ""),
              "caption": (m.get("caption") or "").strip().splitlines()[0][:70] if m.get("caption") else ""}
             for m in ig_posts(day)]
    by_kind = {}
    for p in posts:
        by_kind.setdefault(p["kind"], []).append(p)
    got = {}
    extras = []
    for kind in {s[2] for s in slots} | set(by_kind):
        g, e = assign(by_kind.get(kind, []), slots, kind)
        got.update(g)
        extras += e

    stories = []
    story_err = None
    if is_today or (now - dt.datetime.combine(day, dt.time(23, 59), CT)) < dt.timedelta(hours=8):
        try:
            stories = [to_ct(s["timestamp"]) for s in ig_stories()]
            stories = [t for t in stories if t.date() == day]
        except Exception as e:
            story_err = str(e)[:150]
    else:
        story_err = "Stories vanish after 24 hours, so they can't be checked for this day"
    story_on = os.environ.get("AUTO_STORY", "").strip().lower() == "true"

    try:
        yts = yt_videos(day)
        yt_err = None
    except Exception as e:
        yts, yt_err = [], str(e)[:150]
    yt_on = os.environ.get("YT_POST", "").strip().lower() == "true"
    yt_got, _ = assign(yts, slots, "REEL")

    for i, (label, hour, kind, n, st, yt) in enumerate(slots):
        due = dt.datetime.combine(day, dt.time(hour), CT)
        have = got.get(i, [])
        if now < due + dt.timedelta(minutes=ON_TIME_MIN) and len(have) < n:
            lines.append(f"- ⏳ **{label}** not due yet")
            continue
        if len(have) < n:
            msg = f"{label}: MISSING" + (f" ({len(have)} of {n} posted)" if have else "")
            lines.append(f"- ❌ **{label}**: MISSING" + msg[len(label) + 9:])
            problems.append(msg)
        for p in have:
            late = (p["time"] - due).total_seconds() / 60
            if late > ON_TIME_MIN:
                h, m = divmod(int(late), 60)
                mark = f"⚠️ late by {h}h {m}m" if h else f"⚠️ late by {m}m"
                late_list.append(f"{label} went out late ({hm(p['time'])})")
            else:
                mark = "✅"
            lines.append(f"- {mark} **{label}** posted {hm(p['time'])}: [{p['caption'] or 'post'}]({p['link']})")
        if yt and yt_on and len(have):
            # the Short is uploaded right after the Reel; long videos (10-hour loops) never match
            ys = [v for v in yts if any(-300 <= (v["time"] - p["time"]).total_seconds() <= 2700 for p in have)]
            if yt_err:
                pass
            elif len(ys) < len(have):
                problems.append(f"{label}: YouTube Short missing")
                lines.append(f"  - ❌ YouTube Short missing")
            else:
                lines.append("  - ✅ YouTube " + ", ".join(
                    f"[{hm(v['time'])}](https://youtube.com/shorts/{v['id']})" for v in ys))

    if extras:
        lines.append("- ➕ Extra posts: " + ", ".join(f"[{hm(p['time'])} {p['kind'].lower()}]({p['link']})"
                                                      for p in extras))

    # Stories: one per post (each post is also shared to the Story)
    lines.append("")
    if not story_on:
        lines.append("Stories: sharing is off (repo variable AUTO_STORY is not true).")
    elif story_err:
        lines.append(f"Stories: couldn't check ({story_err}).")
    else:
        news_story = day >= NEWS_STORY_START and not NICHE_START <= day <= NICHE_END  # paused Dec 20-29
        want = len(posts) + (1 if news_story else 0)
        mark = "✅" if len(stories) >= want else "❌"
        lines.append(f"{mark} Stories: {len(stories)} live for {want} post(s) today" +
                     (": " + ", ".join(hm(t) for t in sorted(stories)) if stories else ""))
        if len(stories) < want:
            problems.append(f"Stories: only {len(stories)} of {want} shared")
        if news_story:  # the 8 AM news goes to the Story only (no Reel, no Short)
            due = dt.datetime.combine(day, dt.time(8), CT)
            early = [t for t in stories if due - dt.timedelta(minutes=30) <= t <= due + dt.timedelta(hours=3)]
            if early:
                lines.append(f"✅ 8 AM news Story shared {hm(min(early))}")
            elif now >= due + dt.timedelta(minutes=ON_TIME_MIN):
                lines.append("❌ 8 AM news Story missing")
                problems.append("8 AM news Story missing")
    if yt_err:
        lines.append(f"YouTube: couldn't check ({yt_err}).")
    elif not yt_on:
        lines.append("YouTube: uploads are off (repo variable YT_POST is not true).")

    try:
        runs = gh_runs(day)
    except Exception as e:
        runs, lines = None, lines + [f"GitHub runs: couldn't read ({str(e)[:120]})."]
    if runs is not None:
        # a run that skipped because its slot was already posted or it started late is normal
        # now that GitHub's schedule and the outside timer both start each slot
        for r in runs:
            r["notes"] = [n for n in r["notes"] if "too late, so it skipped" not in n]
        research = [r for r in runs if r["name"].startswith("Weekly copy-the-system")]
        if day.weekday() == 0:  # Mondays: the weekly copy-the-system research (strategy 31)
            done = [r for r in research if r["conclusion"] == "success"]
            due = dt.datetime.combine(day, dt.time(12), CT)  # 6:13 AM + GitHub delays
            if done:
                lines.append(f"\n✅ Weekly research ran {hm(done[0]['time'])}.")
            elif now >= due:
                lines.append("\n❌ Weekly copy-the-system research did not run today.")
                problems.append("Weekly research did not run")
        bad = [r for r in runs if r["conclusion"] == "failure" or r["notes"]]
        sched = [r for r in runs if r["event"] == "schedule"]
        timer = [r for r in runs if r.get("timer")]
        lines.append(f"\nGitHub runs today: {len(runs)} ({len(sched)} started by GitHub's schedule, "
                     f"{len(timer)} by the outside timer, {len(runs) - len(sched) - len(timer)} by hand).")
        for r in bad:
            head = "failed" if r["conclusion"] == "failure" else "warnings"
            lines.append(f"- [{r['name']} #{r['n']}]({r['url']}) {hm(r['time'])}, {head}: "
                         + ("; ".join(r["notes"]) or "see log"))
            if r["conclusion"] == "failure" and (r["event"] == "schedule" or r.get("timer")):
                problems.append(f"{r['name']} #{r['n']} failed")

    status = "✅ All posted" if not problems else f"❌ {len(problems)} problem(s)"
    if late_list:
        status += f", ⚠️ {len(late_list)} late"
    head = f"## {day:%a %d %b %Y}: {status}\n_Checked {hm(now)} Central._\n"
    if problems:
        head += "\n**Needs a look:** " + "; ".join(problems) + "\n"
    if late_list:
        head += "\n**Late:** " + "; ".join(late_list) + "\n"
    return head + "\n" + "\n".join(lines) + "\n", problems


# ------------------------------------------------------------------ deliver
def post_issue(day, body, event):
    tok = os.environ.get("GITHUB_TOKEN")
    if not tok:
        return
    H = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}
    api = f"https://api.github.com/repos/{REPO}"
    found = requests.get(f"{api}/issues", headers=H, timeout=60,
                         params={"state": "open", "per_page": 100}).json()
    issue = next((i for i in found if i.get("title") == ISSUE_TITLE), None)
    if issue is None:
        issue = requests.post(f"{api}/issues", headers=H, timeout=60, json={
            "title": ISSUE_TITLE,
            "body": "Every evening the post check adds a comment here: what went out, what's late "
                    "or missing. Keep this issue open."}).json()
    num = issue["number"]
    # Manual test runs don't stop the evening report: only scheduled reports count for the backup.
    stamp = f"<!-- post-check {day.isoformat()} {'auto' if event == 'schedule' else 'manual'} -->"
    if event == "schedule":  # the backup timer doesn't repeat a day already reported
        comments = requests.get(f"{api}/issues/{num}/comments", headers=H, timeout=60,
                                params={"per_page": 100, "since": (dt.datetime.now(UTC) - dt.timedelta(days=2)).isoformat()}).json()
        if any(stamp in (c.get("body") or "") for c in comments):
            print(f"[issue] {day} already reported on #{num}")
            return
    r = requests.post(f"{api}/issues/{num}/comments", headers=H, timeout=60,
                      json={"body": f"{stamp}\n@{OWNER} {body}"})
    r.raise_for_status()
    print(f"[issue] report added: {r.json()['html_url']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="YYYY-MM-DD (Central). Default: today, or yesterday before 6 AM")
    ap.add_argument("--no-issue", action="store_true")
    args = ap.parse_args()
    now = dt.datetime.now(CT)
    day = dt.date.fromisoformat(args.date) if args.date else (
        now.date() - dt.timedelta(days=1) if now.hour < 6 else now.date())

    try:
        body, problems = check(day, now)
    except Exception as e:
        body = f"## {day:%a %d %b %Y}: ❌ check couldn't run\n\n{e}\n"
        problems = ["check failed"]
    print(body)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(body)
    if not args.no_issue:
        post_issue(day, body, os.environ.get("GITHUB_EVENT_NAME", ""))
    if problems:
        sys.exit(1)


if __name__ == "__main__":
    main()
