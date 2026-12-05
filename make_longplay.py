"""Make (and optionally upload) a cozy 10-hour YouTube video.

Examples:
  python make_longplay.py --scene fireplace --preview            # 2-minute check
  python make_longplay.py --scene snow --hours 10                 # full video, no upload
  python make_longplay.py --scene christmas --hours 10 --upload   # full video + YouTube

Scenes, footage and music live in scroll_club/longplay_scenes.json.
Needs PIXABAY_API_KEY; --upload also needs the YouTube secrets (see SETUP.md).
"""
import argparse
import os

from scroll_club import longplay

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "longplay")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True, choices=sorted(longplay.SCENES))
    ap.add_argument("--hours", type=float, default=10)
    ap.add_argument("--preview", action="store_true", help="2-minute version, uploaded private")
    ap.add_argument("--upload", action="store_true", help="upload to YouTube")
    ap.add_argument("--privacy", choices=["private", "unlisted", "public"],
                    help="override YT_PRIVACY for this upload")
    args = ap.parse_args()
    video, thumb, meta = longplay.build(args.scene, args.hours, OUT, preview=args.preview)
    print(f"[longplay] done: {video} ({os.path.getsize(video) / 1e9:.2f} GB)")
    print("TITLE:", meta["snippet"]["title"])
    if args.privacy and not args.preview:
        meta["status"]["privacyStatus"] = args.privacy
    if args.upload:
        from scroll_club import yt_long
        yt_long.upload(video, meta, thumb)


if __name__ == "__main__":
    main()
