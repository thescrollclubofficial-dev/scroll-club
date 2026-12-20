"""The Scroll Club — make today's Reel and (optionally) post it.

Examples:
  python make_video.py --slot midday        # today's midday topic, video only
  python make_video.py --pillar news        # news briefing, video only
  python make_video.py --pillar news --post # make it AND post to Instagram
  python make_video.py --slot midday --youtube  # make it AND upload to YouTube Shorts
  python make_video.py --script my.json     # render a hand-written script
  python make_video.py --pillar "aesthetic clips"  # calm stock-footage loop + quote
  python make_video.py --pillar depth       # "what if you dug straight down?" scale reel
  python make_video.py --pillar parable     # old story + life lesson over stock footage
                                            # (one of the 7 formats in CYCLE below)
  python make_video.py --pillar sketch      # the pen draws today's visual metaphor (7.5 s)
  python make_video.py --pillar trend       # our own reel about what's viral right now (strategy 29)
  python make_video.py --pillar "scale zoom" # camera zooms ant -> Sun at true scale (scale_zoom.py)
"""
import argparse
import datetime as dt
import json
import os

from scroll_club import news, render, writer

# Daily:
#   morning -> The Scroll Club Briefing (news) as a STORY only (Dec 12: news reels got 2-28 views)
#   midday / evening -> the motion reel formats in turn (CYCLE below)
# Dec 16: "money and life hacks" removed (owner: budget posts are boring, post only what goes viral).
ROTATION = ["surprising facts", "AI and tech tips", "motivation"]
# Reels also rotate in calm "aesthetic clips" (stock footage + quote, scroll_club/ambient.py).
# Carousels keep using ROTATION.
VIDEO_ROTATION = ROTATION + ["aesthetic clips"]


# Format cycle. Dec 12, user: "Reels that you're posting are very boring". Views showed the
# moving formats win (dig down 132, sketch 131, aesthetic footage 92, fly up 45) and text over a
# still background loses (news 2-28, plain lists 2-11, true story 12-18, paid vs free 18,
# parable 3), so the user approved motion-only reels. Plain / true story / paid vs free /
# parable are no longer reels (the topics live on in the daily carousel).
# Slot index i = 2 * days since CYCLE_START + (0 midday, 1 evening); format = CYCLE[i % 4];
# n = i // 4 = how many times that format came up before, so each format picks NEW
# content every time (OFFSET continues from what already posted).
CYCLE = ["scale zoom", "sketch", "aesthetic clips", "depth"]
CYCLE_START = dt.date(2026, 12, 13)
# Dec 19, user chose "Swap to 2 AI stories a day": the 2nd rounds of zoom/depth/aesthetic reels
# faded to 8-16 views and trend reels got 5-14, while AI story reels got 109-159. From
# AI_SWAP_START: midday = AI story Reel (cartoon_reel), evening = sketch reel, and the 9 PM run
# (trends.yml) makes a second AI story ("cartoon evening") instead of a trend reel.
AI_SWAP_START = dt.date(2026, 12, 20)
# Guess-the-animal pixel-cut Reel (scroll_club/pixelcut.py, strategy 40): owner chose "one extra
# Reel a day" on 20 Dec -> posts right after the scheduled 7 PM run from this day (see guess_after).
GUESS_START = dt.date(2026, 12, 21)
ARGS = None
SKETCH_BASE = 5 # sketch reels already made by CYCLE before the swap (n 1-4), so no repeats
OFFSET = {"depth": 3, "sketch": 1, "true story": 8, "paid vs free": 1, "fake fact": 1, "parable": 1}
# colours per format (scroll_club/render.py THEMES): the grid no longer looks like one template
THEME = {"true story": "true story", "parable": "parable", "fake fact": "fake fact",
         "paid vs free": "paid vs free", "trend": "trend"}
# which topic each format belongs to (for the weekly report, carousel and captions)
FORMAT_TOPIC = {"depth": "surprising facts", "scale zoom": "surprising facts", "fake fact": "surprising facts",
                "paid vs free": "AI and tech tips", "true story": "motivation",
                "parable": "motivation", "sketch": "motivation", "aesthetic clips": "aesthetic clips", "news": "news"}


def topic_of(pillar):
    return FORMAT_TOPIC.get(pillar, pillar)


def today_ct():
    """Today in Central time (the slots are Central; the runner clock is UTC)."""
    from zoneinfo import ZoneInfo
    return dt.datetime.now(ZoneInfo("America/Chicago")).date()


def slot_index(day, slot):
    return 2 * (day - CYCLE_START).days + (1 if slot == "evening" else 0)


def format_for(day, slot):
    """(format, n): the format for a topic slot and how many times it came up before."""
    from scroll_club import niches
    if niches.active(day):  # Dec 20-29: only the 3 AI niches (scroll_club/niches.py)
        p = niches.pick(day, slot)
        return ("niche " + p[0], p[1]) if p else ("none", 0)
    if day >= AI_SWAP_START:
        k = (day - AI_SWAP_START).days
        return ("cartoon", k) if slot == "midday" else ("sketch", SKETCH_BASE + k)
    i = slot_index(day, slot)
    fmt = CYCLE[i % len(CYCLE)]
    return fmt, i // len(CYCLE) + OFFSET.get(fmt, 0)


def _plain_topic(day):
    """Plain list reel topic: leans on the weekly report's weights, never the same as
    the other slot's topic that day."""
    from scroll_club import rotation
    others = {topic_of(format_for(day, s)[0]) for s in ("midday", "evening")}
    return rotation.pick_one(ROTATION, day, "plain", avoid=others)


def plan(day=None):
    """(midday, evening) pillars for a day."""
    day = day or today_ct()
    out = []
    for s in ("midday", "evening"):
        fmt = format_for(day, s)[0]
        out.append(_plain_topic(day) if fmt == "plain" else fmt)
    return tuple(out)


def pillar_for(slot, day=None):
    if slot == "morning":
        return "news"
    midday, evening = plan(day)
    return midday if slot == "midday" else evening

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pillar", help="news, or any topic e.g. 'surprising facts'")
    ap.add_argument("--slot", choices=["morning", "midday", "evening"], default="evening",
                    help="which daily slot (picks the topic) when --pillar is not given")
    ap.add_argument("--script", help="render a ready-made script JSON instead")
    ap.add_argument("--post", action="store_true", help="publish to Instagram")
    ap.add_argument("--youtube", action="store_true", help="also upload to YouTube Shorts")
    args = ap.parse_args()
    global ARGS
    ARGS = args  # guess_after() reads it once main() is done

    pillar = args.pillar or pillar_for(args.slot)
    n = None
    if not args.pillar and args.slot != "morning":
        fmt, n = format_for(today_ct(), args.slot)
        print(f"[plan] format cycle: {fmt} (time #{n + 1})")
    # Owner, Dec 19: "10 days. Keep creating only these kind of videos" (the 3 AI niches in
    # scroll_club/niches.py): 12 PM + 7 PM every day, + the 9 PM run (trends.yml) on Sat/Sun only,
    # and the 8 AM news Story paused for those days.
    from scroll_club import niches
    day = today_ct()
    if niches.active(day) and not args.script:
        if args.slot == "morning" and not args.pillar:
            print("[plan] 3-niche plan (Dec 20-29): the 8 AM news Story is paused today.")
            return
        if pillar.lower() in ("cartoon evening", "trend", "trending"):  # the 9 PM run
            p = niches.pick(day, "night")
            if not p:
                print("[plan] 3-niche plan: 2 Reels on weekdays, so no 9 PM Reel today.")
                return
            pillar, n = "niche " + p[0], p[1]
            print(f"[plan] 9 PM niche Reel: {p[0]} (time #{n + 1})")
    if pillar.lower() == "none":
        print("[plan] nothing to post in this slot today.")
        return
    print(f"[plan] slot={args.slot} topic={pillar}")
    os.makedirs(OUT, exist_ok=True)
    if pillar.lower().startswith("guess"):  # by hand: --pillar "guess" or "guess tiger"
        guess_reel(args, pillar[5:].strip() or None, force=True)
        return
    if pillar.lower().startswith("niche "):  # one AI video in one of the 3 niches
        key = pillar.split()[1].lower()
        # by hand or the 9 PM run: make it or fail (red run); scheduled 12/7 PM: fall back
        if niche_reel(args, key, n or 0, force=bool(args.pillar)):
            return
        print("::warning::No niche Reel this time; posting calm aesthetic clips instead.")
        pillar = "aesthetic clips"
    if pillar.lower() in ("cartoon", "cartoons", "cartoon new", "cartoon evening"):  # just today's cartoon Reel
        if args.pillar: # asked for by hand, or the 9 PM run: make it or fail
            cartoon_reel(args, force=True, fresh=pillar.lower() == "cartoon new",
                         evening=pillar.lower() == "cartoon evening")
            return
        if cartoon_reel(args): # the scheduled midday AI story (from AI_SWAP_START)
            return
        print("::warning::No AI story Reel today; posting calm aesthetic clips instead.")
        pillar = "aesthetic clips"
    from scroll_club import depth
    if pillar.lower() in ("scale zoom", "zoom"):
        from scroll_club import scale_zoom
        video, caption = scale_zoom.make(
            os.path.join(OUT, f"{dt.date.today().isoformat()}-scale-zoom.mp4"), n=n or 0)
        script = {"caption": caption}
        with open(video[:-4] + "-caption.txt", "w") as f:
            f.write(caption)
        print("\nCAPTION:\n" + caption)
    elif pillar.lower() in ("depth", "scale", "what if"):
        video, caption = depth.make(os.path.join(OUT, f"{dt.date.today().isoformat()}-depth.mp4"), n=n)
        script = {"caption": caption}
        with open(video[:-4] + "-caption.txt", "w") as f:
            f.write(caption)
        print("\nCAPTION:\n" + caption)
    elif pillar.lower() in ("sketch", "visual metaphor"):
        from scroll_club import sketch
        # the Tue/Fri sketch carousel walks the list forwards; the reel walks it backwards
        name = sketch.METAPHORS[-1 - n % len(sketch.METAPHORS)].__name__ if n is not None else None
        video, caption = sketch.make_reel(os.path.join(OUT, f"{dt.date.today().isoformat()}-sketch.mp4"),
                                          name=name)
        script = {"caption": caption}
        print("\nCAPTION:\n" + caption)
    elif pillar.lower() in ("aesthetic clips", "aesthetic", "ambient"):
        from scroll_club import ambient
        video, caption = ambient.make(os.path.join(OUT, f"{dt.date.today().isoformat()}-aesthetic.mp4"))
        script = {"caption": caption}
        with open(video[:-4] + "-caption.txt", "w") as f:
            f.write(caption)
        print("\nCAPTION:\n" + caption)
    elif pillar.lower() in ("trend", "trending"):
        from scroll_club import trends
        script = trends.script()
        if script is None:  # nothing safe/trending to make: post nothing this time
            return
        script.setdefault("theme", "trend")
        pillar = script["trend_topic"]
    elif args.script:
        script = json.load(open(args.script))
    elif pillar == "news":
        script = writer.news_script(news.fetch_headlines())
    else:
        script = writer.pillar_script(pillar, n=n)
        script.setdefault("theme", THEME.get(pillar, "classic"))

    # strategy 26's "wait for it" clip goes on the plain list reel only (max one a day):
    # on every reel it made the whole grid open with the same clip
    plain = pillar in ROTATION and not args.script
    if "segments" in script:
        video = render_script(script, pillar, hook=plain,
                              salt=["morning", "midday", "evening"].index(args.slot))

    if pillar == "news" and args.slot == "morning" and not args.pillar:
        publish_story_only(video, args)  # the morning news is a Story now, not a Reel
        return
    publish(video, script["caption"], topic_of(pillar), args)
    # Strategy 27 parables are now a regular format in CYCLE (no more extra Reel).
    # Strategy 37: a code-drawn cartoon moral story, an extra Reel every day after midday.
    if args.slot == "midday" and not args.pillar and not args.script and today_ct() < AI_SWAP_START:
        cartoon_reel(args)


def cartoon_reel(args, force=False, fresh=False, evening=False):
    """Strategy 37 (user 16 Dec: "every day"): today's code-drawn cartoon moral story.
    Turn off with repo variable CARTOONS=false."""
    from scroll_club import cartoon, aivideo
    day = today_ct()
    if not force and (day < cartoon.START or os.environ.get("CARTOONS", "").strip().lower() == "false"
                      or not os.environ.get("OPENROUTER_API_KEY")):
        return False  # user 16 Dec: "should look real ai" -> AI clips only, needs the OpenRouter key
    try:
        made = aivideo.daily(OUT, n=max(0, (day - cartoon.START).days) * 2 + (1 if evening else 0),
                             fresh=fresh)
        if not made:
            return False
        video, caption, sheet = made
        if not args.post and os.environ.get("MEDIA_TOKEN"):  # test runs: a preview to look at
            from scroll_club import media_host
            try:
                media_host.upload([sheet], f"previews/{day.isoformat()}")
            except Exception as e:  # a preview must never fail the run
                print(f"::warning::preview upload failed: {e}")
        publish(video, caption, "cartoon", args)
        return True
    except Exception as e:  # never let the extra Reel break the run
        print(f"::warning::Cartoon Reel failed: {e}")
        if force:
            raise
        return False


def niche_reel(args, key, n, force=False):
    """Dec 20-29 plan (scroll_club/niches.py): one AI video in niche `key` (animal, drama or
    satisfying). Research what is viral in that niche today, then make it with aivideo."""
    from scroll_club import aivideo
    try:
        if not os.environ.get("OPENROUTER_API_KEY"):
            raise RuntimeError("no OPENROUTER_API_KEY")
        made = aivideo.daily(OUT, n=n, niche=key)
        if not made:
            raise RuntimeError("no video was made")
        video, caption, sheet = made
        if not args.post and os.environ.get("MEDIA_TOKEN"):  # test runs: a preview to look at
            from scroll_club import media_host
            try:
                media_host.upload([sheet], f"previews/{today_ct().isoformat()}-{key}")
            except Exception as e:  # a preview must never fail the run
                print(f"::warning::preview upload failed: {e}")
        publish(video, caption, "cartoon", args)
        return True
    except Exception as e:
        print(f"::warning::Niche Reel ({key}) failed: {e}")
        if force:
            raise
        return False


HOOKED = set()  # videos that open with the hook clip (their cover skips it)


def guess_reel(args, animal=None, force=False):
    """Guess-the-animal Reel: one AI close-up photo (~$0.04) cut into smaller and smaller blocks
    until the answer pops. animal=None picks the next one not posted yet."""
    from scroll_club import pixelcut
    try:
        if not os.environ.get("OPENROUTER_API_KEY"):
            raise RuntimeError("no OPENROUTER_API_KEY")
        os.makedirs(OUT, exist_ok=True)
        n = max(0, (today_ct() - GUESS_START).days)
        video, caption = pixelcut.daily(OUT, n=n, animal=animal)
        print(f"[guess] made {video}")
        publish(video, caption, "guess the animal", args)
        return True
    except Exception as e:
        print(f"::warning::Guess-the-animal Reel failed: {e}")
        if force:
            raise
        return False


def guess_after():
    """After the scheduled 7 PM run (any return path), post the daily guess-the-animal Reel."""
    a = ARGS
    if not a or a.pillar or a.script or a.slot != "evening" or today_ct() < GUESS_START:
        return
    guess_reel(a)


def render_script(script, pillar, hook=False, salt=0):
    """Render a segments script; adds footage credits + the hook clip. Returns the video path."""
    stem = f"{dt.date.today().isoformat()}-{script.get('title', 'video')}"
    video = render.render(script, os.path.join(OUT, stem + ".mp4"))
    credits = []
    if script.get("footage_credit"):
        credits.append(script["footage_credit"])
    if hook and pillar != "news":  # strategy 26: "wait for it" clip first, its payoff at the end
        from scroll_club import anticipation
        clip = anticipation.apply(video, salt=salt)
        if clip:
            HOOKED.add(video)
            credits.append(f"Hook clip: {clip}")
    if credits:  # credit the stock footage, just above the hashtags
        head, _, tags = script["caption"].rpartition("\n\n")
        script["caption"] = "\n\n".join([head, "\n".join(credits), tags]) if head else \
            script["caption"] + "\n\n" + "\n".join(credits)
    with open(os.path.join(OUT, stem + ".json"), "w") as f:
        json.dump(script, f, indent=2)
    with open(os.path.join(OUT, stem + "-caption.txt"), "w") as f:
        f.write(script["caption"])
    print("\nCAPTION:\n" + script["caption"])
    return video


def publish_story_only(video, args):
    """Morning news (Dec 12): share the briefing to the Story only. No feed Reel, no YouTube
    Short, so the grid and the Shorts channel only get the motion formats."""
    if args.post:
        from scroll_club import instagram
        instagram.post_story_video(video)
        print("[news] shared to the Story (no Reel)")
    else:
        print("[news] Story only: not posted (no --post)")


def publish(video, caption, pillar, args):
    if args.post:
        from scroll_club import instagram
        from scroll_club import anticipation
        cover = int((anticipation.TEASE + 0.8) * 1000) if video in HOOKED else None
        instagram.post_reel(video, caption, thumb_offset=cover)
        if instagram.story_on():  # also share it to the Story (repo variable AUTO_STORY)
            try:
                instagram.post_story_video(video)
            except Exception as e:  # never let the Story break the post
                print(f"::warning::Story share failed: {e}")

    if args.youtube:
        from scroll_club import youtube
        try:
            youtube.upload_short(video, caption, topic=pillar)
        except Exception as e:  # never let YouTube break the Instagram post
            print(f"[youtube] upload failed: {e}")
            if not args.post:
                raise


if __name__ == "__main__":
    try:
        main()
    finally:
        guess_after()
