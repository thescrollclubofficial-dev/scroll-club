"""Put images at a public web address so Instagram can fetch them.

Instagram's API only accepts photos by URL. We upload the slides to a small
PUBLIC GitHub repo that holds nothing but images (the code repo stays private).

Settings (GitHub -> Settings -> Secrets and variables -> Actions):
  MEDIA_REPO   variable, e.g. thescrollclubofficial-dev/scroll-club-media
  MEDIA_TOKEN  secret, a fine-grained token with "Contents: Read and write"
               on that one repo only
"""
import base64
import os
import time

import requests


def upload(paths, folder):
    repo = os.environ.get("MEDIA_REPO")
    tok = os.environ.get("MEDIA_TOKEN")
    if not repo or not tok:
        raise SystemExit("Missing MEDIA_REPO / MEDIA_TOKEN: see SETUP.md, 'Carousels'.")
    branch = os.environ.get("MEDIA_BRANCH", "main")
    h = {"Authorization": f"Bearer {tok.strip()}", "Accept": "application/vnd.github+json"}
    urls = []
    for p in paths:
        dest = f"{folder}/{os.path.basename(p)}"
        api = f"https://api.github.com/repos/{repo}/contents/{dest}"
        body = {"message": f"add {dest}", "branch": branch,
                "content": base64.b64encode(open(p, "rb").read()).decode()}
        old = requests.get(api, headers=h, params={"ref": branch})
        if old.status_code == 200:
            body["sha"] = old.json()["sha"]
        r = requests.put(api, headers=h, json=body, timeout=60)
        if r.status_code >= 300:
            raise RuntimeError(f"Image upload failed {r.status_code}: {r.text}")
        urls.append(f"https://raw.githubusercontent.com/{repo}/{branch}/{dest}")
        print(f"[media] {urls[-1]}")
    # make sure the first file is reachable before Instagram tries
    for _ in range(12):
        if requests.head(urls[0], timeout=20).status_code == 200:
            break
        time.sleep(5)
    return urls
