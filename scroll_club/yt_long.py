"""Upload a big (many GB) video to YouTube in resumable chunks, then set its thumbnail.

Uses the same secrets as the Shorts uploader (YT_CLIENT_ID, YT_CLIENT_SECRET,
YT_REFRESH_TOKEN). If the connection drops, it asks YouTube how much arrived and
carries on from there instead of starting again.
"""
import json
import os
import time

import requests

from .youtube import UPLOAD_URL, access_token

CHUNK = 64 * 1024 * 1024  # must be a multiple of 256 KB
THUMB_URL = "https://www.googleapis.com/upload/youtube/v3/thumbnails/set"


def _resume_point(session, tok, size):
    r = requests.put(session, headers={"Authorization": f"Bearer {tok}",
                                       "Content-Range": f"bytes */{size}"}, timeout=60)
    if r.status_code in (200, 201):
        return size, r
    if r.status_code == 308:
        rng = r.headers.get("Range")
        return (int(rng.split("-")[1]) + 1 if rng else 0), None
    raise RuntimeError(f"YouTube resume check failed {r.status_code}: {r.text}")


def upload(video_path, meta, thumb_path=None):
    tok, tok_time = access_token(), time.time()
    size = os.path.getsize(video_path)
    r = requests.post(UPLOAD_URL, params={"uploadType": "resumable", "part": "snippet,status"},
                      headers={"Authorization": f"Bearer {tok}",
                               "Content-Type": "application/json; charset=UTF-8",
                               "X-Upload-Content-Type": "video/mp4",
                               "X-Upload-Content-Length": str(size)},
                      data=json.dumps(meta), timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"YouTube API error {r.status_code}: {r.text}")
    session = r.headers["Location"]
    pos, done, fails = 0, None, 0
    with open(video_path, "rb") as fh:
        while done is None:
            if time.time() - tok_time > 2700:  # tokens last 1 hour
                tok, tok_time = access_token(), time.time()
            fh.seek(pos)
            data = fh.read(CHUNK)
            end = pos + len(data) - 1
            try:
                r = requests.put(session, data=data, timeout=600, headers={
                    "Authorization": f"Bearer {tok}", "Content-Type": "video/mp4",
                    "Content-Range": f"bytes {pos}-{end}/{size}"})
            except requests.RequestException as e:
                r = None
                print(f"[yt] network error {e}")
            if r is not None and r.status_code in (200, 201):
                done = r
            elif r is not None and r.status_code == 308:
                rng = r.headers.get("Range")
                pos = int(rng.split("-")[1]) + 1 if rng else 0
                fails = 0
                print(f"[yt] {pos / size:6.1%} of {size / 1e9:.1f} GB", flush=True)
            else:
                fails += 1
                if r is not None and r.status_code not in (500, 502, 503, 504, 401):
                    raise RuntimeError(f"YouTube upload failed {r.status_code}: {r.text}")
                if fails > 8:
                    raise RuntimeError("YouTube upload kept failing")
                time.sleep(min(300, 5 * 2 ** fails))
                tok, tok_time = access_token(), time.time()
                pos, done = _resume_point(session, tok, size)
    vid = done.json()["id"]
    print(f"[yt] uploaded https://youtu.be/{vid} ({meta['status']['privacyStatus']})")
    if thumb_path:
        with open(thumb_path, "rb") as f:
            r = requests.post(THUMB_URL, params={"videoId": vid}, data=f.read(), timeout=120,
                              headers={"Authorization": f"Bearer {access_token()}",
                                       "Content-Type": "image/jpeg"})
        if r.status_code >= 400:
            print(f"[yt] thumbnail not set ({r.status_code}): {r.text[:300]} "
                  "- custom thumbnails need a phone-verified channel; set it in YouTube Studio")
        else:
            print("[yt] thumbnail set")
    return vid
