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


def _claude(prompt):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
        json={"model": MODEL, "max_tokens": 1500,
              "messages": [{"role": "user", "content": prompt}]},
        timeout=90,
    )
    r.raise_for_status()
    text = "".join(b.get("text", "") for b in r.json()["content"])
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0))


def _today():
    return dt.datetime.now().strftime("%b %-d").upper()


def news_script(headlines):
    listing = "\n".join(
        f"- [{h['source']}] {h['title']} — {h['summary']}" for h in headlines[:30])
    data = _claude(NEWS_PROMPT.replace("{items}", listing))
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
    return {"segments": segments, "caption": cap, "title": "briefing"}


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
                             "credit score basics", "travel savings", "a home hack", "a time-saving habit"],
    "motivation": ["discipline", "consistency", "starting small", "failure", "focus",
                   "morning routine", "self-belief"],
}


TAGS = {"surprising facts": "FACT", "AI and tech tips": "AI TIP",
        "money and life hacks": "MONEY", "motivation": "MINDSET"}


def pillar_script(pillar, recent=""):
    import random
    angles = ANGLES.get(pillar)
    if angles:
        rnd = random.Random(dt.date.today().toordinal() * 31 + len(pillar))
        pillar = f"{pillar} (today's angle: {rnd.choice(angles)})"
    topic = pillar.split(" (")[0]
    data = None
    try:
        from . import growth, outliers
        data = _claude(PILLAR_PROMPT.format(pillar=pillar, recent=recent or "none",
                                            hook_types=growth.HOOK_TYPES + outliers.trending(topic),
                                            retention=growth.RETENTION_RULES))
    except Exception as e:
        print(f"[writer] Claude failed ({e}); using the ready-made script bank")
    if data is None:
        from . import bank
        if topic not in bank.BANK:
            raise SystemExit(f"No Claude key and no ready-made scripts for '{topic}'.")
        data = bank.pick(topic, dt.date.today().toordinal())
        print(f"[writer] free mode: using ready-made script \"{data['hook']}\"")
    label = topic.upper()
    tag = TAGS.get(topic, topic.split()[0].upper())
    segments = [{"kind": "hook", "voice": data["hook"], "headline": data["hook"].upper(),
                 "sub": label, "label": label}]
    for i, b in enumerate(data["beats"], 1):
        segments.append({"kind": "story", "n": i, "total": len(data["beats"]),
                         "tag": tag, "source": "", "label": label, **b})
    from . import growth
    day = dt.date.today().toordinal()
    q_text, q_voice = growth.cta(topic, day)
    segments.append({"kind": "outro", "voice": q_voice + " And follow The Scroll Club.",
                     "headline": q_text, "label": label})
    detail = data.get("detail") or (data["beats"][0]["voice"] if data["beats"] else "")
    caption = growth.caption(topic, data["hook"], q_voice, detail)
    return {"segments": segments, "caption": caption, "title": topic.replace(" ", "-")}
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


def _claude(prompt):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
        json={"model": MODEL, "max_tokens": 1500,
              "messages": [{"role": "user", "content": prompt}]},
        timeout=90,
    )
    r.raise_for_status()
    text = "".join(b.get("text", "") for b in r.json()["content"])
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0))


def _today():
    return dt.datetime.now().strftime("%b %-d").upper()


def news_script(headlines):
    listing = "\n".join(
        f"- [{h['source']}] {h['title']} — {h['summary']}" for h in headlines[:30])
    data = _claude(NEWS_PROMPT.replace("{items}", listing))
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
    return {"segments": segments, "caption": cap, "title": "briefing"}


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
                             "credit score basics", "travel savings", "a home hack", "a time-saving habit"],
    "motivation": ["discipline", "consistency", "starting small", "failure", "focus",
                   "morning routine", "self-belief"],
}


TAGS = {"surprising facts": "FACT", "AI and tech tips": "AI TIP",
        "money and life hacks": "MONEY", "motivation": "MINDSET"}


def pillar_script(pillar, recent=""):
    import random
    angles = ANGLES.get(pillar)
    if angles:
        rnd = random.Random(dt.date.today().toordinal() * 31 + len(pillar))
        pillar = f"{pillar} (today's angle: {rnd.choice(angles)})"
    topic = pillar.split(" (")[0]
    data = None
    try:
        from . import growth
        data = _claude(PILLAR_PROMPT.format(pillar=pillar, recent=recent or "none",
                                            hook_types=growth.HOOK_TYPES,
                                            retention=growth.RETENTION_RULES))
    except Exception as e:
        print(f"[writer] Claude failed ({e}); using the ready-made script bank")
    if data is None:
        from . import bank
        if topic not in bank.BANK:
            raise SystemExit(f"No Claude key and no ready-made scripts for '{topic}'.")
        data = bank.pick(topic, dt.date.today().toordinal())
        print(f"[writer] free mode: using ready-made script \"{data['hook']}\"")
    label = topic.upper()
    tag = TAGS.get(topic, topic.split()[0].upper())
    segments = [{"kind": "hook", "voice": data["hook"], "headline": data["hook"].upper(),
                 "sub": label, "label": label}]
    for i, b in enumerate(data["beats"], 1):
        segments.append({"kind": "story", "n": i, "total": len(data["beats"]),
                         "tag": tag, "source": "", "label": label, **b})
    from . import growth
    day = dt.date.today().toordinal()
    q_text, q_voice = growth.cta(topic, day)
    segments.append({"kind": "outro", "voice": q_voice + " And follow The Scroll Club.",
                     "headline": q_text, "label": label})
    detail = data.get("detail") or (data["beats"][0]["voice"] if data["beats"] else "")
    caption = growth.caption(topic, data["hook"], q_voice, detail)
    return {"segments": segments, "caption": caption, "title": topic.replace(" ", "-")}
