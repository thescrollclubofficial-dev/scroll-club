"""Strategy 29: remake what's trending, never repost it.

Every 12 hours (workflow trends.yml):
  1. Read what is going viral right now:
     - YouTube: the most-viewed Shorts of the last 2 days + YouTube's trending chart
       (needs the free secret YT_API_KEY; see SETUP.md "Trending remakes").
     - Google Trends: today's top searches (no key needed, always on).
     - Instagram Reels + TikTok: Claude searches the web for this week's viral reel
       trends (formats, memes, challenges, sounds, topics everyone is copying), because
       the Instagram API can't read what's trending (added Dec 15: the user kept
       seeing trends on their feed that our reels never touched).
  2. Claude picks ONE trend that fits The Scroll Club (facts, AI/tech,
     motivation, world news) and is safe to cover, then writes a brand-new script
     about it. It copies the TOPIC and the hook pattern, never the other video's
     words, footage or audio.
  3. make_video.py renders it with our own look and posts it like any other reel.

Trends already used are kept in state/trends.json so the same one never comes back.
"""
import datetime as dt
import json
import os
import re
import xml.etree.ElementTree as ET

import requests

API = "https://www.googleapis.com/youtube/v3"
GOOGLE_TRENDS = "https://trends.google.com/trending/rss?geo={geo}"
STATE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state", "trends.json")
TOPICS = ["surprising facts", "AI and tech tips", "motivation", "news"]  # Dec 16: no money/budget
# backup stock-footage searches when the trend's own words find no clip
SCENES = {"surprising facts": "nature aerial", "AI and tech tips": "technology screen",
          "money and life hacks": "money city", "motivation": "sunrise running",
          "news": "city night"}
REGION = os.environ.get("TREND_REGION", "US")


# ------------------------------------------------------------------ sources
def _duration_s(iso):
    m = re.fullmatch(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 99999
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def youtube_shorts(key, region=REGION, n=25):
    """Most-viewed short videos of the last 48 h, plus short videos on the trending chart."""
    since = (dt.datetime.utcnow() - dt.timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids = []
    r = requests.get(f"{API}/search", timeout=30, params={
        "key": key, "part": "id", "type": "video", "videoDuration": "short", "order": "viewCount",
        "publishedAfter": since, "regionCode": region, "relevanceLanguage": "en",
        "q": "#shorts", "maxResults": 50, "safeSearch": "strict"})
    r.raise_for_status()
    ids += [i["id"]["videoId"] for i in r.json().get("items", [])]
    r = requests.get(f"{API}/videos", timeout=30, params={
        "key": key, "part": "id", "chart": "mostPopular", "regionCode": region, "maxResults": 50})
    if r.ok:
        ids += [i["id"] for i in r.json().get("items", [])]
    out = []
    for k in range(0, len(ids), 50):
        r = requests.get(f"{API}/videos", timeout=30, params={
            "key": key, "part": "snippet,statistics,contentDetails", "id": ",".join(ids[k:k + 50])})
        r.raise_for_status()
        for v in r.json().get("items", []):
            if _duration_s(v["contentDetails"].get("duration")) > 180:
                continue  # Shorts only
            sn, st = v["snippet"], v.get("statistics", {})
            out.append({"source": "YouTube Shorts", "title": sn["title"][:120],
                        "channel": sn.get("channelTitle", ""), "views": int(st.get("viewCount", 0)),
                        "tags": (sn.get("tags") or [])[:6],
                        "url": f"https://youtube.com/shorts/{v['id']}"})
    seen, uniq = set(), []
    for v in sorted(out, key=lambda v: -v["views"]):
        if v["url"] not in seen:
            seen.add(v["url"])
            uniq.append(v)
    return uniq[:n]


def google_trends(geo=REGION, n=20):
    r = requests.get(GOOGLE_TRENDS.format(geo=geo), timeout=30,
                     headers={"User-Agent": "Mozilla/5.0 (scroll-club trends)"})
    r.raise_for_status()
    ns = {"ht": "https://trends.google.com/trending/rss"}
    out = []
    for it in ET.fromstring(r.content).iter("item"):
        news = [x.findtext("ht:news_item_title", "", ns) for x in it.findall("ht:news_item", ns)]
        out.append({"source": "Google Trends", "title": it.findtext("title", ""),
                    "traffic": it.findtext("ht:approx_traffic", "", ns),
                    "news": [t for t in news if t][:2]})
    return out[:n]


REEL_TRENDS_PROMPT = """Today is {today}. Search the web for what is going viral on Instagram
Reels and TikTok RIGHT NOW (this week, published in the last 7 days): the trend
formats, meme templates, challenges, viral sounds and topics that lots of creators
are copying at the moment. Good places: weekly Instagram/TikTok trend roundups
(Later, Hootsuite, Buffer, Sprout Social, Social Media Today, TikTok Creative Center,
Instagram's own @creators trend posts), and news about what is blowing up online.

Only list trends that are clearly from the last 7 days; skip anything older, any
evergreen advice ("post consistently"), and anything about deaths, crimes, politics,
gossip about private people, sexual content or betting.

Return ONLY JSON:
{{"trends": [{{"name": "the trend in 2-6 words",
              "what": "one line: what people are doing in these reels / the format",
              "why_viral": "one line: why it's taking off",
              "first_seen": "date or 'this week'",
              "source": "site name"}}, ... 5 to 10 trends, most viral first]}}"""


def reel_trends(n=10):
    """This week's viral Instagram Reels / TikTok trends, found by Claude with web search.
    Needs ANTHROPIC_API_KEY; returns [] on any problem so the other sources still work."""
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return []
    from . import writer
    body = {"model": os.environ.get("TREND_SEARCH_MODEL", writer.MODEL), "max_tokens": 16000,
            "output_config": {"effort": "low"},
            "tools": [{"type": "web_search_20260318", "name": "web_search", "max_uses": 6}],
            "messages": [{"role": "user", "content": REEL_TRENDS_PROMPT.format(
                today=dt.date.today().strftime("%A %d %B %Y"))}]}
    headers = {"x-api-key": key, "anthropic-version": "2023-06-01",
               "content-type": "application/json"}
    data = None
    for _ in range(3):  # web search can pause a long turn; send it back to continue
        r = requests.post("https://api.anthropic.com/v1/messages", headers=headers,
                          json=body, timeout=300)
        r.raise_for_status()
        data = r.json()
        if data.get("stop_reason") != "pause_turn":
            break
        body["messages"] = body["messages"][:1] + [
            {"role": "assistant", "content": data["content"]}]
    text = "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError(f"no JSON in reply (stop_reason={data.get('stop_reason')})")
    out = []
    for t in json.loads(m.group(0)).get("trends", [])[:n]:
        if t.get("name"):
            out.append({"source": "Instagram/TikTok trend", "title": t["name"][:80],
                        "what": t.get("what", "")[:200], "why": t.get("why_viral", "")[:160],
                        "seen": t.get("first_seen", ""), "site": t.get("source", "")})
    return out


def collect():
    items, notes = [], []
    if os.environ.get("REEL_TRENDS", "true").lower() != "false":
        try:
            found = reel_trends()
            items += found
            notes.append(f"Instagram/TikTok: {len(found)} trends from this week's web search")
        except Exception as e:
            notes.append(f"Instagram/TikTok web search: {e}")
    key = os.environ.get("YT_API_KEY", "").strip()
    if key:
        try:
            items += youtube_shorts(key)
        except Exception as e:
            notes.append(f"YouTube: {e}")
    else:
        notes.append("YouTube: no YT_API_KEY secret yet, using Google Trends only")
    try:
        items += google_trends()
    except Exception as e:
        notes.append(f"Google Trends: {e}")
    for n in notes:
        print(f"[trends] {n}")
    return items


# ------------------------------------------------------------------ memory
def _load():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return {"used": []}


def _remember(entry):
    st = _load()
    st["used"] = ([entry] + st.get("used", []))[:60]
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1, ensure_ascii=False)


# ------------------------------------------------------------------ writer
PROMPT = """Here is what is going viral right now (Instagram Reels / TikTok this week,
YouTube Shorts and Google searches):

{items}

Already covered recently (pick something different): {used}

Pick ONE trend that fits a faceless Instagram/YouTube page called "The Scroll Club",
whose topics are: surprising facts, AI and tech tips, motivation, world news.
Never pick a money, budget, saving, prices, bills or personal-finance trend: the
owner finds those boring. Skip them even if they are viral.

How to pick (the owner complained our "trend" reels aren't the trends people
actually see on their feed, so follow this order):
1. FIRST choice: an item marked VIRAL ON INSTAGRAM/TIKTOK THIS WEEK. Jump on the
   trend itself: use its format / meme structure / challenge (e.g. its "POV:",
   "tell me without telling me", list or reveal pattern) with our own facts, tips
   or lesson, so viewers instantly recognise the trend they keep seeing.
2. Otherwise a topic that shows up in more than one source (a Google search spike
   that is also on YouTube Shorts), or a fresh Google search spike with news.
3. Only last: a single random YouTube Short. Never pick an evergreen theme
   (e.g. "discipline vs motivation") just because one old video has many views.
Add a genuinely interesting, ACCURATE angle (the science, history, numbers,
lesson or how-to).

Skip: deaths, crimes, disasters, violence, elections and party politics, gossip
or claims about private people, anything sexual, betting, medical advice, and
anything where you're unsure of the facts. Never name a creator or copy a video's
title, jokes or words: we make our OWN video about the topic. If nothing is safe
and useful, return {{"skip": "reason"}}.

Then write a 10-15 second reel about it.

{hook_types}

{retention}

Return ONLY JSON:
{{"trend": "the trend in 2-5 words",
  "why": "one line: which item(s) above it comes from",
  "format": "one line: the trend's format you are copying (or 'topic only')",
  "footage": "2-3 plain words to search stock video for the background: something filmable, never a brand, logo or person (e.g. stock market screen, rainy city street)",
  "topic": one of {topics},
  "hook": "on-screen + spoken hook, max 8 words, makes clear it's what everyone's talking about",
  "beats": [{{"headline": "on-screen text, max 7 words", "voice": "spoken sentence"}}, ... 2-3 beats],
  "detail": "one extra caption sentence that adds value (not a repeat of the hook)",
  "hashtags": ["3 hashtags about this trend, no #"]}}
Total spoken words across hook+beats: 30-40."""


def _listing(items):
    lines = []
    for i in items:
        if i["source"] == "Instagram/TikTok trend":
            lines.append(f"- [VIRAL ON INSTAGRAM/TIKTOK THIS WEEK, {i.get('seen') or 'recent'}, "
                         f"{i.get('site') or 'web'}] {i['title']}: {i.get('what', '')}"
                         f" (why: {i.get('why', '')})")
        elif i["source"] == "YouTube Shorts":
            tags = f" [tags: {', '.join(i['tags'])}]" if i.get("tags") else ""
            lines.append(f"- [YouTube Short, {i['views']:,} views] {i['title']}{tags}")
        else:
            extra = f" (news: {' | '.join(i['news'])})" if i.get("news") else ""
            lines.append(f"- [Google search, {i.get('traffic') or '?'} searches] {i['title']}{extra}")
    return "\n".join(lines)


def script(items=None):
    """A segments script (same shape as writer.pillar_script) about today's trend,
    or None when there is nothing safe to make (the run then posts nothing)."""
    from . import growth, roles, writer
    items = items if items is not None else collect()
    if not items:
        print("::warning::No trends could be read, nothing to make.")
        return None
    used = [u["trend"] for u in _load().get("used", [])[:20]]
    data = writer._claude(PROMPT.format(items=_listing(items), used=", ".join(used) or "none",
                                        topics=json.dumps(TOPICS), hook_types=growth.HOOK_TYPES,
                                        retention=growth.RETENTION_RULES),
                          system=roles.WRITER)
    if data is None:
        print("::warning::Trend reels need the ANTHROPIC_API_KEY secret, nothing to make.")
        return None
    if data.get("skip") or not data.get("beats"):
        print(f"::warning::Claude found no safe trend this time: {data.get('skip')}")
        return None
    topic = data.get("topic") if data.get("topic") in TOPICS else "surprising facts"
    data = writer._review(data, topic)
    print(f"[trends] picked: {data.get('trend')} ({topic}) because {data.get('why')}")

    label = "TRENDING NOW"
    segments = [{"kind": "hook", "voice": data["hook"], "headline": data["hook"].upper(),
                 "sub": label, "label": label}]
    for i, b in enumerate(data["beats"], 1):
        segments.append({"kind": "story", "n": i, "total": len(data["beats"]),
                         "tag": "TRENDING", "source": "", "label": label, **b})
    cta_topic = topic if topic != "news" else "surprising facts"
    q_text, q_voice = growth.cta(cta_topic, dt.date.today().toordinal())
    segments.append({"kind": "outro", "voice": q_voice + " And follow The Scroll Club.",
                     "headline": q_text, "label": label})
    caption = growth.caption(topic, data["hook"], q_voice, data.get("detail", ""))
    extra = " ".join("#" + re.sub(r"\W", "", t) for t in data.get("hashtags", [])[:3] if t)
    caption = caption.rstrip() + " #trending" + (" " + extra if extra else "")
    _remember({"trend": data.get("trend", data["hook"]), "topic": topic,
               "date": dt.date.today().isoformat(), "why": data.get("why", "")})
    # stock footage about the trend behind the text, so trend reels don't look like
    # the plain dark list reels (falls back to the normal background without a key)
    return {"segments": segments, "caption": caption, "title": "trend", "trend_topic": topic,
            "footage": [q for q in (data.get("footage"), data.get("trend"), SCENES.get(topic))
                        if q]}


if __name__ == "__main__":  # python -m scroll_club.trends  -> just print what's trending
    print(_listing(collect()))
