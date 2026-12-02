"""Fetch today's top world headlines from trusted RSS feeds."""
import html
import re
import time

import feedparser

# Trusted, neutral sources with public RSS feeds.
FEEDS = [
    ("BBC News", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("NPR", "https://feeds.npr.org/1004/rss.xml"),
    ("The Guardian", "https://www.theguardian.com/world/rss"),
]

# Skip stories that don't suit a quick, neutral 10-second recap.
SKIP_WORDS = ["live:", "watch:", "quiz", "in pictures", "podcast", "opinion"]


def _clean(text):
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    return re.sub(r"\s+", " ", text).strip()


def fetch_headlines(max_age_hours=30, limit=15):
    items = []
    now = time.time()
    for source, url in FEEDS:
        try:
            feed = feedparser.parse(url)
        except Exception as e:  # network problems shouldn't kill the run
            print(f"[news] could not read {source}: {e}")
            continue
        for rank, e in enumerate(feed.entries[:limit]):
            title = _clean(e.get("title"))
            if not title or any(w in title.lower() for w in SKIP_WORDS):
                continue
            published = e.get("published_parsed") or e.get("updated_parsed")
            ts = time.mktime(published) if published else now
            if now - ts > max_age_hours * 3600:
                continue
            items.append({
                "source": source,
                "title": title,
                "summary": _clean(e.get("summary"))[:400],
                "link": e.get("link", ""),
                "rank": rank,
            })
    print(f"[news] {len(items)} fresh headlines")
    return items
