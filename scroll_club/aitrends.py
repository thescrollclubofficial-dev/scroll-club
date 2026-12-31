"""Daily research for the AI video Reel (user 16 Dec: "see which AI video is viral across
YouTube and Insta, take that as example and post it" + "do the research every day before posting").

Before each AI Reel is made, Claude searches the web for the AI-generated Shorts/Reels formats
going viral right now, then picks ONE format and writes today's brief in it: the idea, the
visual style, the hook and the shot structure. aivideo.make() then generates the video from it.

We copy FORMATS (the kind of video, the hook, the pacing), never someone's characters, story,
footage or wording. Hard rules for our main page: family friendly, original characters, no real
people, no film/game/brand characters, no fake "real person" reviews, no cheating/violence
melodrama (TikTok banned the fruit-drama accounts), no deliberate "AI slop".

If research fails (no key, API error), we fall back to FORMATS below, built from the research
done on 16 Dec 2026, rotating by day. Each run saves research/ai-trends-DATE.json.
Cost: ~6 web searches (~$0.06) + one Claude call.
"""
import datetime as dt
import json
import os
import re

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "research")
MODEL = os.environ.get("AI_TRENDS_MODEL", "") or "claude-sonnet-5-5"
SEARCHES = int(os.environ.get("AI_TRENDS_SEARCHES", "") or 6)

RULES = ("family friendly; original characters only (no real people, no characters from films, "
         "shows, games or brands); no fake 'real person' testimonials; no cheating, revenge or "
         "violence melodrama; no deliberate glitchy 'AI slop'; nothing scary for kids; "
         "no claims presented as real news")

# Researched 16 Dec 2026 (OpusClip/dev.to/VidAU/TMTPost round-ups + our own reel numbers:
# motion + scale formats win on this page, text-on-still loses).
FORMATS = [
    {"format": "What-if documentary",
     "look": "A realistic counterfactual shot like a nature documentary: e.g. 'what if Earth had "
             "rings like Saturn' seen from city streets, beaches and mountains around the world.",
     "why": "Curiosity hook in the first second, 'send this to a friend' payoff; reported 50M+ views.",
     "style": "Photorealistic cinematic documentary footage, golden-hour light, epic scale, "
              "drone and street-level shots, natural colours"},
    {"format": "Animal moral story",
     "look": "A cute 3D animal hero in a 30-second fable with a twist and a lesson.",
     "why": "Recurring-character stories hold retention better than abstract spectacle; "
            "3D moral parables get 300K+ likes in the reels the user saved.",
     "style": "High-end 3D animated feature film still, soft cinematic lighting, warm colours, "
              "expressive friendly characters with big eyes, detailed textures"},
    {"format": "Tiny world",
     "look": "A miniature world (tiny people or animals living inside a teacup, a snow globe, "
             "a bread loaf); macro camera glides through their day.",
     "why": "Satisfying, rewatchable, high saves; works without sound.",
     "style": "Macro photography look, tilt-shift miniature, shallow depth of field, cozy warm "
              "light, highly detailed tiny props"},
    {"format": "History POV",
     "look": "'POV: you wake up in ancient Rome / Egypt / a Viking village' - first-person "
             "shots of daily life, each with one surprising real fact.",
     "why": "POV hook + learn-something payoff; history POV channels pull millions of views.",
     "style": "Photorealistic first-person cinematic footage, historically accurate costumes "
              "and buildings, natural light, slight handheld feel"},
    {"format": "Cozy loop",
     "look": "A calm looping scene (a cat watching snow from a cabin window, a fox reading by "
             "a fireplace) that ends where it starts so it replays.",
     "why": "Built to autoplay and loop: high replays on Shorts/Reels.",
     "style": "Studio-Ghibli-inspired hand-painted animation look (original characters), soft "
              "pastel colours, gentle light, cozy atmosphere"},
    {"format": "What happens if (3D explainer)",
     "look": "A glossy 3D-render explainer of a 'what would happen if' question about the body or "
             "nature (a million mosquito bites, swallowing gum, falling into Jupiter), camera flying "
             "through the action step by step, original style.",
     "why": "Question hook + step-by-step payoff; this style of 3D 'what happens if' Short gets "
            "millions of views (karam.mahaan reel, 320K plays, 19 Dec).",
     "style": "Clean glossy 3D medical/scientific render, soft studio light, cutaway views, "
              "vivid but realistic colours"},
    {"format": "Hidden psychology parable",
     "look": "A quiet flat 2D minimal animated parable (simple line-art people, night sky, one "
             "small world like a pond or a village) that slowly reveals a named psychology effect "
             "near the end (e.g. a man takes one bucket of fish a year, nobody notices, then the "
             "title card: SHIFTING BASELINE SYNDROME), then asks viewers to share their own example.",
     "why": "Curiosity + 'that is so true' recognition and a comment question; this format got "
            "2.7M plays and 137K likes (nobodynoticed__ reel, 20 Dec).",
     "style": "Flat 2D minimal vector animation, thin white outlines, deep navy and teal palette, "
              "soft moonlight, calm slow camera moves"},
    {"format": "Everyday object life lesson",
     "look": "A cinematic metaphor: an everyday object teaches a life lesson (a GPS that never "
             "insults you, it just recalculates; a pencil eraser; a phone at 1 percent), moving "
             "between the object's close-ups and a moody human moment, ending on the lesson line.",
     "why": "Instant relatable metaphor + share-with-a-friend ending; this format got 870K plays "
            "and 46K likes (verified_reels101 GPS reel, 20 Dec).",
     "style": "Moody cinematic 3D render, night city and wet roads, neon blue light trails, "
              "shallow depth of field, gentle film grain"},
    {"format": "First-person AI ride",
     "look": "A POV ride with hands on a mine-cart or roller-coaster bar racing through an "
             "impossible place (desert canyon into a torch-lit Egyptian tomb, a candy factory, an "
             "ice cave, a jungle temple), non-stop forward motion, each clip a new room, no words.",
     "why": "Pure motion + 'where does it go next' keeps people watching to the end; this format "
            "got 2.6M plays and 98K likes with no text or voice (nagi_pure_girl, DM 22 Dec).",
     "style": "Photoreal first-person action-camera look, wide lens, motion blur, warm torchlight "
              "and dust, smooth fast forward movement, natural ride sound"},
    {"format": "Guess the place through time",
     "look": "One fixed aerial camera over the same famous place, jumping through the centuries "
             "(empty land, first village, ancient city, fire or flood, rebuilding, today) with a "
             "big year counter in the corner; the place is only obvious near the end.",
     "why": "A guessing game plus a time-lapse: people rewatch to spot the clues and comment their "
            "guess; this got 864K plays (whoman_history, 600 BC to 2025, DM 29 Dec).",
     "style": "Photoreal aerial drone view, the same framing in every clip, golden-hour light, "
              "smooth time-lapse change of buildings and seasons, label as AI reconstruction"},
    {"format": "Paper pop-up world",
     "look": "A famous place or story told as a paper pop-up book: each clip starts flat and "
             "unfolds into a finished paper scene (temples, boats, people), the page turning to "
             "the next scene.",
     "why": "The satisfying unfold is a built-in payoff every few seconds and it looks hand-made, "
            "not like AI slop (theharshchouksey Dwarka pop-up, 304K plays, DM 29 Dec).",
     "style": "Macro photo of layered craft paper and card, soft studio light, shallow depth of "
              "field, gentle paper rustle sound, warm colours, smooth unfolding motion"},
    {"format": "3D cutaway build",
     "look": "A tidy 3D miniature of a self-sufficient place (village farmhouse, desert home, "
             "treehouse, lighthouse) built step by step: solar panels, rainwater tank, garden, "
             "animals, then a cutaway of the ground showing the well, pipes and water underneath.",
     "why": "Watching a system get built piece by piece is satisfying and people comment whether "
            "they could live there; a Telugu self-sufficient house build got 210K plays "
            "(the.decodelab, DM 31 Dec).",
     "style": "Clean stylised 3D diorama, isometric drone orbit, soft daylight, cross-section "
              "cutaway of soil and water, small figures working, gentle ambient farm sound"},
    {"format": "Impossible creature",
     "look": "A nature-documentary reveal of an invented creature (a glass butterfly whale, a "
             "moss-covered deer) with calm narrator facts about how it 'lives'.",
     "why": "Instant 'what am I looking at' stop-scroll; absurd-creature formats have billions "
            "of views, done here in a wholesome documentary way.",
     "style": "Photorealistic wildlife documentary footage, telephoto lens, misty forest or "
              "ocean light, ultra detailed"},
]

PROMPT = """Our page "The Scroll Club" (Instagram Reels + YouTube Shorts, faceless, broad topics:
facts, AI/tech, motivation, aesthetic clips, stories) posts one AI-generated video a day,
made with an image model + Google Veo image-to-video clips (4-8 s each, no dialogue lip-sync;
a narrator voice and captions are added after).

Today is {today}. Use web search to find which AI-GENERATED short videos and formats are going
viral RIGHT NOW (this week or this month) on YouTube Shorts and Instagram Reels (TikTok counts
as a signal). Look for concrete examples with view counts. Rank by the OUTLIER multiple, not raw
views: a video that got 5-50x its own account's usual views (best from small/new accounts) proves
the format works on its own; a big account's normal numbers prove nothing. Only report what the
results support; never invent numbers.

Then pick ONE format for today that:
- we can make well with still keyframes + short animated clips + narration,
- fits these rules: {rules},
- is different from the formats and titles we posted on the last days: {recent}.

Formats we know work (you may pick one of these if nothing better is trending): {known}.

Return ONLY this JSON (no text after it):
{{"trending": [{{"format": "name", "example": "what went viral + where + views if known",
               "why": "one line"}}],
  "format": "the format you chose",
  "why": "the psychological trigger (curiosity gap, forbidden knowledge, 'what if', status) and the emotion it creates (awe, wonder, warmth, surprise), one line",
  "idea": "today's specific video idea in 1-3 sentences (original, not a copy of any video)",
  "structure": "how the {shots} shots run, e.g. 'shot 1 the most impossible image, then ...'; re-hook every 2 shots with an open loop or a pattern interrupt, payoff in the last shot",
  "style": "the visual style for every image and clip, one sentence",
  "hook": "the first spoken line, max 9 words, makes people stop scrolling",
  "hashtags": "5 hashtags for this video, space separated"}}"""


def _ask(prompt):
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        raise RuntimeError("no ANTHROPIC_API_KEY")
    messages = [{"role": "user", "content": prompt}]
    data = {}
    for _ in range(4):  # web search can pause a long turn; continue it
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=600, headers={
            "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": MODEL, "max_tokens": 16000, "output_config": {"effort": "low"},
                  "tools": [{"type": "web_search_20260318", "name": "web_search",
                             "max_uses": SEARCHES}],
                  "messages": messages})
        if r.status_code >= 400:
            raise RuntimeError(f"Claude API error {r.status_code}: {r.text[:300]}")
        data = r.json()
        if data.get("stop_reason") != "pause_turn":
            break
        messages = messages + [{"role": "assistant", "content": data["content"]}]
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON in the research reply")
    return json.loads(m.group(0))


def recent(days=10):
    """Formats + titles of our last AI Reels (from the saved briefs + post history)."""
    seen = []
    if os.path.isdir(OUT):
        for f in sorted(os.listdir(OUT), reverse=True)[:days * 2]:
            if f.startswith("ai-trends-") and f.endswith(".json"):
                try:
                    b = json.load(open(os.path.join(OUT, f)))
                    seen.append(f"{b.get('format')}: {b.get('idea', '')[:70]}")
                except Exception:
                    pass
    try:
        from . import history
        for p in history.posts()[:60]:
            cap = p.get("caption") or ""
            if "#animation" in cap or "AI short" in cap:
                seen.append(cap.split("\n")[0][:60])
    except Exception:
        pass
    return seen[:days * 2]


def fallback(n=0):
    f = dict(FORMATS[n % len(FORMATS)])
    f.update(idea="Invent a fresh original video in this format.", structure="",
             hook="", hashtags="", trending=[], source="fallback")
    return f


def brief(n=0, shots=7):
    """Today's AI video brief. Research first; fall back to FORMATS if research fails."""
    if os.environ.get("AI_TRENDS", "").lower() == "false":
        return fallback(n)
    seen = recent()
    try:
        b = _ask(PROMPT.format(
            today=dt.date.today().isoformat(), rules=RULES, shots=shots,
            recent="; ".join(seen) or "none yet",
            known="; ".join(f"{f['format']} ({f['look']})" for f in FORMATS)))
        if not (b.get("format") and b.get("idea") and b.get("style")):
            raise ValueError("incomplete brief")
        b["source"] = "research"
    except Exception as e:
        print(f"::warning::AI trend research failed ({e}); using a known format.")
        b = fallback(n)
    for t in (b.get("trending") or [])[:6]:
        print(f"[trends] {t.get('format')}: {t.get('example', '')[:140]}")
    print(f"[trends] today: {b['format']} - {b['idea'][:160]}")
    try:
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, f"ai-trends-{dt.date.today().isoformat()}.json"), "w") as f:
            json.dump(b, f, indent=1)
    except Exception:
        pass
    return b


# ---------------------------------------------------------------- the 3 niches (Dec 20-29)
NICHE_PROMPT = """Our page "The Scroll Club" (Instagram Reels + YouTube Shorts, faceless) posts
AI-generated videos made with an image model + Google Veo image-to-video clips (4-8 s each, no
lip-sync{voice}).

For the next days we post ONLY this niche: {fmt} - {look}
Why it works: {why}

Today is {today}. Use web search to find which videos IN THIS NICHE are going viral RIGHT NOW
(this week or this month) on Instagram Reels and YouTube Shorts (TikTok counts as a signal):
concrete examples with view or like counts, the hook, the story beats or the visual trick that
made them work. Rank by the OUTLIER multiple (5-50x the account's usual views) over raw views.
Only report what the results support; never invent numbers.

Then write today's ONE video in this niche:
- copy what works (hook type, pacing, structure), never someone's characters, story or footage,
- follow these rules: {rules},
- different from what we posted on the last days: {recent}.

Return ONLY this JSON (no text after it):
{{"trending": [{{"format": "name", "example": "what went viral + where + views if known",
               "why": "one line"}}],
  "format": "{fmt}",
  "why": "the emotion and trigger today's video uses, one line",
  "idea": "today's specific video idea in 1-3 sentences (original, not a copy of any video)",
  "structure": "how the {shots} shots run; payoff in the last shot",
  "style": "the visual style for every image and clip, one sentence",
  "hook": "{hook}",
  "hashtags": "5 hashtags for this video, space separated"}}"""

NICHE_RULES = RULES.replace("nothing scary for kids",
                            "suspense or a light mystery is fine, but no gore, no violence "
                            "shown and no jump-scare horror")


def niche_brief(key, n=0, shots=7):
    """Today's brief inside one of the 3 niches (scroll_club/niches.py): research what is viral
    in that niche now, then one idea in it. Falls back to the niche's own description."""
    from . import niches
    nd = niches.NICHES[key]
    quiet = nd.get("quiet")
    b = None
    if os.environ.get("AI_TRENDS", "").lower() != "false":
        try:
            b = _ask(NICHE_PROMPT.format(
                voice="; there is NO narrator: the clips' own sound and on-screen text only"
                      if quiet else "; a narrator voice and captions are added after",
                fmt=nd["format"], look=nd["look"], why=nd["why"], today=dt.date.today().isoformat(),
                rules=NICHE_RULES, recent="; ".join(recent()) or "none yet", shots=shots,
                hook="max 6 words of on-screen text for shot 1, e.g. 'Which one would you pick?'"
                     if quiet else "the first spoken line, max 9 words, makes people stop scrolling"))
            if not (b.get("idea") and b.get("style")):
                raise ValueError("incomplete brief")
            b["source"] = "research"
        except Exception as e:
            print(f"::warning::Niche research failed ({e}); using the niche description.")
            b = None
    if b is None:
        b = {"idea": "Invent a fresh original video in this niche (video number %d)." % (n + 1),
             "trending": [], "source": "fallback", "hook": ""}
    b["format"] = nd["format"]
    b["niche"] = key
    b["quiet"] = bool(quiet)
    b.setdefault("look", nd["look"])
    b["look"] = b.get("look") or nd["look"]
    for k in ("why", "style", "structure"):
        b[k] = b.get(k) or nd[k]
    b["hashtags"] = b.get("hashtags") or nd["tags"]
    for t in (b.get("trending") or [])[:6]:
        print(f"[trends] {t.get('format')}: {t.get('example', '')[:140]}")
    print(f"[trends] niche {key} #{n + 1}: {b['idea'][:160]}")
    try:
        os.makedirs(OUT, exist_ok=True)
        stamp = dt.datetime.now().strftime("%Y-%m-%d-%H%M")
        with open(os.path.join(OUT, f"ai-trends-{stamp}-{key}.json"), "w") as f:
            json.dump(b, f, indent=1)
    except Exception:
        pass
    return b
