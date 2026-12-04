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
  python make_video.py --pillar sketch      # the pen draws today's visual metaphor (7.5 s)
"""
import argparse
import datetime as dt
import json
import os

from scroll_club import news, render, writer

# Three posts a day:
#   morning -> The Scroll Club Briefing (news), every day
#   midday / evening -> two different topics from VIDEO_ROTATION, changing daily
ROTATION = ["surprising facts", "AI and tech tips", "money and life hacks", "motivation"]
# Reels also rotate in calm "aesthetic clips" (stock footage + quote, scroll_club/ambient.py).
# Carousels keep using ROTATION.
VIDEO_ROTATION = ROTATION + ["aesthetic clips"]


def pillar_for(slot, day=None):
    day = day or dt.date.today()
    n = day.toordinal()
    if slot == "morning":
        return "news"
    from scroll_club import rotation  # leans toward what the weekly report says works
    if rotation.tuned(VIDEO_ROTATION):
        midday, evening = rotation.daily_pair(VIDEO_ROTATION, day)
        return midday if slot == "midday" else evening
    if slot == "midday":
        return VIDEO_ROTATION[(2 * n) % len(VIDEO_ROTATION)]
    return VIDEO_ROTATION[(2 * n + 1) % len(VIDEO_ROTATION)]  # evening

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
    if pillar.lower() in ("depth", "scale", "what if") or (
            pillar == depth.TOPIC and not args.script and depth.is_depth_day(dt.date.today().toordinal())):
        pillar = depth.TOPIC
        video, caption = depth.make(os.path.join(OUT, f"{dt.date.today().isoformat()}-depth.mp4"))
        script = {"caption": caption}
        with open(video[:-4] + "-caption.txt", "w") as f:
            f.write(caption)
        print("\nCAPTION:\n" + caption)
    elif pillar.lower() in ("sketch", "visual metaphor"):
        from scroll_club import sketch
        pillar = sketch.TOPIC
        video, caption = sketch.make_reel(os.path.join(OUT, f"{dt.date.today().isoformat()}-sketch.mp4"))
        script = {"caption": caption}
        print("\nCAPTION:\n" + caption)
    elif pillar.lower() in ("aesthetic clips", "aesthetic", "ambient"):
        from scroll_club import ambient
        pillar = ambient.TOPIC
        video, caption = ambient.make(os.path.join(OUT, f"{dt.date.today().isoformat()}-aesthetic.mp4"))
        script = {"caption": caption}
        with open(video[:-4] + "-caption.txt", "w") as f:
            f.write(caption)
        print("\nCAPTION:\n" + caption)
    elif args.script:
        script = json.load(open(args.script))
    elif pillar == "news":
        script = writer.news_script(news.fetch_headlines())
    else:
        script = writer.pillar_script(pillar)

    if "segments" in script:
        stem = f"{dt.date.today().isoformat()}-{script.get('title', 'video')}"
        video = render.render(script, os.path.join(OUT, stem + ".mp4"))
        credits = []
        if script.get("footage_credit"):
            credits.append(script["footage_credit"])
        if pillar != "news":  # strategy 26: "wait for it" clip first, its payoff at the end
            from scroll_club import anticipation
            hook = anticipation.apply(video)
            if hook:
                credits.append(f"Hook clip: {hook}")
        if credits:  # credit the stock footage, just above the hashtags
            head, _, tags = script["caption"].rpartition("\n\n")
            script["caption"] = "\n\n".join([head, "\n".join(credits), tags]) if head else \
                script["caption"] + "\n\n" + "\n".join(credits)
        with open(os.path.join(OUT, stem + ".json"), "w") as f:
            json.dump(script, f, indent=2)
        with open(os.path.join(OUT, stem + "-caption.txt"), "w") as f:
            f.write(script["caption"])
        print("\nCAPTION:\n" + script["caption"])

    if args.post:
        from scroll_club import instagram
        instagram.post_reel(video, script["caption"])
        if instagram.story_on():  # also share it to the Story (repo variable AUTO_STORY)
            try:
                instagram.post_story_video(video)
            except Exception as e:  # never let the Story break the post
                print(f"::warning::Story share failed: {e}")

    if args.youtube:
        from scroll_club import youtube
        try:
            youtube.upload_short(video, script["caption"], topic=pillar)
        except Exception as e:  # never let YouTube break the Instagram post
            print(f"[youtube] upload failed: {e}")
            if not args.post:
                raise


if __name__ == "__main__":
    main()
