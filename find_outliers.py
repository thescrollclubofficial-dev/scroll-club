"""Find viral outliers on competitor pages (strategy 06).

  python find_outliers.py            # reads competitors.txt, writes research/
  python find_outliers.py mrbeast    # check one or more pages right now

Needs IG_USER_ID and IG_ACCESS_TOKEN (same as posting). See README.md.
"""
import sys

from scroll_club import outliers

if __name__ == "__main__":
    pages = [("adhoc", u.lstrip("@")) for u in sys.argv[1:]] or None
    outliers.run(pages)
