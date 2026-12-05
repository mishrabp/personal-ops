---
name: youtube-playlist
description: Creates a YouTube playlist of 10-20 songs for a given music genre (optionally a mood, era, region or count) in the user's own YouTube account, through the official YouTube Data API. Picks well-known songs from varied artists, finds the official video or audio for each, and adds them to a new private playlist. Use when the user asks for a playlist of a genre, e.g. "/youtube-playlist 90s hip hop" or "make me a lo-fi playlist on YouTube".
argument-hint: "<genre> [count 10-20] [mood/era/notes] [unlisted|public]"
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/yt_playlist.py" *)
---

# YouTube playlist from a genre

Request: $ARGUMENTS

Run every command from the project root. Script: `python3 "${CLAUDE_SKILL_DIR}/scripts/yt_playlist.py"`
(it switches itself to the project's `.venv`). Everything this skill writes goes under `outputs/youtube-playlist/`;
credentials live in `contexts/youtube/` (git-ignored). Never print or copy the contents of `client_secret.json`
or `token.json`.

## 1. Read the request

- **Genre** (required). If none was given, ask for it with AskUserQuestion (offer 3-4 common genres) and stop
  until answered.
- **Count**: a number from 10 to 20; default 15. Outside that range, use the nearest limit and say so.
- **Privacy**: `private` unless the user says unlisted or public.
- Optional qualifiers to honour: mood (chill, workout), era (80s, 2010s), region or language (Bollywood, K-pop,
  Latin), "no explicit", "lesser-known", specific artists to include or avoid.

## 2. Check access (setup once)

`python3 "${CLAUDE_SKILL_DIR}/scripts/yt_playlist.py" auth-check`

- `missing packages`: tell the user to run `./claude.sh` from the project root, then stop.
- `"missing": "client_secret"`: walk the user through `references/setup.md` section 1 (Google Cloud OAuth client,
  saved as `contexts/youtube/client_secret.json`), then ask with AskUserQuestion: `Saved the file, continue` /
  `Later`. Re-run auth-check.
- `"missing": "token"` (first run, or the 7-day testing sign-in expired): run
  `python3 "${CLAUDE_SKILL_DIR}/scripts/yt_playlist.py" auth` **in the background**, read its output for the
  `OPEN THIS URL` line, and give the user that URL **in your reply text, in a code block** (it can't be copied
  from an AskUserQuestion dialog) with the notes from `references/setup.md` section 2, then end the turn and wait.
  The command waits up to 10 minutes for Google's redirect and ends with `"ok": true`; then re-run auth-check.
  If it ends with "no redirect received" (WSL didn't forward localhost), ask the user to copy the full address the
  browser ended on (`http://localhost:8765/?state=...&code=...`) and run
  `python3 "${CLAUDE_SKILL_DIR}/scripts/yt_playlist.py" auth-finish --url '<address>'`. Never choose the account
  or approve the consent screen yourself.
- `"missing": "channel"`: the account has no YouTube channel; ask the user to create one at youtube.com, then retry.
- `"ok": true`: note the channel name and continue.

## 3. Pick the songs

Choose the songs yourself, as a knowledgeable music curator:

- Real, released songs only: well-known tracks that clearly belong to the genre and qualifiers. Never invent a
  song or attribute it to the wrong artist; if unsure of a title, choose another song.
- Variety: at most 2 songs per artist, a spread of years within the asked era, and a good listening order (open
  strong, vary the tempo, end memorably).
- List **count + 5** songs in order of preference: the extras replace songs that can't be matched on YouTube.
- Film or soundtrack songs (Bollywood, Tollywood, anime, musicals): add `"film": "<film name>"` to each song;
  label channels such as T-Series name the film, not the singer, so it is needed for a confident match.
- **Artist playlist** (the request names a singer or band, not a genre): the per-artist limit doesn't apply.
  First run `python3 "${CLAUDE_SKILL_DIR}/scripts/yt_playlist.py" artist-tracks --artist "<name>"` (200 quota
  units; spell the name as YouTube does), which lists the songs on the artist's official "<artist> - Topic"
  channel, most viewed first. Pick from that list and give each song its `"video_id"` and
  `"channel": "<artist> - Topic"` (added without a search). Add the artist's well-known songs missing from the
  list only when you are sure they sang them, as normal searched entries with `film`. Mix languages as the
  artist's catalogue does unless the user asked for one.
- Title: e.g. `<Genre>: <short flavour>` (max 150 chars). Description: one or two lines on the selection, plus
  "Curated with Claude".

Write the spec to `outputs/youtube-playlist/<YYYY-MM-DD>_<genre-slug>.json`:

```json
{"genre": "90s hip hop", "title": "90s Hip Hop: Golden Era Essentials", "description": "...",
 "privacy": "private", "count": 15,
 "songs": [{"artist": "Nas", "title": "N.Y. State of Mind"}, {"artist": "...", "title": "..."}]}
```

## 4. Create the playlist

`python3 "${CLAUDE_SKILL_DIR}/scripts/yt_playlist.py" create --spec outputs/youtube-playlist/<file>.json`

It searches each song (Music category, prefers the artist's "- Topic"/VEVO/official uploads and skips covers,
karaoke, remixes, sped-up versions etc. unless asked for), creates the playlist when the first match is found,
adds songs until `count` is reached, and writes `<file>.report.json`.

- Exit 0: done.
- Fewer than `count` added and no error (too many misses): add 5 more songs to the spec's list and re-run with
  `--playlist-id <id from the report>` (it skips songs already in the playlist).
- Exit 3, `quota exceeded`: tell the user how many were added and that the quota resets at midnight Pacific; the
  same command with `--playlist-id` finishes it later. Other API errors: show the message and stop.

## 5. Report

Give the playlist link (`https://www.youtube.com/playlist?list=<id>`), its privacy, and a numbered list:
artist – song, with the matched video title or channel when it differs noticeably from the song (so the user can
spot a wrong match). Mention songs skipped and why. One line on quota used (about 100 per search + 50 per song
added + 50 for the playlist).
