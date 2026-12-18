"""31 Copy the system, not the videos (from @scottsmithai, DM'd 5 Dec).

"Paste a channel like this into Claude, have it find 10-15 more in the niche under
100K subs that are blowing up, break down the best 5 (titles, thumbnails, what blew
up, what flopped), then turn it into a plan."

Every Monday (workflow systems.yml), for each of our topics, Claude searches the web
for small faceless Shorts/Reels channels that are growing fast right now, breaks down
the best 5, and writes:
  research/systems-YYYY-MM-DD.md   the readable report + a 7-day plan per topic
  research/systems.json            the patterns + hooks the script writer uses
                                   (writer.py adds them to every Claude script prompt)
It only copies PATTERNS (title formulas, hook structures, formats), never words.
This replaces strategy 06's Instagram lookup, which needs a Facebook Page.
Needs ANTHROPIC_API_KEY. Web search is billed by Anthropic ($10 per 1,000 searches);
one weekly run uses about 30 searches (~$0.30).
"""
import datetime as dt
import json
import os
import re

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "research")
LATEST = os.path.join(OUT, "systems.json")
MODEL = os.environ.get("SCROLL_CLUB_MODEL", "claude-haiku-5-5")
TOPICS = ["surprising facts", "AI and tech tips", "motivation"]  # Dec 16: no money/budget
SEARCHES = int(os.environ.get("SYSTEMS_SEARCHES", "8"))

PROMPT = """Our page "The Scroll Club" is a faceless Instagram Reels + YouTube Shorts page.
Topic: {topic}.

Use web search. Find 10 to 15 FACELESS short-form channels or pages (YouTube Shorts,
Instagram Reels or TikTok) in this topic with under 100K subscribers/followers that are
blowing up right now (recent videos far above their size). Pick the best 5 and break each
one down: their title/hook formulas, the on-screen format, which videos blew up and which
flopped, and why. Only report what your search results support; skip anything you can't
verify and never invent view counts.

Then return ONLY this JSON (no other text after it):
{{"channels": [{{"name": "...", "platform": "...", "url": "...", "size": "e.g. 40K subs",
               "why_it_works": "one sentence"}}],
  "winning_patterns": ["title/hook formula or format that blew up, as a reusable pattern"],
  "flop_patterns": ["what flopped"],
  "hooks": ["5 example hooks in OUR voice using the winning patterns, max 8 words each,
            no copied wording, no claims you can't back up"],
  "plan": ["7 video ideas for the next week, one line each, using the patterns"]}}"""


def _ask(prompt):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise SystemExit("ANTHROPIC_API_KEY is not set")
    messages = [{"role": "user", "content": prompt}]
    for _ in range(4):  # web search can pause a long turn; continue it
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=600, headers={
            "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": MODEL, "max_tokens": 16000, "output_config": {"effort": "medium"},
                  "tools": [{"type": "web_search_20260318", "name": "web_search",
                             "max_uses": SEARCHES}],
                  "messages": messages})
        if r.status_code >= 400:
            raise RuntimeError(f"Claude API error {r.status_code}: {r.text[:500]}")
        data = r.json()
        if data.get("stop_reason") != "pause_turn":
            break
        messages = messages + [{"role": "assistant", "content": data["content"]}]
    text = "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError(f"no JSON in reply (stop_reason={data.get('stop_reason')})")
    return json.loads(m.group(0))


def research(topic):
    out = _ask(PROMPT.format(topic=topic))
    for k in ("channels", "winning_patterns", "flop_patterns", "hooks", "plan"):
        out.setdefault(k, [])
    return out


def report(results, day):
    lines = [f"# Copy the system: small channels blowing up ({day})", ""]
    for topic, r in results.items():
        lines += [f"## {topic}", ""]
        if "error" in r:
            lines += [f"Could not research this topic: {r['error']}", ""]
            continue
        lines += ["**Channels**", ""]
        lines += [f"- [{c.get('name')}]({c.get('url')}) ({c.get('platform')}, {c.get('size')}): "
                  f"{c.get('why_it_works')}" for c in r["channels"]]
        lines += ["", "**What blows up**", ""] + [f"- {p}" for p in r["winning_patterns"]]
        lines += ["", "**What flops**", ""] + [f"- {p}" for p in r["flop_patterns"]]
        lines += ["", "**Hooks in our voice**", ""] + [f"- {h}" for h in r["hooks"]]
        lines += ["", "**Next 7 videos**", ""] + [f"{i}. {p}" for i, p in enumerate(r["plan"], 1)]
        lines.append("")
    return "\n".join(lines)


def run(topics=None):
    day = dt.date.today().isoformat()
    results = {}
    for t in topics or TOPICS:
        print(f"[systems] researching {t} ...")
        try:
            results[t] = research(t)
            print(f"[systems] {t}: {len(results[t]['channels'])} channels, "
                  f"{len(results[t]['winning_patterns'])} patterns")
        except Exception as e:
            print(f"::warning::{t}: {e}")
            results[t] = {"error": str(e)[:300]}
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"systems-{day}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(report(results, day))
    good = {t: r for t, r in results.items() if "error" not in r}
    if good:  # keep last week's patterns if this week found nothing
        with open(LATEST, "w", encoding="utf-8") as f:
            json.dump({"date": day, "topics": good}, f, indent=1, ensure_ascii=False)
    return path


def patterns(topic):
    """Extra prompt text for the script writer, or '' if there's no research yet."""
    try:
        r = json.load(open(LATEST, encoding="utf-8"))["topics"].get(topic)
    except Exception:
        return ""
    if not r or not r.get("winning_patterns"):
        return ""
    pats = "\n".join(f"- {p}" for p in r["winning_patterns"][:5])
    flops = "\n".join(f"- {p}" for p in r.get("flop_patterns", [])[:3])
    return ("\n\nWhat's working right now for small faceless channels in this topic. Copy the "
            "SYSTEM (formula, structure), never their words:\n" + pats +
            ("\nAvoid what flops:\n" + flops if flops else ""))
