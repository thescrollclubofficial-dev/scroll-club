"""Upload a finished video to YouTube as a Short (official YouTube Data API v3).

Needs three secrets (get them once with `python youtube_auth.py`, see SETUP.md):
  YT_CLIENT_ID       - OAuth client id from your Google Cloud project
  YT_CLIENT_SECRET   - OAuth client secret
  YT_REFRESH_TOKEN   - long-lived refresh token for your YouTube channel

Optional:
  YT_SEO      - true (default): with ANTHROPIC_API_KEY set, a "YouTube SEO expert"
                role writes a searchable title, description intro and tags. false = use
                the Instagram hook as the title.
  YT_PRIVACY  - private (default), unlisted or public.
                Google keeps uploads from unaudited apps private no matter what,
                so start with private and press "Publish" in YouTube Studio.

A vertical video of 3 minutes or less is treated as a Short automatically;
"#Shorts" in the title/description helps it get picked up.
"""
import json
import os
import re
import time

import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
CATEGORY = {"news": "25", "AI and tech tips": "28", "surprising facts": "27",
            "money and life hacks": "26", "motivation": "22"}


def _env():
    need = ["YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"]
    missing = [k for k in need if not os.environ.get(k)]
    if missing:
        raise SystemExit(f"Missing {', '.join(missing)} — see SETUP.md, 'YouTube Shorts'.")
    return [os.environ[k].strip() for k in need]


def access_token():
    cid, secret, refresh = _env()
    r = requests.post(TOKEN_URL, data={"client_id": cid, "client_secret": secret,
                                       "refresh_token": refresh, "grant_type": "refresh_token"},
                      timeout=30)
    if r.status_code >= 400:
        raise RuntimeError(f"Google sign-in failed {r.status_code}: {r.text} "
                           "(if it says invalid_grant, run youtube_auth.py again)")
    return r.json()["access_token"]


def metadata(caption, topic=None):
    """Title = first caption line (the hook) + #Shorts. Description = caption with YouTube CTA."""
    lines = [l.strip() for l in caption.strip().splitlines() if l.strip()]
    hook = lines[0] if lines else "The Scroll Club"
    if "briefing" in hook.lower() and len(lines) > 1:  # news: headline line, so titles differ daily
        hook = lines[1]
    title = re.sub(r"[<>]", "", hook)  # YouTube rejects < and >
    tail = " #Shorts"
    if len(title) + len(tail) > 100:
        title = title[: 100 - len(tail) - 1].rstrip() + "…"
    title += tail
    body = re.sub(r"[<>]", "", caption).replace(
        "Follow @thescrollclub.official", "Subscribe to The Scroll Club")
    description = body + "\n\nInstagram: @thescrollclub.official\n#Shorts"
    tags = sorted(set(re.findall(r"#(\w+)", caption)))[:15]
    # Strategy 34: YouTube SEO role writes a searchable title + intro (Claude key only).
    s = None
    if os.environ.get("YT_SEO", "true").strip().lower() != "false":
        from . import roles
        s = roles.seo(caption, topic)
    if s:
        title = re.sub(r"[<>]", "", s["title"])[: 100 - len(tail)].rstrip() + tail
        description = re.sub(r"[<>]", "", s["intro"]) + "\n\n" + description
        tags = (s["tags"] + [t for t in tags if t not in s["tags"]])[:15]
        while len(",".join(tags)) > 450:  # YouTube caps tags at 500 characters
            tags.pop()
        print(f"[youtube] SEO title: {title}")
    return {"snippet": {"title": title, "description": description[:5000], "tags": tags,
                        "categoryId": CATEGORY.get(topic or "", "24")},
            "status": {"privacyStatus": os.environ.get("YT_PRIVACY", "private").strip() or "private",
                       "selfDeclaredMadeForKids": False}}


def upload_short(video_path, caption, topic=None):
    tok = access_token()
    body = metadata(caption, topic)
    size = os.path.getsize(video_path)
    # 1) start a resumable upload session
    r = requests.post(UPLOAD_URL, params={"uploadType": "resumable", "part": "snippet,status"},
                      headers={"Authorization": f"Bearer {tok}",
                               "Content-Type": "application/json; charset=UTF-8",
                               "X-Upload-Content-Type": "video/mp4",
                               "X-Upload-Content-Length": str(size)},
                      data=json.dumps(body), timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"YouTube API error {r.status_code}: {r.text}")
    session = r.headers["Location"]
    # 2) send the bytes (retry transient errors)
    for attempt in range(5):
        with open(video_path, "rb") as fh:
            r = requests.put(session, data=fh, timeout=900,
                             headers={"Authorization": f"Bearer {tok}", "Content-Type": "video/mp4"})
        if r.status_code in (200, 201):
            break
        if r.status_code in (500, 502, 503, 504):
            time.sleep(2 ** attempt * 5)
            continue
        raise RuntimeError(f"YouTube upload failed {r.status_code}: {r.text}")
    else:
        raise RuntimeError("YouTube upload kept failing; try again later")
    vid = r.json()["id"]
    print(f"[youtube] uploaded https://youtube.com/shorts/{vid} "
          f"({body['status']['privacyStatus']}) title: {body['snippet']['title']}")
    return vid
