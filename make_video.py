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
                                            # (also posted as an extra Reel after midday, 1 day in 4)
  python make_video.py --pillar sketch      # the pen draws today's visual metaphor (7.5 s)
  python make_video.py --pillar trend       # our own reel about what's viral right now (strategy 29)
"""
import argparse
import datetime as dt
import json
import os

from scroll_club import news, render, writer

# Three posts a day:
#   morning -> The Scroll Club Briefing (news), every day
#   midday / evening -> a weekly format plan (WEEK below), so the looks differ
ROTATION = ["surprising facts", "AI and tech tips", "money and life hacks", "motivation"]
# Reels also rotate in calm "aesthetic clips" (stock footage + quote, scroll_club/ambient.py).
# Carousels keep using ROTATION.
VIDEO_ROTATION = ROTATION + ["aesthetic clips"]


# Format plan (fixes "every video looks the same"): each day = one special format +
# one other reel, so midday and evening never share a look, and no format repeats
# within the week. "plain" = the classic dark list reel; its topic leans on the
# weekly report's weights (scroll_club/rotation.py). Weekday: Mon=0 ... Sun=6.
WEEK = {
    0: ("depth", "plain"),
    1: ("aesthetic clips", "true story"),
    2: ("plain", "paid vs free"),
    3: ("fake fact", "aesthetic clips"),
    4: ("paid vs free", "plain"),
    5: ("aesthetic clips", "plain"),
    6: ("true story", "plain"),
}
# which topic each format belongs to (for the weekly report, carousel and captions)
FORMAT_TOPIC = {"depth": "surprising facts", "fake fact": "surprising facts",
                "paid vs free": "AI and tech tips", "true story": "motivation",
                "parable": "motivation", "sketch": "motivation", "aesthetic clips": "aesthetic clips", "news": "news"}


def topic_of(pillar):
    return FORMAT_TOPIC.get(pillar, pillar)


def _plain_topic(day, avoid=()):
    from scroll_club import rotation  # leans toward what the weekly report says works
    return rotation.pick_one(ROTATION, day, "plain", avoid=set(avoid))


def _plain_chain(day):
    """Plain-reel topic for a day: never yesterday's, never the special's topic.
    Walks day by day from a fixed start so every day agrees with its yesterday."""
    d, prev = dt.date(2026, 12, 1), None
    while True:
        special = next(x for x in WEEK[d.weekday()] if x != "plain")
        prev = _plain_topic(d, {topic_of(special), prev})
        if d >= day:
            return prev
        d += dt.timedelta(days=1)


def plan(day=None):
    """(midday, evening) pillars for a day."""
    day = day or dt.date.today()
    plain = _plain_chain(day)
    return tuple(plain if x == "plain" else x for x in WEEK[day.weekday()])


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

    pillar = args.pillar or pillar_for(args.slot)
    print(f"[plan] slot={args.slot} topic={pillar}")
    os.makedirs(OUT, exist_ok=True)
    from scroll_club import depth
    if pillar.lower() in ("depth", "scale", "what if"):
        video, caption = depth.make(os.path.join(OUT, f"{dt.date.today().isoformat()}-depth.mp4"))
        script = {"caption": caption}
        with open(video[:-4] + "-caption.txt", "w") as f:
            f.write(caption)
        print("\nCAPTION:\n" + caption)
    elif pillar.lower() in ("sketch", "visual metaphor"):
        from scroll_club import sketch
        video, caption = sketch.make_reel(os.path.join(OUT, f"{dt.date.today().isoformat()}-sketch.mp4"))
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
        pillar = script["trend_topic"]
    elif args.script:
        script = json.load(open(args.script))
    elif pillar == "news":
        script = writer.news_script(news.fetch_headlines())
    else:
        script = writer.pillar_script(pillar)

    # strategy 26's "wait for it" clip goes on the plain list reel only (max one a day):
    # on every reel it made the whole grid open with the same clip
    plain = pillar in ROTATION and not args.script
    if "segments" in script:
        video = render_script(script, pillar, hook=plain,
                              salt=["morning", "midday", "evening"].index(args.slot))

    publish(video, script["caption"], topic_of(pillar), args)

    # Strategy 27: about 1 day in 4, a parable posts as an EXTRA Reel right after the
    # midday Reel (it never replaces a slot). Only on normal slot runs, not --pillar/--script.
    from scroll_club import story
    if (args.slot == "midday" and not args.pillar and not args.script
            and story.is_parable_day(dt.date.today().toordinal())):
        try:
            extra = story.parable_script()
            print("\n[plan] extra Reel today: parable")
            publish(render_script(extra, story.TOPIC), extra["caption"], story.TOPIC, args)
        except Exception as e:  # never let the extra Reel break the main post
            print(f"::warning::Extra parable Reel failed: {e}")


HOOKED = set()  # videos that open with the hook clip (their cover skips it)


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
    main()
