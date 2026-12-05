"""Strategy 31: weekly "copy the system" research (see scroll_club/systems.py).

  python research_systems.py                      # all topics
  python research_systems.py "AI and tech tips"   # one topic
"""
import sys

from scroll_club import systems

if __name__ == "__main__":
    path = systems.run(sys.argv[1:] or None)
    print(open(path, encoding="utf-8").read())
