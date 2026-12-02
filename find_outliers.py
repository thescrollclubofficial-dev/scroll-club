"""Find viral outliers on competitor pages (strategy 06).

  python find_outliers.py            # reads competitors.txt, writes research/
  python find_outliers.py mrbeast    # check one or more pages right now
  python find_outliers.py --check    # show what the Instagram key is allowed to do

Needs IG_USER_ID and IG_ACCESS_TOKEN (same as posting). See README.md.
"""
import datetime as dt
import os
import sys

import requests

from scroll_club import outliers


def check():
    tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    uid = os.environ.get("IG_USER_ID", "")
    lines = [f"# Key check, {dt.date.today()}", "",
             f"Key type: starts with `{tok[:2]}` ({'Facebook/system user' if tok.startswith('EAA') else 'Instagram login' if tok.startswith('IG') else 'unknown'}), length {len(tok)}", ""]
    for host in ("https://graph.facebook.com", "https://graph.instagram.com"):
        for path, params in (("me", {"fields": "id,name,username"}),
                             ("me/permissions", {}),
                             ("me/accounts", {"fields": "name,instagram_business_account"}),
                             (uid, {"fields": "username,followers_count"}),
                             (uid, {"fields": "business_discovery.username(natgeo){followers_count}"})):
            try:
                r = requests.get(f"{host}/{outliers.VERSION}/{path}",
                                 params=dict(params, access_token=tok), timeout=30)
                body = r.text[:1500].replace(tok, "***")
            except Exception as e:
                body, r = str(e)[:200], None
            lines.append(f"- `{host.split('//')[1]}/{path.replace(uid, 'IG_USER_ID')}` "
                         f"{params.get('fields', '')[:40]} → {r.status_code if r is not None else 'ERR'}: {body}")
        lines.append("")
    os.makedirs(outliers.OUT, exist_ok=True)
    path = os.path.join(outliers.OUT, f"outliers-{dt.date.today().isoformat()}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--check"]:
        check()
    else:
        pages = [("adhoc", u.lstrip("@")) for u in sys.argv[1:]] or None
        outliers.run(pages)
"""Find viral outliers on competitor pages (strategy 06).

  python find_outliers.py            # reads competitors.txt, writes research/
  python find_outliers.py mrbeast    # check one or more pages right now
  python find_outliers.py --check    # show what the Instagram key is allowed to do

Needs IG_USER_ID and IG_ACCESS_TOKEN (same as posting). See README.md.
"""
import datetime as dt
import os
import sys

import requests

from scroll_club import outliers


def check():
    tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    uid = os.environ.get("IG_USER_ID", "")
    lines = [f"# Key check, {dt.date.today()}", "",
             f"Key type: starts with `{tok[:2]}` ({'Facebook/system user' if tok.startswith('EAA') else 'Instagram login' if tok.startswith('IG') else 'unknown'}), length {len(tok)}", ""]
    for host in ("https://graph.facebook.com", "https://graph.instagram.com"):
        for path, params in (("me", {"fields": "id,name,username"}),
                             ("me/permissions", {}),
                             (uid, {"fields": "username,followers_count"}),
                             (uid, {"fields": "business_discovery.username(natgeo){followers_count}"})):
            try:
                r = requests.get(f"{host}/{outliers.VERSION}/{path}",
                                 params=dict(params, access_token=tok), timeout=30)
                body = r.text[:300].replace(tok, "***")
            except Exception as e:
                body, r = str(e)[:200], None
            lines.append(f"- `{host.split('//')[1]}/{path.replace(uid, 'IG_USER_ID')}` "
                         f"{params.get('fields', '')[:40]} → {r.status_code if r is not None else 'ERR'}: {body}")
        lines.append("")
    os.makedirs(outliers.OUT, exist_ok=True)
    path = os.path.join(outliers.OUT, f"outliers-{dt.date.today().isoformat()}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--check"]:
        check()
    else:
        pages = [("adhoc", u.lstrip("@")) for u in sys.argv[1:]] or None
        outliers.run(pages)
