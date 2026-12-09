# personal-ops

Bibhu's personal automation workspace for Claude Code, run on WSL (Ubuntu 22.04, CPU only). Work happens through
the project skills in `.claude/skills/`; run every command from this folder (the project root).

## Skills

| Skill | What it does | Status |
|---|---|---|
| `infernetes-video` | Infernetes explainer videos: main video, Shorts, thumbnails, docs; Kokoro `hm_omega` for previews only; every delivered video in Bibhu's cloned voice (Chatterbox) | **LOCKED** (see below) |
| `job-autopilot` | Finds matching jobs, lists them in `outputs/job-autopilot/applications/Shortlist.md` for approval, tailors resumes from `contexts/resumes/` and applies to the approved ones | Editable |
| `youtube-playlist` | Creates a 10–20 song playlist for a genre in Bibhu's YouTube account via the YouTube Data API (OAuth client + token in `contexts/youtube/`, git-ignored) | Editable |
| `story-film` | Turns a brief storyline into a photoreal short film with six sub-agents (`.claude/agents/film-*.md`: scriptwriter, character designer, story reviewer, screenwriter, screenplay reviewer, director); **$0 only**: free Hugging Face ZeroGPU Spaces (`HF_TOKEN`), no paid APIs, GPU time hard-capped below the free quota (enforced in `film.py`); edit with ffmpeg; user approves before shooting | Editable |
| `story-animation` | Copy of `story-film` for high-quality 3D animated films (big-studio feature look, original characters only); agents `.claude/agents/anim-*.md`; same **$0 only** guardrail, GPU quota ledger shared with story-film (`outputs/.zerogpu_ledger.jsonl`) | Editable |
| `dummy` | Minimal example skill | Editable |

## Locked skills

Locked skills are approved as they are. **Do not edit, refactor, reformat or "improve" any file in a locked skill**,
even when a change looks useful or another task seems to need it. Use it as it is. If a change is genuinely needed,
explain it and wait until Bibhu says "unlock <skill>". Then make only the agreed change, lock it again, and update
this table.

| Skill | Locked on | Unlock with |
|---|---|---|
| `.claude/skills/infernetes-video/` | 2026-12-08 (re-locked after the change making Bibhu's cloned voice the default final render; earlier: Problem Statement opening + Sources ending) | "unlock the skill" / "unlock the infernetes skill" |

- Locking means: the skill's files are read-only on disk and its SKILL.md opens with a LOCKED notice.
  - Lock: `find .claude/skills/<skill> -type f -not -path '*/assets/emoji/*' -exec chmod a-w {} +`
  - Unlock: `chmod -R u+w .claude/skills/<skill>`
- Not part of the lock: generated output (`outputs/inferenetes-videos/<topic>/`, including each topic's `src/`),
  the downloaded `assets/emoji/`, and `claude.sh`.
- To lock another skill, Bibhu says "lock <skill>": add a row here, add the notice to its SKILL.md, set it read-only.

## Outputs

Skills write only under `outputs/`: `outputs/inferenetes-videos/<topic>/`, `outputs/job-autopilot/` (including
the job-autopilot profile `job-autopilot.yaml`), `outputs/youtube-playlist/`, `outputs/story-film/` and `outputs/story-animation/`. Nothing generated goes anywhere else in the project.

## Setup and dependencies

- `./claude.sh` installs everything at project scope: apt packages, the shared `.venv` at the project root, skill
  assets, the Chatterbox voice env in `contexts/voice/.venv`, and Claude Code plugins (`--scope project`).
- Python: ONE shared environment, `.venv` at the project root, and ONE package list, `pyproject.toml`
  (`[project].dependencies`, grouped by the skill that needs each package). The cloned voice (Chatterbox + PyTorch)
  is the only exception: its own env in `contexts/voice/.venv`.
- Any new plugin or system package goes into `claude.sh` with a comment naming the skill; a new Python package goes
  into `pyproject.toml` under that skill's comment. Then ask Bibhu to run `./claude.sh`. Don't install things ad hoc
  or at user scope. (`.claude/skills/infernetes-video/requirements.txt` is a leftover inside the locked skill:
  `claude.sh` no longer reads it; `pyproject.toml` is what counts.)

## Personal data (never commit)

- Git-ignored, keep it that way: `contexts/voice/*.wav` (voice reference), `contexts/resumes/`, `contexts/youtube/`
  (YouTube OAuth client and token), `contexts/profile/` (presenter intro + photo, used by `infernetes-video`; removed
  from the repo 2026-12-05), `outputs/youtube-playlist/`,
  `outputs/job-autopilot/` (profile, tracker, shortlist, tailored resumes), `outputs/story-film/`, `outputs/story-animation/`, `.env`
  (holds `HF_TOKEN`).
- The repo `mishrabp/personal-ops` is **public** on GitHub (Bibhu, 2026-12-05): anything committed is visible to everyone. Ask before pushing it anywhere else.
- Don't read `.env` unless a task needs a value from it.
