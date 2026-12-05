# One-time setup: YouTube Data API access

The skill creates playlists through the official YouTube Data API v3, signed in as the user. It needs a free
Google Cloud OAuth client (done once, about 5 minutes) and one sign-in.

## 1. Google Cloud OAuth client (the user does this)

1. Open https://console.cloud.google.com/ and create a project (any name, e.g. `personal-ops`).
2. **APIs & Services → Library**: search "YouTube Data API v3" → **Enable**.
3. **APIs & Services → OAuth consent screen** (Google Auth Platform):
   - User type **External**, app name e.g. `personal-ops playlists`, your email as support and developer contact.
   - **Audience → Test users**: add the Google account that owns the YouTube channel.
   - Leave it in **Testing** (no verification needed for your own account).
4. **Clients → Create client** (APIs & Services → Credentials → Create credentials → OAuth client ID):
   type **Desktop app** → Create → **Download JSON**.
5. Save the file as `contexts/youtube/client_secret.json` in the project (folder is git-ignored). From Windows:
   `\\wsl.localhost\Ubuntu-22.04\home\azure\personal-ops\contexts\youtube\` (create the `youtube` folder).

## 2. Sign in (once)

Claude runs `python3 "<skill>/scripts/yt_playlist.py" auth` in the background. It prints a Google URL:

- Open it in your browser, choose the account that owns the YouTube channel, and approve.
- "Google hasn't verified this app" is expected for a testing app you made yourself: **Continue**.
- Google then redirects to `http://localhost:8765/...`, which WSL forwards to the script; the page says
  "Signed in". The token is saved to `contexts/youtube/token.json` (git-ignored, readable only by you).

In Testing mode Google expires the sign-in after 7 days; the skill then asks you to sign in again
(step 2 only). Publishing the app (OAuth consent screen → Publish app) removes that limit.

## Notes

- Scope: `https://www.googleapis.com/auth/youtube` (manage your YouTube account). Revoke any time at
  https://myaccount.google.com/permissions.
- Free quota: 10,000 units/day per project. Search 100, create playlist 50, add a song 50: a 20-song playlist is
  about 3,050 units, so about 3 playlists a day. The quota resets at midnight Pacific time.
- The account needs a YouTube channel (youtube.com → Create a channel) before playlists can be made.
