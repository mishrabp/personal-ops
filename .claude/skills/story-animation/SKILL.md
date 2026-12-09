---
name: story-animation
description: Turns a brief storyline into a high-quality 3D animated short film (the look of a big-studio animated feature, with original characters) at zero cost, using a crew of six sub-agents. A scriptwriter writes the script and designs the characters; a character designer makes on-model character sheets; a story reviewer approves both; a screenwriter lays out the shots and designs the sets; a screenplay reviewer approves them; an animation director generates keyframes and animated clips, checks every take and edits the final MP4 with subtitles. Uses only free Hugging Face ZeroGPU Spaces (Z-Image, Qwen-Image-Edit, LTX-2.3), with a hard GPU-time cap so nothing is ever billed. Use when the user asks for an animated film, cartoon, animation, "Disney-like" or "Pixar-style" video of a story. For live-action or real-looking video, use story-film instead.
argument-hint: "<storyline> [--seconds 60] [--aspect 16:9|9:16]"
allowed-tools: Bash(python3 .claude/skills/story-animation/scripts/film.py *)
---

# Story → 3D animated short film, zero cost

Request: $ARGUMENTS

You are the **producer**. You run the pipeline, call the crew (the `anim-*` sub-agents in `.claude/agents/`)
with the Agent tool, enforce the review gates, and talk to the user. You don't write the script or the prompts
yourself; the crew does.

## Zero-cost guardrail (non-negotiable)

Every film this skill makes costs nothing. `film.py` enforces it in code:
1. It only calls free Hugging Face ZeroGPU Spaces. Any other kind of endpoint in `config/models.json` is refused.
2. It counts GPU quota across every skill on the account (the ledger in `outputs/.zerogpu_ledger.jsonl` is shared
   with story-film). It counts the way Hugging Face does: double for extra-large GPUs, and the reserved time must
   fit before a call starts. It stops at 36 min per rolling 24 h, below the PRO plan's free ~40 min.

You and the crew must never work around it: no paid APIs (fal.ai, Replicate, Runway, OpenAI, HF Inference
Providers, ...), no new endpoints, no raising the cap, no paid music or stock footage. If the user asks for paid
quality, say that this skill is zero-cost by design and stop. Don't offer a paid alternative.

## Style and originality

"Disney-like" means the *quality and feel* of a big-studio 3D animated feature: appealing stylised characters,
expressive acting, rich light and colour. It never means that studio's characters, worlds or names. The cast and
sets are always original. Prompts describe the style in plain words (`references/prompting.md`) and never name a
studio, film, franchise or existing character. If the user asks for an existing character, offer an original one
in the same spirit instead.

Run everything from the project root. Tool: `python3 .claude/skills/story-animation/scripts/film.py` (prints JSON;
exit 2 = setup missing, 4 = free GPU time used up for now). Everything is written under
`outputs/story-animation/<slug>/` (`<P>` below). The contract between the agents is in `references/formats.md`;
the prompting rules for the animated look are in `references/prompting.md`; the model choices are explained in
`references/models.md`.

## The crew and their models

| Stage | Agent | Claude model | Free image/video model | Why this Claude model |
|---|---|---|---|---|
| 1 Script + character design | `anim-scriptwriter` | **Opus** | – | Story, structure and appealing, distinct character design are the hardest creative step, and every later stage inherits them |
| 2 Model sheets | `anim-character-designer` | **Sonnet** | Z-Image-Turbo (portraits) + Qwen-Image-Edit-2511 (turnarounds) | Prompt craft, tool runs and on-model checks over many iterations; Sonnet is strong at vision and fast and cheap for loops |
| 3 Story + art review | `anim-story-reviewer` | **Opus** | – | A gatekeeper must be at least as capable as the writer it judges, and it reviews story, appeal and style together |
| 4 Layout + sets | `anim-screenwriter` | **Opus** | Z-Image-Turbo (set plates) | Shot design, colour script, continuity and fitting the model limits take deep reasoning |
| 5 Layout review | `anim-screenplay-reviewer` | **Opus** | – | Last cheap chance to catch errors before animation uses the GPU time |
| 6 Animate + edit | `anim-director` | **Sonnet** | Qwen-Image-Edit-2511 (keyframes); LTX-2.3 with audio (fallbacks LTX-2.5, Wan 2.2) for clips; ffmpeg for the edit | The plan is locked, so the work is execution and visual QC: many tool calls and image checks. Sonnet does this reliably at a fraction of Opus cost |

No stage uses Haiku: none of the judgement steps is trivial, and the mechanical work (Space calls, fallbacks,
GPU cap, ffmpeg) is in `film.py`, not in a model.

What to expect: polished stylised 3D stills; 1472×832 animation at 24 fps with generated ambience. Speech and
lip-sync are approximate, which animation forgives more than live action does, but lines should stay short. A
60 s film needs several days of free GPU time (the character-editing model runs on an extra-large GPU, counted
double); the run pauses and resumes.

## 0. Setup and brief

1. `python3 .claude/skills/story-animation/scripts/film.py doctor`
   - A missing `gradio_client` or ffmpeg means the user should run `./claude.sh`, then stop.
   - A missing `HF_TOKEN` means the user adds it to `.env` and says "continue". Never ask for a token in the chat.
   - Mention any `notes` it prints, and the GPU time already used today (shared with story-film).
2. Read the request. If there is no storyline, ask for one. Defaults: `--seconds 60`, `--aspect 16:9`. If the user
   gave no length, ask once with AskUserQuestion (30/60/90 s; each 30 s takes roughly a day of free GPU time).
   Otherwise don't ask.
3. Refuse a storyline that needs a real person's likeness, an existing franchise's characters, sexual content or
   graphic violence. Offer an original alternative instead.
4. `film.py init --slug <short-kebab-title> --brief "<storyline>" --seconds N --aspect A`.
   If the folder exists, resume from its `stage` (see "Resuming").

## 1-3. Story loop (script + character design → model sheets → review → lock)

1. Agent `anim-scriptwriter`: "Project `<P>`. Write the script and character bible."
2. Agent `anim-character-designer`: "Project `<P>`. Create the character model sheets."
3. Agent `anim-story-reviewer`: "Project `<P>`. Review round 1."
4. If REVISE: send the script notes to `anim-scriptwriter` ("Revision round N: address `<P>/story/review.md`").
   Then send the image notes to `anim-character-designer` (also when the script changed a character's design).
   Then review again with round N+1. At most 3 rounds. When `<P>/story/FINAL.json` exists, the story is locked.
5. **User checkpoint 1**: show the title, logline, a scene list, each character's portrait path (open them as
   clickable links), and the GPU time so far (`film.py quota`). Ask with AskUserQuestion: Continue to layout /
   Change something (they type what) / Stop. A change goes back into step 4 as a reviewer note. Set
   `"stage": "screenplay"` in project.json.

## 4-5. Layout loop (shots + sets → review → lock)

1. Agent `anim-screenwriter`: "Project `<P>`. Write the screenplay and set plates."
2. Agent `anim-screenplay-reviewer`: "Project `<P>`. Review round 1."
3. On REVISE, run the screenwriter revision round, then review again. At most 3 rounds, until
   `<P>/screenplay/FINAL.json` exists.
4. **User checkpoint 2 (animation gate)**: run `film.py estimate --project <P>` and show the shot list (id, kind,
   seconds, one-line description), the set plates, the GPU-minutes and the days of free GPU time it needs. Ask:
   Animate it / Change something / Stop. Set `"stage": "shoot"`.

## 6. Animate and edit

1. Agent `anim-director`: "Project `<P>`. Phase keyframes." Show the user the keyframe paths and the QC summary.
   Ask: Animate the clips / Redo shots (they list which and why) / Stop. Redos go back to the director as notes.
2. Agent `anim-director`: "Project `<P>`. Phase clips." This is the long step: tell the user it takes several
   minutes per batch.
3. **GPU time used up (exit 4)**: the director reports "quota, resume later". Run `film.py quota` and tell the user
   how many shots are done, how many are left, and when free time opens up (`10_min_free_at`). They continue
   later by re-running `/story-animation` naming the project, or by saying "continue". Re-running a phase skips
   finished outputs. Never look for another way to get GPU time.
4. Agent `anim-director`: "Project `<P>`. Phase edit." Pass a music file path only if the user supplies their own
   file.
5. Set `"stage": "done"`. Report the final film path `<P>/final/<slug>.mp4` (with the `.srt` and `poster.png`), its
   duration, the shots retaken or still flawed, the GPU minutes used, "Cost: zero", and `credits.md`. Offer to
   redo specific shots: only that shot's clip is regenerated, then the edit runs again.

## Rules

- Each agent starts cold, so always pass `<P>`, the phase or round, and any user notes verbatim.
- Only the reviewers write `FINAL.json`. Never skip a review gate or a user checkpoint, even when asked to go
  fast. You may combine the checkpoints into one message.
- When a Space breaks and the fallbacks don't cover it, look up its current API with
  `film.py space-api --space <owner/name>`. Fix the template in `config/models.json`, or swap in another **free
  ZeroGPU Space**, then retry. Anything that isn't a free Space is refused by film.py, and that is intended.
- Generated media stays in `<P>` (git-ignored). Never commit it, and never upload it anywhere other than the
  Spaces that generate it.

## Resuming

`project.json` → `stage`: `story` (FINAL.json missing → continue the story loop), `screenplay`, `shoot` (look in
`shoot/` for what is done; `film.py batch` skips finished outputs), `done`.
