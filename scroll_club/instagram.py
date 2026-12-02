"""Publish a Reel with the official Instagram API (Instagram Login flow).

Needs two secrets:
  IG_USER_ID       - your Instagram professional account id
  IG_ACCESS_TOKEN  - a long-lived token with instagram_business_content_publish

The video is uploaded straight from this computer (resumable upload), so no
web hosting is needed.
"""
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


def post_reel(video_path, caption, share_to_feed=True):
    uid, tok = _env()
    API = _host(tok)
    # 1) create an upload container
    c = _check(requests.post(f"{API}/{VERSION}/{uid}/media", data={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption,
        "share_to_feed": "true" if share_to_feed else "false", "access_token": tok}))
    cid = c["id"]
    upload_uri = c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{VERSION}/{cid}"
    # 2) upload the video bytes
    size = os.path.getsize(video_path)
    with open(video_path, "rb") as fh:
        _check(requests.post(upload_uri, data=fh, headers={
            "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)}, timeout=600))
    # 3) wait for Instagram to process it
    for _ in range(60):
        s = _check(requests.get(f"{API}/{VERSION}/{cid}",
                                params={"fields": "status_code,status", "access_token": tok}))
        if s.get("status_code") == "FINISHED":
            break
        if s.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process the video: {s}")
        time.sleep(10)
    else:
        raise RuntimeError("Timed out waiting for Instagram to process the video")
    # 4) publish
    p = _check(requests.post(f"{API}/{VERSION}/{uid}/media_publish",
                             data={"creation_id": cid, "access_token": tok}))
    print(f"[instagram] published media id {p['id']}")
    return p["id"]


def refresh_token():
    """Long-lived tokens last 60 days; this returns a fresh one."""
    _, tok = _env()
    API = _host(tok)
    r = _check(requests.get(f"{API}/refresh_access_token",
                            params={"grant_type": "ig_refresh_token", "access_token": tok}))
    return r["access_token"]
