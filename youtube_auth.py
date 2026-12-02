"""One-time YouTube sign-in. Run this on YOUR computer (needs a browser):

    python youtube_auth.py CLIENT_ID CLIENT_SECRET

It opens Google's sign-in page. Pick the Google account that owns
The Scroll Club channel, allow "Manage your YouTube videos", and it prints
YT_REFRESH_TOKEN. Paste that into GitHub (Settings > Secrets > Actions).
Only uses Python's standard library.
"""
import http.server
import json
import secrets
import sys
import urllib.parse
import urllib.request
import webbrowser

SCOPE = "https://www.googleapis.com/auth/youtube.upload"
PORT = 8765


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    cid, secret = sys.argv[1], sys.argv[2]
    redirect = f"http://127.0.0.1:{PORT}/"
    state = secrets.token_urlsafe(16)
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
        "access_type": "offline", "prompt": "consent", "state": state})
    got = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            got.update({k: v[0] for k, v in q.items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h2>Done. You can close this tab and go back to the terminal.</h2>")

        def log_message(self, *a):
            pass

    print("Opening your browser. If it doesn't open, paste this link:\n\n" + url + "\n")
    webbrowser.open(url)
    srv = http.server.HTTPServer(("127.0.0.1", PORT), Handler)
    while "code" not in got and "error" not in got:
        srv.handle_request()
    if got.get("state") != state or "code" not in got:
        sys.exit(f"Sign-in failed: {got.get('error', 'state mismatch')}")
    data = urllib.parse.urlencode({"code": got["code"], "client_id": cid, "client_secret": secret,
                                   "redirect_uri": redirect, "grant_type": "authorization_code"}).encode()
    tok = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", data))
    if "refresh_token" not in tok:
        sys.exit(f"No refresh token returned: {tok}")
    print("\nYT_REFRESH_TOKEN =\n\n" + tok["refresh_token"] + "\n")
    print("Add it as a GitHub secret named YT_REFRESH_TOKEN (plus YT_CLIENT_ID and YT_CLIENT_SECRET).")


if __name__ == "__main__":
    main()
