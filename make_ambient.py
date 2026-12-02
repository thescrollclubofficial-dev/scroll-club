"""Make a calm aesthetic clip (stock footage + quote + ambient sound) on its own.

Examples:
  python make_ambient.py                          # today's 12-second loop
  python make_ambient.py --scene "misty forest"   # pick the footage search words
  python make_ambient.py --minutes 10             # also a 10-minute version for YouTube
  python make_ambient.py --post                   # post the loop to Instagram

Needs a free PEXELS_API_KEY (or PIXABAY_API_KEY) for real footage; without one it
uses a soft glow background. See README.md, "Aesthetic clips".
"""
import argparse
import datetime as dt
import os

from scroll_club import ambient

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", help="footage search words, e.g. 'rain on window'")
    ap.add_argument("--minutes", type=float, help="also make a long version this many minutes long")
    ap.add_argument("--post", action="store_true", help="publish the loop to Instagram")
    ap.add_argument("--youtube", action="store_true", help="also upload the loop to YouTube Shorts")
    args = ap.parse_args()

    os.makedirs(OUT, exist_ok=True)
    stem = os.path.join(OUT, f"{dt.date.today().isoformat()}-aesthetic")
    video, caption = ambient.make(stem + ".mp4", scene_query=args.scene)
    with open(stem + "-caption.txt", "w") as f:
        f.write(caption)
    print("\nCAPTION:\n" + caption)
    if args.minutes:
        ambient.long_version(video, args.minutes, f"{stem}-{int(args.minutes)}min.mp4")
    if args.post:
        from scroll_club import instagram
        instagram.post_reel(video, caption)
    if args.youtube:
        from scroll_club import youtube
        youtube.upload_short(video, caption, topic=ambient.TOPIC)


if __name__ == "__main__":
    main()
