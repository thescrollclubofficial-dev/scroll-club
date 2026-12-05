"""Strategy 28: Trial Reels hook test (see scroll_club/trials.py).

  python trial_reels.py                 # judge a 2-day-old test (post the winner), then start a new one
  python trial_reels.py --mode check    # make 3 versions and upload them as Trial Reels, but do NOT publish
  python trial_reels.py --mode dry-run  # only make the 3 videos (no Instagram at all)
  python trial_reels.py --judge-only --no-post   # show today's numbers, change nothing
"""
import argparse
import datetime as dt

from scroll_club import trials


def topic_for(day=None):
    """A plain topic that isn't already in today's midday/evening plan."""
    import make_video
    day = day or dt.date.today()
    used = {make_video.topic_of(p) for p in make_video.plan(day)}
    options = [t for t in make_video.ROTATION if t not in used] or make_video.ROTATION
    return options[day.toordinal() % len(options)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["post", "check", "dry-run"], default="post")
    ap.add_argument("--topic")
    ap.add_argument("--judge-only", action="store_true")
    ap.add_argument("--no-post", action="store_true", help="with --judge-only: just show the numbers")
    args = ap.parse_args()

    if args.mode == "post":
        result = trials.judge(post=not args.no_post)
        if args.judge_only or result == "wait":
            return
    topic = args.topic or topic_for()
    print(f"[trials] new test: {topic} (mode {args.mode})")
    test = trials.start(topic, args.mode)
    if not test:
        print("::warning::Trial test skipped (no Claude key or no hooks)")


if __name__ == "__main__":
    main()
