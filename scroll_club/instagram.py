"""Publish a Reel with the official Instagram API (Instagram Login flow).

Needs two secrets:
  IG_USER_ID       - your Instagram professional account id
  IG_ACCESS_TOKEN  - a long-lived token with instagram_business_content_publish

The video is uploaded straight from this computer (resumable upload), so no
web hosting is needed.
"""
import json
import os
import time

import requests

API_OVERRIDE = os.environ.get("IG_GRAPH_HOST")
VERSION = os.environ.get("IG_API_VERSION", "v23.0")


def _env():
    uid, tok = os.environ.get("IG_USER_ID"), os.environ.get("IG_ACCESS_TOKEN")
    if not uid or not tok:
        raise SystemExit("Missing IG_USER_ID / IG_ACCESS_TOKEN — see SETUP.md step 2.")
    return uid, tok.strip()


def _host(tok):
    """Instagram-login tokens start with 'IG'; Facebook/system-user tokens with 'EAA'."""
    if API_OVERRIDE:
        return API_OVERRIDE
    return "https://graph.instagram.com" if tok.startswith("IG") else "https://graph.facebook.com"


def _check(r):
    if r.status_code >= 400:
        raise RuntimeError(f"Instagram API error {r.status_code}: {r.text}")
    return r.json()


def _prepare_reel(API, uid, tok, video_path, caption, share_to_feed, trial=False, thumb_offset=None):
    """Steps 1-3: create the container, upload the video, wait until processed.
    trial=True makes it a Trial Reel: shown to non-followers only, and Instagram
    never shares it to followers by itself (graduation_strategy MANUAL)."""
    fields = {"media_type": "REELS", "upload_type": "resumable", "caption": caption,
              "share_to_feed": "true" if share_to_feed else "false", "access_token": tok}
    if thumb_offset:  # cover frame in ms (skips the "wait for it" clip so covers differ)
        fields["thumb_offset"] = str(int(thumb_offset))
    if trial:
        fields["trial_params"] = json.dumps({"graduation_strategy": "MANUAL"})
    c = _check(requests.post(f"{API}/{VERSION}/{uid}/media", data=fields))
    cid = c["id"]
    upload_uri = c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{VERSION}/{cid}"
    size = os.path.getsize(video_path)
    with open(video_path, "rb") as fh:
        _check(requests.post(upload_uri, data=fh, headers={
            "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)}, timeout=600))
    for _ in range(60):
        s = _check(requests.get(f"{API}/{VERSION}/{cid}",
                                params={"fields": "status_code,status", "access_token": tok}))
        if s.get("status_code") == "FINISHED":
            return cid
        if s.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process the video: {s}")
        time.sleep(10)
    raise RuntimeError("Timed out waiting for Instagram to process the video")


def post_reel(video_path, caption, share_to_feed=True, attempts=3, trial=False, publish=True,
              thumb_offset=None):
    """publish=False uploads and checks everything but stops before anything goes
    public (used to test Trial Reels); it returns the unpublished container id."""
    uid, tok = _env()
    API = _host(tok)
    # Instagram sometimes fails an upload with "ProcessingFailedError" for no
    # reason on our side. Nothing is public until step 4, so retrying the
    # upload with a fresh container is safe and can't create a duplicate post.
    for n in range(1, attempts + 1):
        try:
            cid = _prepare_reel(API, uid, tok, video_path, caption, share_to_feed, trial, thumb_offset)
            break
        except (RuntimeError, requests.RequestException) as e:
            if n == attempts:
                raise
            print(f"[instagram] upload attempt {n} failed ({e}); retrying in 60s")
            time.sleep(60)
    if not publish:
        print(f"[instagram] container {cid} ready (trial={trial}); NOT published")
        return cid
    # 4) publish (only once, so a retry never double-posts)
    p = _check(requests.post(f"{API}/{VERSION}/{uid}/media_publish",
                             data={"creation_id": cid, "access_token": tok}))
    print(f"[instagram] published media id {p['id']}")
    return p["id"]


def story_on():
    """Repo variable AUTO_STORY=true: every post is also shared to the Story."""
    return os.environ.get("AUTO_STORY", "").strip().lower() == "true"


def post_story_video(video_path):
    """Share a vertical video to the Story (resumable upload, like a Reel)."""
    uid, tok = _env()
    API = _host(tok)
    c = _check(requests.post(f"{API}/{VERSION}/{uid}/media", data={
        "media_type": "STORIES", "upload_type": "resumable", "access_token": tok}))
    cid = c["id"]
    upload_uri = c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{VERSION}/{cid}"
    size = os.path.getsize(video_path)
    with open(video_path, "rb") as fh:
        _check(requests.post(upload_uri, data=fh, headers={
            "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)}, timeout=600))
    _wait(API, cid, tok, "story video", tries=60, pause=10)
    p = _check(requests.post(f"{API}/{VERSION}/{uid}/media_publish",
                             data={"creation_id": cid, "access_token": tok}))
    print(f"[instagram] published story id {p['id']}")
    return p["id"]


def post_story_image(image_url):
    """Share a 1080x1920 JPEG (public URL) to the Story."""
    uid, tok = _env()
    API = _host(tok)
    c = _check(requests.post(f"{API}/{VERSION}/{uid}/media", data={
        "media_type": "STORIES", "image_url": image_url, "access_token": tok}))
    _wait(API, c["id"], tok, "story image")
    p = _check(requests.post(f"{API}/{VERSION}/{uid}/media_publish",
                             data={"creation_id": c["id"], "access_token": tok}))
    print(f"[instagram] published story id {p['id']}")
    return p["id"]


def refresh_token():
    """Long-lived tokens last 60 days; this returns a fresh one."""
    _, tok = _env()
    API = _host(tok)
    r = _check(requests.get(f"{API}/refresh_access_token",
                            params={"grant_type": "ig_refresh_token", "access_token": tok}))
    return r["access_token"]


def _wait(API, cid, tok, what, tries=30, pause=5):
    for _ in range(tries):
        s = _check(requests.get(f"{API}/{VERSION}/{cid}",
                                params={"fields": "status_code", "access_token": tok}))
        if s.get("status_code") == "FINISHED":
            return
        if s.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process the {what}: {s}")
        time.sleep(pause)
    raise RuntimeError(f"Timed out waiting for Instagram to process the {what}")


def post_carousel(image_urls, caption):
    """Images must be public JPEG URLs (see media_host.py). 2-10 images."""
    uid, tok = _env()
    API = _host(tok)
    children = []
    for url in image_urls[:10]:
        c = _check(requests.post(f"{API}/{VERSION}/{uid}/media", data={
            "image_url": url, "is_carousel_item": "true", "access_token": tok}))
        children.append(c["id"])
    for cid in children:
        _wait(API, cid, tok, "carousel image")
    c = _check(requests.post(f"{API}/{VERSION}/{uid}/media", data={
        "media_type": "CAROUSEL", "children": ",".join(children), "caption": caption,
        "access_token": tok}))
    _wait(API, c["id"], tok, "carousel")
    p = _check(requests.post(f"{API}/{VERSION}/{uid}/media_publish",
                             data={"creation_id": c["id"], "access_token": tok}))
    print(f"[instagram] published carousel media id {p['id']}")
    return p["id"]


def post_image(image_url, caption):
    uid, tok = _env()
    API = _host(tok)
    c = _check(requests.post(f"{API}/{VERSION}/{uid}/media", data={
        "image_url": image_url, "caption": caption, "access_token": tok}))
    _wait(API, c["id"], tok, "image")
    p = _check(requests.post(f"{API}/{VERSION}/{uid}/media_publish",
                             data={"creation_id": c["id"], "access_token": tok}))
    print(f"[instagram] published image media id {p['id']}")
    return p["id"]
