"""The Scroll Club comment-keyword DM bot.

Reads the comments on recent posts. When someone comments a keyword from
scroll_club/offers.py (TOOLS, BUDGET, FACTS, READY), it sends them the matching
DM as an Instagram "private reply" and answers the comment with "Sent! Check
your DMs". Each comment is answered once, and each person gets each offer once.

Examples:
  python dm_bot.py --check        # test the key and permissions, sends nothing
  python dm_bot.py                # dry run: list who WOULD get a DM, sends nothing
  python dm_bot.py --send         # really send the DMs and replies

Needs IG_USER_ID and IG_ACCESS_TOKEN (the same as posting), with the extra
permissions instagram_manage_comments + instagram_manage_messages
(or instagram_business_manage_comments + instagram_business_manage_messages).
Optional: DM_SENDER_ID = your Facebook Page id, if Meta says messages must be
sent from the Page (Facebook-login tokens). Default: IG_USER_ID.

Memory of who was answered lives in state/dm_log.json (kept in the repo).
"""
import argparse
import datetime as dt
import json
import os
import random
import re
import sys
import time

import requests

from scroll_club import instagram
from scroll_club.offers import BY_KEYWORD, PUBLIC_REPLIES

ROOT = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(ROOT, "state", "dm_log.json")
WINDOW_DAYS = 7          # Instagram only allows private replies to comments < 7 days old
KEEP_DAYS = 45           # forget log entries older than this
MAX_PER_RUN = int(os.environ.get("DM_MAX_PER_RUN", "40"))


def now():
    return dt.datetime.now(dt.timezone.utc)


def parse_time(s):
    # Instagram gives "2026-12-02T15:04:10+0000"
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S%z")


def load_state():
    try:
        with open(STATE) as f:
            st = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        st = {}
    st.setdefault("comments", {})
    st.setdefault("people", {})
    return st


def save_state(st):
    cutoff = (now() - dt.timedelta(days=KEEP_DAYS)).isoformat()
    for k in ("comments", "people"):
        st[k] = {i: v for i, v in st[k].items() if v.get("at", "") >= cutoff}
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w") as f:
        json.dump(st, f, indent=1, sort_keys=True)
        f.write("\n")


def keyword_in(text):
    """The offer keyword in a comment, matched as a whole word, any case."""
    words = set(re.findall(r"[a-z0-9]+", (text or "").lower()))
    for kw in BY_KEYWORD:
        if kw.lower() in words:
            return kw
    return None


class Api:
    def __init__(self):
        self.uid, self.tok = instagram._env()
        self.base = f"{instagram._host(self.tok)}/{instagram.VERSION}"
        self.sender = os.environ.get("DM_SENDER_ID", "").strip() or self.uid

    def get(self, path, **params):
        params["access_token"] = self.tok
        r = requests.get(f"{self.base}/{path}", params=params, timeout=30)
        return instagram._check(r)

    def pages(self, path, **params):
        data = self.get(path, **params)
        while True:
            yield from data.get("data", [])
            nxt = data.get("paging", {}).get("next")
            if not nxt:
                return
            data = instagram._check(requests.get(nxt, timeout=30))

    def private_reply(self, comment_id, text):
        r = requests.post(f"{self.base}/{self.sender}/messages",
                          params={"access_token": self.tok},
                          json={"recipient": {"comment_id": comment_id},
                                "message": {"text": text}}, timeout=30)
        return instagram._check(r)

    def public_reply(self, comment_id, text):
        r = requests.post(f"{self.base}/{comment_id}/replies",
                          data={"message": text, "access_token": self.tok}, timeout=30)
        return instagram._check(r)


def recent_media(api):
    cutoff = now() - dt.timedelta(days=WINDOW_DAYS)
    out = []
    for m in api.pages(f"{api.uid}/media", fields="id,timestamp,caption,permalink", limit=25):
        if parse_time(m["timestamp"]) < cutoff:
            break  # newest first, so everything after is older
        out.append(m)
    return out


def find_work(api, st, me):
    """Comments that asked for an offer and haven't been answered."""
    cutoff = now() - dt.timedelta(days=WINDOW_DAYS)
    todo = []
    for m in recent_media(api):
        for c in api.pages(f"{m['id']}/comments", fields="id,text,timestamp,username", limit=50):
            if c["id"] in st["comments"]:
                continue
            user = (c.get("username") or "").lower()
            if user == me:
                continue
            if parse_time(c["timestamp"]) < cutoff:
                continue
            kw = keyword_in(c.get("text"))
            if not kw:
                continue
            if f"{user}|{kw}" in st["people"]:
                continue  # already sent this person this offer
            if any(t["user"] == user and t["kw"] == kw for t in todo):
                continue  # same person commented twice in this run
            todo.append({"id": c["id"], "user": user, "kw": kw, "text": c.get("text", ""),
                         "post": m.get("permalink", m["id"])})
    return todo


def check(api):
    ok = True
    try:
        me = api.get(api.uid, fields="username")
        print(f"OK   key works for @{me.get('username')}")
    except Exception as e:
        print(f"FAIL key: {e}")
        return False
    try:
        media = recent_media(api)
        print(f"OK   {len(media)} post(s) from the last {WINDOW_DAYS} days")
    except Exception as e:
        print(f"FAIL reading posts: {e}")
        return False
    if media:
        try:
            n = sum(1 for _ in api.pages(f"{media[0]['id']}/comments", fields="id", limit=50))
            print(f"OK   reading comments ({n} on the newest post)")
        except Exception as e:
            ok = False
            print(f"FAIL reading comments (needs instagram_manage_comments): {e}")
    print(f"INFO DMs will be sent from id {api.sender}")
    print("INFO sending a DM can't be tested without messaging someone;"
          " use --send with a test comment from your own personal account.")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--send", action="store_true", help="really send (default is a dry run)")
    ap.add_argument("--check", action="store_true", help="only test the key and permissions")
    ap.add_argument("--no-public-reply", action="store_true", help="DM only, don't reply under the comment")
    args = ap.parse_args()

    api = Api()
    if args.check:
        sys.exit(0 if check(api) else 1)

    me = (api.get(api.uid, fields="username").get("username") or "").lower()
    st = load_state()
    todo = find_work(api, st, me)
    mode = "SENDING" if args.send else "DRY RUN (nothing is sent; add --send to send)"
    print(f"[dm] {mode}: {len(todo)} comment(s) asked for an offer")

    sent = failed = 0
    for t in todo[:MAX_PER_RUN]:
        print(f"[dm] @{t['user']} commented \"{t['text'][:60]}\" -> {t['kw']} ({t['post']})")
        if not args.send:
            continue
        try:
            api.private_reply(t["id"], BY_KEYWORD[t["kw"]]["dm"])
        except Exception as e:
            failed += 1
            print(f"[dm]   DM failed: {e}")
            # Instagram allows only one private reply per comment; if it says
            # it was already answered, remember it so we stop retrying.
            if "already" in str(e).lower():
                st["comments"][t["id"]] = {"at": now().isoformat(), "user": t["user"],
                                           "kw": t["kw"], "status": "already"}
            continue
        stamp = {"at": now().isoformat(), "user": t["user"], "kw": t["kw"], "status": "sent"}
        st["comments"][t["id"]] = stamp
        st["people"][f"{t['user']}|{t['kw']}"] = stamp
        sent += 1
        if not args.no_public_reply:
            try:
                api.public_reply(t["id"], random.choice(PUBLIC_REPLIES))
            except Exception as e:
                print(f"[dm]   DM sent, public reply failed: {e}")
        time.sleep(2)

    if args.send:
        save_state(st)
    if len(todo) > MAX_PER_RUN:
        print(f"[dm] {len(todo) - MAX_PER_RUN} more left for the next run")
    print(f"[dm] done: {sent} sent, {failed} failed")
    if failed and not sent:
        sys.exit(1)


if __name__ == "__main__":
    main()
