"""Turn headlines (or a content pillar) into a short video script.

Uses Claude if ANTHROPIC_API_KEY is set; otherwise falls back to a simple
template built straight from the RSS text (news only).
"""
import datetime as dt
import json
import os
import re

import requests

MODEL = os.environ.get("SCROLL_CLUB_MODEL", "claude-haiku-5-5")

NEWS_PROMPT = """You write "The Scroll Club Briefing", a 25-30 second Instagram Reel:
three world news stories in plain, neutral language. No opinions, no adjectives
like "shocking", no speculation. Only state what the source text says.

Pick the 3 most important and broadly interesting stories from the list (mix of
regions/topics; avoid three stories on the same conflict). For each story write:
- "headline": max 7 words, Title Case, for on-screen text
- "tag": one word category, e.g. POLITICS, TECH, WORLD, ECONOMY, SCIENCE
- "voice": ONE spoken sentence, 14-24 words, neutral, faithful to the source
- "source": the source name exactly as given
- "highlight": the 1-2 most important words from your headline, copied exactly

Also write "caption": an Instagram caption (2 short lines summarising the stories,
then "Sources: ..." then 8-10 relevant hashtags including #news #worldnews
#thescrollclub).

Return ONLY JSON: {"stories":[...3 items...], "caption": "..."}

Headlines:
{items}
"""

PILLAR_PROMPT = """You write a 10-15 second faceless Instagram Reel for "The Scroll Club"
in the content pillar: {pillar}. Deliver one genuinely useful or surprising,
ACCURATE point, and end fast. Avoid anything you're not sure is true.

{hook_types}

{retention}

Return ONLY JSON:
{{"hook": "on-screen + spoken hook, max 8 words",
  "beats": [{{"headline": "on-screen text, max 7 words", "voice": "spoken sentence"}}, ... 2-3 beats],
  "detail": "one extra caption sentence that adds value (not a repeat of the hook)"}}
Total spoken words across hook+beats: 30-40. Avoid topics used recently: {recent}
"""


def _claude(prompt, system=None):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    # Haiku 5.5 thinks by default and that thinking counts toward max_tokens, so leave
    # plenty of room; low effort is enough for a 40-word script and keeps it cheap.
    body = {"model": MODEL, "max_tokens": 16000,
            "output_config": {"effort": "low"},
            "messages": [{"role": "user", "content": prompt}]}
    if system:
        body["system"] = system  # the role Claude plays (strategy 24)
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
        json=body,
        timeout=90,
    )
    r.raise_for_status()
    data = r.json()
    text = "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError(f"no JSON in reply (stop_reason={data.get('stop_reason')})")
    return json.loads(m.group(0))


REVIEW_PROMPT = """You are a strict short-form video editor. Here is a draft script for a
10-15 second faceless Reel ({topic}):

{draft}

Find anything a viewer might be confused by, any line where they'd swipe away
(no reason to keep watching), and any claim that might not be accurate. Then
return an improved version in EXACTLY the same JSON shape, same length limits.
If it's already good, return it unchanged. Return ONLY JSON."""


def _review(data, topic):
    """Strategy 23: a second AI pass that critiques the draft like an editor sitting
    next to you, then fixes it. Only runs when a Claude key is set; never blocks."""
    try:
        from . import roles
        better = _claude(REVIEW_PROMPT.format(topic=topic, draft=json.dumps(data, indent=1)),
                         system=roles.EDITOR)
        if better and better.get("hook") and better.get("beats"):
            # Strategy 35: the editor must not make the hook worse (hookscore.py).
            from . import hookscore
            old_s, new_s = hookscore.score(data.get("hook", "")), hookscore.score(better["hook"])
            print(f"[writer] hook score {old_s:.0f} -> {new_s:.0f}")
            if data.get("hook") and new_s < old_s - 10:
                print("[writer] keeping the first hook (it scored higher)")
                better["hook"] = data["hook"]
            return better
    except Exception as e:
        print(f"[writer] review pass skipped ({e})")
    return data


def _today():
    return dt.datetime.now().strftime("%b %-d").upper()


def news_script(headlines):
    listing = "\n".join(
        f"- [{h['source']}] {h['title']} — {h['summary']}" for h in headlines[:30])
    from . import roles
    data = _claude(NEWS_PROMPT.replace("{items}", listing), system=roles.NEWS)
    if data is None:
        data = _template_news(headlines)
    stories = data["stories"][:3]
    segments = [{"kind": "hook", "voice": "Three stories. Thirty seconds. Here's your Scroll Club Briefing.",
                 "headline": "3 STORIES.\n30 SECONDS.", "sub": _today()}]
    for i, s in enumerate(stories, 1):
        segments.append({"kind": "story", "n": i, "total": len(stories), **s})
    segments.append({"kind": "outro",
                     "voice": "Which story matters most to you? Comment one, two or three. Follow for tomorrow's briefing.",
                     "headline": "WHICH STORY: 1, 2 OR 3?"})
    from . import growth
    cap = data["caption"].rstrip() + "\n\n" + growth.KEYWORDS["news"][0].upper() + growth.KEYWORDS["news"][1:] + "."
    script = {"segments": segments, "caption": cap, "title": "briefing"}
    from . import newscard
    if newscard.is_card_day():  # every other day: the bold news-card look
        script.update(style="newscard", date_label=_today())
        newscard.assign_colors(segments)
        segments[0]["_stories"] = [x for x in segments if x["kind"] == "story"]
        print("[writer] news style: card")
    return script


def _template_news(headlines):
    """No-API fallback: top story from each source, using its own summary."""
    picked, seen = [], set()
    for h in sorted(headlines, key=lambda h: h["rank"]):
        if h["title"][:1] in "'\"\u2018\u201c" or "?" in h["title"]:
            continue  # skip quote-led / question headlines: usually opinion or features
        if h["source"] in seen and len(seen) < 3:
            continue
        seen.add(h["source"])
        picked.append(h)
        if len(picked) == 3:
            break
    stories = []
    for h in picked:
        voice = h["summary"] if 8 <= len(h["summary"].split()) <= 30 else h["title"]
        words = h["title"].split()
        stories.append({"headline": " ".join(words[:10]) + ("…" if len(words) > 10 else ""),
                        "tag": "WORLD", "voice": voice, "source": h["source"]})
    caption = ("Today's top 3 world stories in 30 seconds.\n"
               "Sources: " + ", ".join(sorted({s['source'] for s in stories})) +
               "\n#news #worldnews #dailynews #newsupdate #briefing #thescrollclub")
    return {"stories": stories, "caption": caption}


# Sub-angles keep each topic fresh day to day.
ANGLES = {
    "surprising facts": ["space", "the human body", "animals", "history", "oceans", "food",
                         "language", "geography", "inventions", "psychology"],
    "AI and tech tips": ["a free AI tool trick", "a phone shortcut", "a ChatGPT/Claude prompt tip",
                         "a privacy setting", "a Google search trick", "a laptop productivity hack"],
    "money and life hacks": ["saving on groceries", "budgeting rule", "subscriptions",
                             "credit score basics", "travel savings", "a home hack", "a time-saving habit",
                             "worth it or a waste? quick verdicts on 3 common purchases"],
    "motivation": ["discipline", "consistency", "starting small", "failure", "focus",
                   "morning routine", "self-belief"],
}


TAGS = {"surprising facts": "FACT", "AI and tech tips": "AI TIP",
        "money and life hacks": "MONEY", "motivation": "MINDSET"}


LAUNCH = dt.date(2026, 12, 2)


def series_number(day=None):
    """Episode number shown on the hook, e.g. "SURPRISING FACTS #12" (strategy 15).
    Each topic comes up every other day, so this counts its own episodes."""
    day = day or dt.date.today()
    return max(1, (day - LAUNCH).days // 2 + 1)


def _repeats(data):
    """Hook/beat headlines that repeat something the page already posted."""
    from . import history
    found = []
    for text in [data.get("hook", "")] + [b.get("headline", "") for b in data.get("beats", [])]:
        old = history.repeats(text)
        if old:
            found.append(text)
            print(f"[writer] repeat: \"{text}\" was already posted (\"{old[:70]}\")")
    return found


def pillar_script(pillar, recent="", n=None):
    import random
    from . import versus
    # Special formats are chosen by name (make_video.CYCLE rotates them), so a plain
    # topic always gets the plain list reel and two slots never share a look.
    if pillar in ("paid vs free", "versus"):
        return versus.script(n=n)
    from . import story
    if pillar in ("parable", "life lesson"):
        return story.parable_script(n=n)
    if pillar in ("story", "true story"):
        return story.true_story(n=n)
    from . import fakefact
    if pillar == "fake fact":
        return fakefact.script(n=n)
    angles = ANGLES.get(pillar)
    if angles:
        rnd = random.Random(dt.date.today().toordinal() * 31 + len(pillar))
        pillar = f"{pillar} (today's angle: {rnd.choice(angles)})"
    topic = pillar.split(" (")[0]
    from . import history
    used = recent or history.recent_text() or "none"
    data = None
    for attempt in range(3):  # never repeat a fact/hook the page already posted
        try:
            from . import growth, outliers, roles, systems, trials, winners
            data = _claude(PILLAR_PROMPT.format(pillar=pillar, recent=used,
                                                hook_types=growth.HOOK_TYPES + outliers.trending(topic) + systems.patterns(topic) + trials.lesson() + winners.lesson(topic),
                                                retention=growth.RETENTION_RULES +
                                                (growth.MOTIVATION_FRAME if topic == "motivation" else ""))
                           + "\nNEVER reuse a fact, example or hook the page already posted.",
                           system=roles.WRITER)
            if data:
                data = _review(data, topic)
        except Exception as e:
            print(f"[writer] Claude failed ({e}); using the ready-made script bank")
            data = None
        if data is None:
            break
        bad = _repeats(data)
        if not bad:
            break
        used = "; ".join(bad) + " | " + used
        if attempt == 2:
            print("::warning::Claude kept repeating old facts; trying the ready-made bank")
            data = None
    if data is None:
        from . import bank
        if topic not in bank.BANK:
            raise SystemExit(f"No Claude key and no ready-made scripts for '{topic}'.")
        day = dt.date.today().toordinal()
        for k in range(len(bank.BANK[topic])):  # first ready-made script not posted before
            data = bank.pick(topic, day + 2 * k)
            if not _repeats(data):
                break
        print(f"[writer] free mode: using ready-made script \"{data['hook']}\"")
    label = topic.upper()
    tag = TAGS.get(topic, topic.split()[0].upper())
    segments = [{"kind": "hook", "voice": data["hook"], "headline": data["hook"].upper(),
                 "sub": f"{label} #{series_number()}", "label": label}]
    for i, b in enumerate(data["beats"], 1):
        segments.append({"kind": "story", "n": i, "total": len(data["beats"]),
                         "tag": tag, "source": "", "label": label, **b})
    from . import growth
    day = dt.date.today().toordinal()
    q_text, q_voice = growth.cta(topic, day)
    if topic == "motivation" and not growth.keyword_cta_on():
        # strategy 23: call out -> attack -> CHALLENGE. End on one thing to do right now.
        ch = data.get("challenge") or growth.challenge_for(data["hook"])
        if ch:
            q_text, q_voice = "YOUR CHALLENGE: " + ch[0], ch[1]
    segments.append({"kind": "outro", "voice": q_voice + " And follow The Scroll Club.",
                     "headline": q_text, "label": label})
    detail = data.get("detail") or (data["beats"][0]["voice"] if data["beats"] else "")
    caption = growth.caption(topic, data["hook"], q_voice, detail)
    return {"segments": segments, "caption": caption, "title": topic.replace(" ", "-")}
