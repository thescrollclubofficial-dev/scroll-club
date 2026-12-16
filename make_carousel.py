"""The Scroll Club: today's carousel (+ the same idea as a static post and a 7-second reel).

Examples:
  python make_carousel.py                       # today's topic, images only
  python make_carousel.py --topic motivation    # pick the topic
  python make_carousel.py --post                # also publish the carousel
  python make_carousel.py --reel                # also render the 7-second reel
  python make_carousel.py --post-static         # also publish the checklist image
  python make_carousel.py --file my.json        # render a hand-written carousel
  python make_carousel.py --style tweet         # white "tweet screenshot" slides
  python make_carousel.py --style sketch        # only the visual-metaphor drawing (auto adds it Tue/Fri)
  python make_carousel.py --slot morning        # the 10 AM story carousel (true story / life lesson)
"""
import argparse
import datetime as dt
import json
import os

from make_video import ROTATION, pillar_for, topic_of
from scroll_club import carousel

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")


def topic_for(day=None):
    day = day or dt.date.today()
    from scroll_club import rotation  # leans toward what the weekly report says works
    # never the same topic as today's two reels
    reels = (topic_of(pillar_for("midday", day)), topic_of(pillar_for("evening", day)))
    return rotation.pick_one(ROTATION, day, "carousel", avoid=reels)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", help="e.g. 'surprising facts' (default: today's rotation)")
    ap.add_argument("--file", help="render a ready-made carousel JSON instead")
    ap.add_argument("--style", choices=["auto", "classic", "tweet", "sketch"], default="auto",
                    help="slide design: dark 'classic' or white 'tweet' look (auto alternates daily), "
                         "or 'sketch': only the pen drawing (auto also posts one after the carousel Tue + Fri)")
    ap.add_argument("--reel", action="store_true", help="also render the 7-second reel")
    ap.add_argument("--post", action="store_true", help="publish the carousel to Instagram")
    ap.add_argument("--post-static", action="store_true", help="publish the checklist image")
    ap.add_argument("--post-reel", action="store_true", help="publish the 7-second reel")
    ap.add_argument("--again", action="store_true",
                    help="post even if a carousel already went out today")
    ap.add_argument("--slot", choices=["afternoon", "morning"], default="afternoon",
                    help="afternoon = the 4 PM list carousel; morning = the 10 AM story carousel "
                         "(strategy 36: true story / life lesson, alternating days)")
    args = ap.parse_args()

    day = dt.date.today()
    morning = args.slot == "morning"
    # the 10 AM carousel counts before 1 PM, the 4 PM one after (both read from Instagram itself)
    hours = (0, 13) if morning else (13, 24)
    if args.post and not args.again:
        from scroll_club import history
        if history.posted_today("CAROUSEL_ALBUM", hours=hours):
            print(f"::notice::Today's {args.slot} carousel was already posted, so nothing is posted again.")
            return
    from scroll_club import sketch
    if args.style == "sketch":  # asked for by hand: only the sketch
        return sketch_day(args, day)
    extra_sketch = (args.style == "auto" and not args.file and not args.topic and not morning
                    and sketch.is_sketch_day(day))
    if morning and not args.file:
        from scroll_club import storycarousel
        c = storycarousel.write(day)
        if args.style == "auto":
            args.style = "classic"  # dark slides suit stories; the 4 PM one alternates
    elif args.file:
        c = json.load(open(args.file))
        c.setdefault("topic", args.topic or topic_for(day))
    else:
        c = carousel.write(args.topic or topic_for(day), day.toordinal())
    stem = f"{day.isoformat()}-{'morning-' if morning else ''}carousel"
    folder = os.path.join(OUT, stem)
    style = args.style
    if style == "auto":
        from scroll_club import tweetcard
        style = "tweet" if tweetcard.is_tweet_day(day.toordinal()) else "classic"
    print(f"[carousel] style: {style}")
    slides = carousel.render_carousel(c, folder, stem, style)
    static = carousel.render_static(c, os.path.join(OUT, f"{stem}-static.jpg"))
    cap = story_caption(c) if morning and c.get("kind") else carousel.caption(c)
    json.dump(c, open(os.path.join(OUT, stem + ".json"), "w"), indent=2)
    open(os.path.join(OUT, stem + "-caption.txt"), "w").write(cap)
    print(f"[carousel] {len(slides)} slides in {folder}\n\nCAPTION:\n{cap}")

    reel = None
    if args.reel or args.post_reel:
        from scroll_club import render
        script = carousel.reel_script(c)
        reel = render.render(script, os.path.join(OUT, f"{stem}-7s-reel.mp4"))

    if args.post or args.post_static:
        from scroll_club import instagram, media_host
        story = args.post and instagram.story_on()  # repo variable AUTO_STORY
        extra = [carousel.story_image(slides[0], os.path.join(OUT, f"{stem}-story.jpg"))] if story else []
        urls = media_host.upload(slides + [static] + extra, day.isoformat())
        if extra:
            story_url = urls.pop()
        if args.post:
            try:
                instagram.post_carousel(urls[:-1], cap)
            except Exception as e:
                # Instagram sometimes errors (403 rate limit) although the post went live:
                # then count it as posted, so a backup run doesn't post it twice
                import time
                from scroll_club import history
                time.sleep(60)
                if not history.posted_today("CAROUSEL_ALBUM", hours=hours):
                    raise
                print(f"::warning::Instagram answered with an error but the carousel is live: {str(e)[:200]}")
            if extra:
                try:
                    instagram.post_story_image(story_url)
                except Exception as e:  # never let the Story break the post
                    print(f"::warning::Story share failed: {e}")
        if args.post_static:
            instagram.post_image(urls[-1], cap)
    if args.post_reel and reel:
        from scroll_club import instagram
        instagram.post_reel(reel, cap)

    if extra_sketch:  # Tue + Fri: the sketch is an EXTRA post, the carousel still goes out
        try:
            sketch_day(argparse.Namespace(reel=True, post=args.post, post_static=False, post_reel=False), day)
        except Exception as e:  # never let the extra post break the carousel run
            print(f"::warning::Sketch post failed: {e}")


def story_caption(c):
    """The story told in full in the caption too (people read, save and come back)."""
    from scroll_club import growth, storycarousel
    detail = "Swipe through, or read the whole story here:\n\n" + "\n".join(
        f"{s['title']}: {s['body']}" for s in c["slides"])
    cap = growth.caption(c["topic"], c["cover"].rstrip(".") + ".",
                         c["question"] + " Tell me in the comments.", detail)
    return cap + storycarousel.caption_tag(c)


def sketch_day(args, day):
    """Strategy 25: one visual-metaphor drawing as an image post (+ a 7.5 s pen-drawing reel)."""
    from scroll_club import sketch
    os.makedirs(OUT, exist_ok=True)
    stem = f"{day.isoformat()}-sketch"
    image, cap = sketch.make_image(os.path.join(OUT, stem + ".jpg"), day)
    open(os.path.join(OUT, stem + "-caption.txt"), "w").write(cap)
    print(f"[sketch] image {image}\n\nCAPTION:\n{cap}")
    reel = None
    if args.reel or args.post_reel:
        reel, _ = sketch.make_reel(os.path.join(OUT, stem + "-reel.mp4"), day)
    if args.post or args.post_static:
        from scroll_club import instagram, media_host
        story = instagram.story_on()
        url = media_host.upload([image], day.isoformat())[0]
        instagram.post_image(url, cap)
        if story:
            try:
                instagram.post_story_image(url)
            except Exception as e:  # never let the Story break the post
                print(f"::warning::Story share failed: {e}")
    if args.post_reel and reel:
        from scroll_club import instagram
        instagram.post_reel(reel, cap)


if __name__ == "__main__":
    main()
