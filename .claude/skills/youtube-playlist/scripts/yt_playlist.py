#!/usr/bin/env python3
"""Create a YouTube playlist in the user's own account from a list of songs (YouTube Data API v3).

Commands:
  auth-check                 exit 0 and print the channel if signed in; exit 2 with what is missing otherwise
  auth [--wait SECONDS]      one-time OAuth sign-in: prints a Google URL; the user opens it, picks their account and
                             approves; Google redirects to localhost:8765 and the token is saved to
                             contexts/youtube/token.json (never committed). Waits up to 10 minutes.
  auth-finish --url URL      fallback when the redirect never reaches this script: the localhost address the
                             browser ended on (it carries the one-time code) completes the sign-in
  artist-tracks --artist NAME
                             the artist's songs from their YouTube '<artist> - Topic' channel, most viewed first
                             (for artist playlists: pick only from this list)
  remove --playlist-id ID --video-ids A,B
                             take badly matched videos out of a playlist (then re-run create with --playlist-id)
  create --spec FILE [--count N] [--playlist-id ID]
                             resolve each song to a YouTube video, create the playlist (or append to --playlist-id)
                             and add up to N songs (default: the spec's "count", else 20). Writes a report JSON next
                             to the spec and prints it.

Spec (JSON, written by Claude):
  {"genre": "...", "title": "...", "description": "...", "privacy": "private|unlisted|public", "count": 15,
   "songs": [{"artist": "...", "title": "...", "film": "..."}, ...]}   # "film" optional (soundtrack songs);
                                                     # "video_id" optional: added as is, no search (artist-tracks)
                                                                     # list spares beyond "count": misses are skipped

Quota (free tier 10,000 units/day): search = 100, playlist create = 50, add item = 50.
A 20-song playlist costs about 3,050 units, so roughly 3 playlists a day.
"""
import argparse
import html
import json
import os
import re
import sys
import warnings

warnings.filterwarnings("ignore", category=FutureWarning, module=r"google\.")   # Python 3.10 support notice
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _venv  # noqa: E402,F401  (re-runs in the project .venv)

PROJECT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
CRED_DIR = os.environ.get("YT_PLAYLIST_CRED_DIR", os.path.join(PROJECT, "contexts", "youtube"))
CLIENT = os.path.join(CRED_DIR, "client_secret.json")
TOKEN = os.path.join(CRED_DIR, "token.json")
SCOPES = ["https://www.googleapis.com/auth/youtube"]
MIN_COUNT, MAX_COUNT = 10, 20


def need_packages():
    try:
        import googleapiclient  # noqa: F401
        import google_auth_oauthlib  # noqa: F401
    except ImportError:
        sys.exit("missing packages (google-api-python-client, google-auth-oauthlib): run ./claude.sh from the project root")


def load_creds():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    if not os.path.exists(TOKEN):
        return None
    creds = Credentials.from_authorized_user_file(TOKEN, SCOPES)
    if creds.valid:
        return creds
    if creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except Exception:
            return None
        save_token(creds)
        return creds
    return None


def save_token(creds):
    os.makedirs(CRED_DIR, exist_ok=True)
    with open(TOKEN, "w", encoding="utf-8") as f:
        f.write(creds.to_json())
    os.chmod(TOKEN, 0o600)


def service(creds):
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def cmd_auth_check(_):
    need_packages()
    if not os.path.exists(CLIENT):
        print(json.dumps({"ok": False, "missing": "client_secret", "path": CLIENT}))
        sys.exit(2)
    creds = load_creds()
    if not creds:
        print(json.dumps({"ok": False, "missing": "token", "path": TOKEN}))
        sys.exit(2)
    ch = service(creds).channels().list(part="snippet", mine=True).execute().get("items", [])
    if not ch:
        print(json.dumps({"ok": False, "missing": "channel",
                          "hint": "this Google account has no YouTube channel; create one at youtube.com first"}))
        sys.exit(2)
    print(json.dumps({"ok": True, "channel": ch[0]["snippet"]["title"], "channel_id": ch[0]["id"]}))


REDIRECT = "http://localhost:8765/"
PENDING = os.path.join(CRED_DIR, "pending_auth.json")   # state + PKCE verifier between `auth` and `auth-finish`


def _flow(state=None, verifier=None):
    from google_auth_oauthlib.flow import InstalledAppFlow
    if not os.path.exists(CLIENT):
        sys.exit(f"no OAuth client file at {CLIENT} (see the skill's references/setup.md)")
    flow = InstalledAppFlow.from_client_secrets_file(CLIENT, SCOPES, state=state, code_verifier=verifier,
                                                     autogenerate_code_verifier=verifier is None)
    flow.redirect_uri = REDIRECT
    return flow


def _finish(url):
    """Exchange the redirect URL (http://localhost:8765/?state=..&code=..) for a token and save it."""
    from urllib.parse import parse_qs, urlparse
    if not os.path.exists(PENDING):
        sys.exit("no sign-in in progress: run the auth command first")
    pend = json.load(open(PENDING, encoding="utf-8"))
    q = parse_qs(urlparse(url).query)
    if "error" in q:
        sys.exit(f"Google returned an error: {q['error'][0]}")
    if q.get("state", [None])[0] != pend["state"]:
        sys.exit("this URL belongs to a different sign-in attempt: run the auth command again")
    flow = _flow(pend["state"], pend["code_verifier"])
    flow.fetch_token(authorization_response=url.replace("http://", "https://", 1))
    save_token(flow.credentials)
    os.remove(PENDING)
    print(json.dumps({"ok": True, "token": TOKEN}))


def cmd_auth(a):
    """Print the Google URL, then wait (up to --wait seconds) on localhost:8765 for Google's redirect.
    Stray connections (browser preconnects, probes) are ignored. If the redirect never arrives (WSL port
    forwarding off), the user copies the final address from the browser and `auth-finish --url` completes it."""
    need_packages()
    import http.server
    import time
    sys.stdout.reconfigure(line_buffering=True)   # the URL must show up at once when run in the background
    flow = _flow()
    url, state = flow.authorization_url(prompt="consent", access_type="offline")
    os.makedirs(CRED_DIR, exist_ok=True)
    with open(PENDING, "w", encoding="utf-8") as f:
        json.dump({"state": state, "code_verifier": flow.code_verifier}, f)
    os.chmod(PENDING, 0o600)
    print("OPEN THIS URL IN YOUR BROWSER:\n" + url + "\n")
    got = {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            from urllib.parse import parse_qs, urlparse
            q = parse_qs(urlparse(self.path).query)
            reply = "code" in q or "error" in q
            ok = reply and q.get("state", [None])[0] == state   # a reply to an older link can't be used: ignore it
            if ok:
                got["url"] = "http://localhost:8765" + self.path
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            msg = ("Signed in. You can close this tab and return to Claude." if ok else
                   "This was an older sign-in link. Close this tab and open the newest link Claude gave you."
                   if reply else "Waiting for Google sign-in...")
            self.wfile.write(f"<html><body><h3>{msg}</h3></body></html>".encode())

        def log_message(self, *args):
            pass   # silence the default per-request log: it would print the one-time code to the output

    try:
        srv = http.server.HTTPServer(("localhost", 8765), H)
    except OSError as e:
        print(json.dumps({"ok": False, "error": f"port 8765 busy ({e}); finish with auth-finish --url"}))
        sys.exit(1)
    srv.timeout = 5
    deadline = time.time() + a.wait
    while "url" not in got and time.time() < deadline:
        srv.handle_request()
    srv.server_close()
    if "url" not in got:
        print(json.dumps({"ok": False, "error": "no redirect received; if the browser ended on a localhost page, "
                          "copy its full address and run: auth-finish --url '<address>'"}))
        sys.exit(1)
    _finish(got["url"])


def cmd_auth_finish(a):
    need_packages()
    _finish(a.url)


def norm(s):
    s = (s or "").casefold()
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", s)
    return " ".join(re.sub(r"[^\w\s]", " ", s).split())


BAD = re.compile(r"(\b(cover|karaoke|instrumental|8d|slowed|sped up|nightcore|reaction|lesson|tutorial|remix|"
                 r"live|concert|unplugged|1 hour|10 hours|loop|status|translation|meaning|ringtone)\b|#?shorts\b)", re.I)
# Official uploaders of film/label music: their uploads are the studio versions
LABELS = re.compile(r"^(T-Series|Sony Music India|Zee Music Company|Saregama|Tips Official|YRF|Eros Now Music|"
                    r"Venus|Times Music|Speed Records|Universal Music India|Aditya Music|Lahari Music)", re.I)


def score(item, artist, title, film=None):
    sn = item["snippet"]
    raw = html.unescape(sn["title"])
    vt, ch = norm(raw), html.unescape(sn["channelTitle"])
    a, t = norm(artist), norm(title)
    s = 0
    if t and t in vt:
        s += 4
    if a and (a in vt or a in norm(ch)):
        s += 3
    if film and norm(film) in vt:   # label uploads (T-Series, Zee Music...) name the film, not the singer
        s += 3
    if ch.endswith(" - Topic") or "VEVO" in ch or LABELS.search(ch):
        s += 2
    if "official" in vt:
        s += 1
    want_bad = BAD.search(f"{artist} {title}")
    if BAD.search(sn["title"]) and not want_bad:
        s -= 5
    return s


def resolve(yt, artist, title, film=None):
    q = f"{title} {film} {artist}" if film else f"{artist} {title}"
    res = yt.search().list(part="snippet", q=q, type="video", videoCategoryId="10", maxResults=5,
                           safeSearch="none").execute().get("items", [])
    best = max(res, key=lambda it: score(it, artist, title, film), default=None)
    if not best or score(best, artist, title, film) < 6:   # need the song title plus the artist at least
        return None
    return {"video_id": best["id"]["videoId"], "video_title": best["snippet"]["title"],
            "channel": best["snippet"]["channelTitle"], "score": score(best, artist, title, film)}


def cmd_artist_tracks(a):
    """List an artist's songs from their auto-generated '<artist> - Topic' channel, most viewed first, so an
    artist playlist is built from songs they really sang (costs 200 quota units: two searches)."""
    need_packages()
    creds = load_creds()
    if not creds:
        sys.exit("not signed in: run the auth command first (see SKILL.md)")
    yt = service(creds)
    chans = yt.search().list(part="snippet", q=f"{a.artist} - Topic", type="channel", maxResults=10).execute()
    want = norm(a.artist)
    topic = next((c for c in chans.get("items", []) if c["snippet"]["title"].endswith(" - Topic")
                  and norm(c["snippet"]["title"][:-8]) == want), None)
    if not topic:
        names = [c["snippet"]["title"] for c in chans.get("items", [])]
        sys.exit(json.dumps({"ok": False, "error": "no Topic channel for this artist name", "channels_found": names}))
    vids = yt.search().list(part="snippet", channelId=topic["snippet"]["channelId"], type="video",
                            order="viewCount", maxResults=50).execute().get("items", [])
    print(json.dumps({"ok": True, "channel": topic["snippet"]["title"], "channel_id": topic["snippet"]["channelId"],
                      "tracks": [{"video_id": v["id"]["videoId"], "title": html.unescape(v["snippet"]["title"])}
                                 for v in vids]}, indent=1, ensure_ascii=False))


def cmd_remove(a):
    """Remove videos (badly matched songs) from a playlist: every item whose video id is listed."""
    need_packages()
    creds = load_creds()
    if not creds:
        sys.exit("not signed in: run the auth command first (see SKILL.md)")
    yt = service(creds)
    ids, removed, tok = set(a.video_ids.split(",")), [], None
    while True:
        r = yt.playlistItems().list(part="id,contentDetails", playlistId=a.playlist_id, maxResults=50,
                                    pageToken=tok).execute()
        for it in r.get("items", []):
            if it["contentDetails"]["videoId"] in ids:
                yt.playlistItems().delete(id=it["id"]).execute()
                removed.append(it["contentDetails"]["videoId"])
        tok = r.get("nextPageToken")
        if not tok:
            break
    print(json.dumps({"removed": removed, "not_found": sorted(ids - set(removed))}))


def insert_item(yt, playlist_id, video_id, tries=4):
    """Add one video. YouTube often answers 409 SERVICE_UNAVAILABLE (or a 5xx) right after a playlist is created
    or under load: wait and retry a few times before giving up."""
    import time
    from googleapiclient.errors import HttpError
    for i in range(tries):
        try:
            return yt.playlistItems().insert(part="snippet", body={"snippet": {
                "playlistId": playlist_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}}}).execute()
        except HttpError as e:
            status = getattr(e.resp, "status", 0)
            if i == tries - 1 or quota_hit(e) or not (status == 409 or status >= 500):
                raise
            time.sleep(2 * (i + 1))


def quota_hit(e):
    return "quotaExceeded" in str(e) or "dailyLimitExceeded" in str(e)


def cmd_create(a):
    need_packages()
    from googleapiclient.errors import HttpError
    spec = json.load(open(a.spec, encoding="utf-8"))
    count = a.count or spec.get("count") or MAX_COUNT
    if not MIN_COUNT <= count <= MAX_COUNT:
        sys.exit(f"count must be {MIN_COUNT}-{MAX_COUNT}, got {count}")
    privacy = spec.get("privacy", "private")
    if privacy not in ("private", "unlisted", "public"):
        sys.exit("privacy must be private, unlisted or public")
    creds = load_creds()
    if not creds:
        sys.exit("not signed in: run the auth command first (see SKILL.md)")
    yt = service(creds)
    report = {"genre": spec.get("genre"), "title": spec["title"], "privacy": privacy, "target": count,
              "playlist_id": a.playlist_id, "added": [], "skipped": [], "stopped": None}
    out = os.path.splitext(a.spec)[0] + ".report.json"

    def save():
        if report["playlist_id"]:
            report["url"] = f"https://www.youtube.com/playlist?list={report['playlist_id']}"
        with open(out, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

    have = set()
    try:
        if a.playlist_id:   # resuming: don't add what is already there
            tok = None
            while True:
                r = yt.playlistItems().list(part="contentDetails", playlistId=a.playlist_id, maxResults=50,
                                            pageToken=tok).execute()
                have |= {i["contentDetails"]["videoId"] for i in r.get("items", [])}
                tok = r.get("nextPageToken")
                if not tok:
                    break
            # Songs this playlist already got in an earlier run stay as they are and are not searched again
            # (a new search can return another upload of the same song and add it twice).
            prior = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {}
            if prior.get("playlist_id") == a.playlist_id:
                report["added"] = [x for x in prior.get("added", []) if x["video_id"] in have]
        done = {(norm(x["artist"]), norm(x["title"])) for x in report["added"]}
        for song in spec["songs"]:
            if len(have) >= count:
                break
            if (norm(song["artist"]), norm(song["title"])) in done:
                continue
            if song.get("video_id"):   # already known (e.g. from artist-tracks): no search needed
                m = {"video_id": song["video_id"], "video_title": song["title"], "channel": song.get("channel", ""),
                     "score": None}
            else:
                m = resolve(yt, song["artist"], song["title"], song.get("film"))
            if not m:
                report["skipped"].append({**song, "reason": "no confident match"})
                continue
            if m["video_id"] in have:
                report["skipped"].append({**song, "reason": "duplicate video"})
                continue
            if not report["playlist_id"]:
                pl = yt.playlists().insert(part="snippet,status", body={
                    "snippet": {"title": spec["title"][:150], "description": spec.get("description", "")[:5000]},
                    "status": {"privacyStatus": privacy}}).execute()
                report["playlist_id"] = pl["id"]
            insert_item(yt, report["playlist_id"], m["video_id"])
            have.add(m["video_id"])
            report["added"].append({**song, **m})
    except HttpError as e:
        report["stopped"] = "quota exceeded (resets at midnight Pacific time)" if quota_hit(e) else f"API error: {e}"
    report["total_in_playlist"] = len(have)
    save()
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if report["stopped"]:
        sys.exit(3)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("auth-check")
    at = sub.add_parser("artist-tracks")
    at.add_argument("--artist", required=True)
    rm = sub.add_parser("remove")
    rm.add_argument("--playlist-id", required=True)
    rm.add_argument("--video-ids", required=True, help="comma-separated video ids to take out of the playlist")
    au = sub.add_parser("auth")
    au.add_argument("--wait", type=int, default=600, help="seconds to wait for Google's redirect (default 600)")
    af = sub.add_parser("auth-finish")
    af.add_argument("--url", required=True, help="the localhost address the browser ended on after approving")
    c = sub.add_parser("create")
    c.add_argument("--spec", required=True)
    c.add_argument("--count", type=int)
    c.add_argument("--playlist-id")
    a = p.parse_args()
    {"auth-check": cmd_auth_check, "auth": cmd_auth, "auth-finish": cmd_auth_finish,
     "create": cmd_create, "remove": cmd_remove,
     "artist-tracks": cmd_artist_tracks}[a.cmd](a)


if __name__ == "__main__":
    main()
