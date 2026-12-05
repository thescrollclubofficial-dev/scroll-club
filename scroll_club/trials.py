"""28 Trial Reels hook test (from @socialmasla, saved post #83).

Every other day: one plain reel is made in 3 versions that differ ONLY in the hook
(curiosity / bold claim / relatable pain). All 3 post as Trial Reels, which Instagram
shows to non-followers only; followers never see them. Two days later we read each
version's views and average watch time, post the winning version as a normal Reel
to followers, and remember which hook style won. The script writer is then told
which styles win for us (lesson()), so every reel's hook gets better.

State lives in state/trials.json (committed back by .github/workflows/trials.yml).
Needs ANTHROPIC_API_KEY (to write the 3 hooks); without it the test is skipped.
"""
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "state", "trials.json")
OUT = os.path.join(ROOT, "output")
STYLES = ["curiosity", "bold claim", "relatable pain"]
JUDGE_AFTER_H = 44  # about 2 days (the workflow runs daily; allows for late starts)
# Instagram only allows Trial Reels once a professional account has 200 followers
# (error 2207081 "Trial Reel Not Enough Followers"). Below that the test waits quietly
# and starts by itself the first day the page passes it.
MIN_FOLLOWERS = 200

HOOKS_PROMPT = """Here is a short Instagram Reel. Its first line (the hook) is:
"{hook}"
The rest of the reel says:
{body}

Write 3 different hooks for this SAME reel, one per style:
- curiosity: opens a question the viewer needs answered
- bold claim: a confident, surprising statement
- relatable pain: names a problem or feeling the viewer has right now
Each hook max 8 words, true to what the reel says, no new facts or numbers.
Return ONLY JSON: {{"curiosity": "...", "bold claim": "...", "relatable pain": "..."}}"""


def load():
    try:
        with open(STATE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"tests": [], "wins": {}}


def save(state):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w") as f:
        json.dump(state, f, indent=1, ensure_ascii=False)


def lesson():
    """One line for the script writer once there are results, else ''."""
    wins = load().get("wins", {})
    if sum(wins.values()) < 2:
        return ""
    ranked = sorted(wins.items(), key=lambda kv: -kv[1])
    tally = ", ".join(f"{k} {v}" for k, v in ranked)
    return (f"\nOur own A/B tests (Trial Reels) say these hook styles win for this page "
            f"(wins so far: {tally}). Lean toward a '{ranked[0][0]}' hook.")


def variants(script):
    """3 copies of a plain-reel script, one per hook style, or None without Claude."""
    from . import writer
    segs = script["segments"]
    body = "\n".join(s["voice"] for s in segs[1:])
    try:
        hooks = writer._claude(HOOKS_PROMPT.format(hook=segs[0]["voice"], body=body))
    except Exception as e:
        print(f"[trials] could not write hooks ({e})")
        return None
    if not hooks or not all(isinstance(hooks.get(s), str) and hooks[s].strip() for s in STYLES):
        print("[trials] no hooks (no Claude key or a bad reply); skipping the test")
        return None
    old_first = script["caption"].split("\n\n", 1)
    out = []
    for style in STYLES:
        hook = " ".join(hooks[style].split()[:10])
        s = json.loads(json.dumps(script))
        s["segments"][0].update(voice=hook, headline=hook.upper())
        s["caption"] = hook + ("\n\n" + old_first[1] if len(old_first) > 1 else "")
        s["title"] = f"trial-{style.replace(' ', '-')}"
        out.append({"style": style, "hook": hook, "script": s})
    return out


def render_one(script):
    """Render without the "wait for it" tease clip, so the hook is the first thing seen."""
    from . import render
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{dt.date.today().isoformat()}-{script['title']}.mp4")
    return render.render(script, path)


def followers():
    from . import insights
    try:
        return insights.Api().account().get("followers_count", 0)
    except Exception as e:
        print(f"[trials] could not read the follower count ({e})")
        return None


def pending(state):
    return next((t for t in state["tests"] if t.get("status") == "testing"), None)


def start(topic, mode="post"):
    """mode: 'post' = publish 3 Trial Reels; 'check' = upload them but stop before
    publishing (nothing goes public); 'dry-run' = only render the 3 videos."""
    from . import instagram, writer
    if mode in ("post", "check"):
        n = followers()
        if n is not None and n < MIN_FOLLOWERS:
            print(f"[trials] {n} followers; Instagram allows Trial Reels from {MIN_FOLLOWERS}. "
                  "Waiting until then (nothing made or posted).")
            return None
    script = writer.pillar_script(topic)
    vs = variants(script)
    if not vs:
        return None
    test = {"started": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
            "topic": topic, "status": "testing", "variants": []}
    for v in vs:
        print(f"\n[trials] {v['style']}: {v['hook']}")
        video = render_one(v["script"])
        entry = {"style": v["style"], "hook": v["hook"], "script": v["script"]}
        if mode in ("post", "check"):
            try:
                entry["media_id"] = instagram.post_reel(video, v["script"]["caption"], trial=True,
                                                        publish=(mode == "post"))
            except RuntimeError as e:
                if "trial reel" not in str(e).lower():
                    raise
                print(f"::warning::Instagram refused the Trial Reel, test stopped: {str(e)[:300]}")
                break
        test["variants"].append(entry)
    if mode == "post" and test["variants"] and all("media_id" in v for v in test["variants"]):
        state = load()
        state["tests"].append(test)
        state["tests"] = state["tests"][-30:]
        save(state)
    return test


def _score(m):
    return (m.get("views", 0) or m.get("reach", 0), m.get("ig_reels_avg_watch_time", 0))


def judge(post=True):
    """Pick the winner of a test that has run ~2 days; post it to followers."""
    from . import insights, instagram
    state = load()
    test = pending(state)
    if not test:
        print("[trials] no test waiting to be judged")
        return None
    age = dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(test["started"])
    if age < dt.timedelta(hours=JUDGE_AFTER_H):
        print(f"[trials] test from {test['started']} is only {age} old; judging later")
        return "wait"
    api = insights.Api()
    for v in test["variants"]:
        m = {}
        for metrics in (["views", "reach", "ig_reels_avg_watch_time"], ["views", "reach"], ["reach"]):
            try:
                d = api.get(f"{v['media_id']}/insights", metric=",".join(metrics))
            except RuntimeError as e:
                print(f"[trials] insights {metrics} failed for {v['style']}: {str(e)[:200]}")
                continue
            for row in d.get("data", []):
                vals = row.get("values") or [{}]
                m[row["name"]] = row.get("total_value", {}).get("value", vals[0].get("value", 0)) or 0
            break
        v["metrics"] = m
        print(f"[trials] {v['style']:15} {m}  \"{v['hook']}\"")
    if not any(v["metrics"] for v in test["variants"]):
        test["status"] = "no data"
        save(state)
        print("::warning::Instagram gave no numbers for the Trial Reels; nothing posted")
        return None
    best = max(test["variants"], key=lambda v: _score(v["metrics"]))
    test["winner"] = best["style"]
    print(f"[trials] winner: {best['style']} \"{best['hook']}\"")
    if not post:  # a look only: change nothing
        return best
    if post:
        script = dict(best["script"], title=f"{best['script']['title']}-winner")
        test["winner_media_id"] = instagram.post_reel(render_one(script), script["caption"])
    test["status"] = "done"
    state["wins"][best["style"]] = state["wins"].get(best["style"], 0) + 1
    save(state)
    return best
