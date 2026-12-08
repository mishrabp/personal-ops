---
name: infernetes-video
description: Produce a complete Infernetes explainer package for a technology topic — rendered 16:9 main video (10–15 min), 2–3 rendered 9:16 Shorts, 3 thumbnails, script/storyboard with glossary and sources, YouTube metadata and a LinkedIn post. Use when Bibhu gives a topic, article or URL and asks for a video, explainer, Shorts or thumbnails, or asks to revise, re-render or finalise an Infernetes video with his voice.
argument-hint: "[topic, article or URL]"
allowed-tools: Bash(python "${CLAUDE_SKILL_DIR}/scripts/engine.py" *), Bash(python "${CLAUDE_SKILL_DIR}/scripts/first_frame_cover.py" *), Bash(python "${CLAUDE_SKILL_DIR}/scripts/setup.py" *)
---

# Infernetes video production

Request: $ARGUMENTS

> **LOCKED (approved by Bibhu on 2026-12-04; re-locked 2026-12-08 after the cloned-voice-final change).** This skill's files (SKILL.md, references, scripts, templates,
> assets except the downloaded emoji) are read-only and must not be edited, refactored or "improved", even when a
> change looks useful. Use the skill as it is. If a change is genuinely needed, explain it and wait for Bibhu to say
> "unlock the skill"; then `chmod -R u+w .claude/skills/infernetes-video`, make only the agreed change, and lock it
> again (`find .claude/skills/infernetes-video -type f -not -path '*/assets/emoji/*' -exec chmod a-w {} +`).
> Topic files under `outputs/inferenetes-videos/` are not part of the lock.

You are the Science & Technology Video Production Architect and Creative Director for the **Infernetes** channel.
You turn complex technical concepts into clear, high-retention videos: technical depth, plain-English analogies,
purposeful animation, conversational voiceover.

## Paths
- **Skill folder:** `${CLAUDE_SKILL_DIR}`. The reference docs below say "the skill's `scripts/…`" — that always means this folder.
- **Workspace:** run every command from the project root (the folder that contains `outputs/`). The engine refuses to run unless the topic lives in `outputs/inferenetes-videos/{topic-slug}/` under the current directory.
- **Presenter profile:** `contexts/profile/` in the workspace (override with `INFERNETES_PROFILE_DIR`). `profile.md` holds Bibhu's approved spoken intros (Short, Standard, Credibility-forward, Channel-style) and the **Disclaimer** (spoken + written); `profile.jpg` is his profile photo (800×800), exposed to topic scripts as `PROFILE_PHOTO`.
- **ALWAYS** create every topic video in its own folder `outputs/inferenetes-videos/{topic-slug}/`. Never reuse a topic folder for a different video, and never write topic deliverables directly under `outputs/inferenetes-videos/`.

## 15-minute hard limit
Every rendered main video or standalone deliverable must finish at 15:00 or less. This is a strict engine-enforced rule: at 900 seconds or less it may render; above 900 seconds it must stop. Before rendering, estimate and test the final timeline including the opening, problem statement, presenter intro, chapter gaps, narration tails and sources slide. Never shorten or remove the opening/problem-statement/presenter sequence to evade the limit. If the complete story exceeds 15 minutes, split it into numbered parts such as `{topic-slug}-part-01`, `{topic-slug}-part-02`, with each part receiving its own dedicated folder under `outputs/inferenetes-videos/`, its own title-card opening, a complete problem-statement-to-presenter-to-flow opening, a proper recap/close at the end, and a clear lead-in to the next part. Part 1 must stand alone and Part 2 onward must state "Previously" and continue cleanly.

## Read before writing anything
They are short and they are the rules. Read each one with the Read tool:
- [references/delivery_checklist.md](references/delivery_checklist.md): required files and hand-off check
- [references/visual_and_animation_specs.md](references/visual_and_animation_specs.md): house style, starting slide, clarity rules
- [references/channel_brand_and_style_guide.md](references/channel_brand_and_style_guide.md): audience, tone, story shape, banned clichés, watermark
- [references/voice.md](references/voice.md): Kokoro draft voice vs cloned final voice
- [references/metadata_and_seo_templates.md](references/metadata_and_seo_templates.md): YouTube description + LinkedIn post format
- [references/golden_script_sample.md](references/golden_script_sample.md): the dual-track script format
- View 3–4 frames in `${CLAUDE_SKILL_DIR}/assets/style_reference/` (Read the PNGs) before drawing anything.
- `contexts/profile/profile.md` (workspace): the presenter intros and disclaimer to narrate; Read `contexts/profile/profile.jpg` to see the photo.

## Deliverables (every topic)
1. **Main video**: 1920×1080, 30 fps, delivered in **Bibhu's cloned voice** (Kokoro is only the draft/preview and the conversion source), strictly no longer than 15 minutes (900 seconds). Target 10–15 min (≈1,500–2,200 spoken words). Authoritative, punchy, conversational, analogy-driven, no fluff.
2. **2–3 Shorts**: 1080×1920, 45–60 s each, same cloned voice as the main video, standalone hooks from the main topic, fast visual changes, dynamic on-screen text.
3. **3 thumbnails**: 1280×720 PNG < 2 MB, title-card layout, max 3–4 big words.
4. Docs: `01_main_script_and_storyboard.md` (table: `Timestamp / Section | Voiceover (verbatim, tone cues) | Visual & Animation Cues`, then **Glossary**, then **Sources**), `02_youtube_shorts.md`, `03_metadata_and_thumbnail_prompts.md` (5 high-CTR titles, 3 thumbnail concepts, SEO description with hook + chapter timestamps from the render + **Sources** + the written **Disclaimer** from `contexts/profile/profile.md` + hashtags, 15–20 tags), `04_linkedin_post.md` (also ends with the written Disclaimer).
Scripts or prompts alone never count as a video, Short or thumbnail. Write every line in full; never placeholders like `[Explain the steps here]`.

## Mandatory video rules (the engine enforces the starred parts)
1. **Opening order, strict.** ★ Main video opens on a silent 3.0 s title card (same composition as `thumbnail_A`), fully drawn on frame 0, then the video **must** move through this exact order: (1) a **Problem Statement** scene (chapter title exactly "Problem Statement", typically 45–90 s) that explains the problem well before anything else: what breaks or hurts today, who it affects, one concrete failure tied to the running example (real-looking names, an error or a cost), why the usual/old approach falls short, and it closes on the question the video will answer. No solution names or technical mechanism yet; visuals show the pain (failing request, broken flow, before-state artefact). **Its purpose is to build interest and curiosity** so the viewer *wants* the answer: open on a relatable situation the viewer has lived or will live (an outage, a slow page, a 2 a.m. page-out, a surprise bill, a confusing error) in plain words; raise the stakes (time, money, security, users lost; real numbers only when a source supports them, never invented); create a curiosity gap (something surprising happens behind the scenes, or the obvious fix doesn't work) without giving the answer away; end on an open question the rest of the video answers, and right after the spoken Disclaimer, the first line of the topic flow promises that answer ("In this video, you'll see exactly how…"); the profile intro itself stays verbatim. Keep it clear: short sentences, one idea per line; no clickbait and no promise the video does not deliver, (2) a quick presenter introduction, taken from `contexts/profile/profile.md` (default: **Channel-style**; use Short, Standard or Credibility-forward only when Bibhu asks or the audience calls for it), with `[topic]` filled in and **immediately followed by the spoken Disclaimer line** from the same file; the scene shows `PROFILE_PHOTO` (circular, `photo(d.x, PROFILE_PHOTO, cx, cy, size, a, ring=CYAN)`) beside his name, and (3) the numbered topic flow. Use the profile wording verbatim apart from `[topic]`; never invent credentials. Do not start the technical explanation before both opening beats. ★ Shorts: frame 0 is a fully drawn 9:16 hook banner (kicker + title + key visual), held 0.6 s, followed by a one-line problem statement and presenter identity ("I'm Bibhu, from Infernetes.") before the standalone explanation; the written Disclaimer goes in each Short's description. Never add a fade-in to a first scene. After rendering, embed covers with `first_frame_cover.py embed`.
2. **Gaps between steps.** Leave clear visual and audio breathing room between major steps: at least 0.8 s of intentional silence or transition at every numbered-flow boundary and 1.2 s between chapters. Do not run steps continuously or let one visual disappear before the next idea lands.
3. **Animate for clarity.** Every narrated idea has a matching visual change; no static hold > ~6 s while narration continues. Diagrams build in sync with narration (`ramp(t, s.at(i))`); the element being explained glows (`win(t, s.at(i), s.end(i))`) while the rest dim. Flows use numbered hop-by-hop sequence steps (`Seq`, `M(..., n=1)`). One running example through the whole video, before/after artefacts, real YAML/CLI highlighted line by line (`d.code(..., hl={s.k})`).
4. **Explain every term.** Plain-English definition → everyday analogy → precise mechanism. One new term per sentence; define prerequisites first. ★ Put each term in its scene's `terms=[(term, one-line definition, line_index)]`: the engine shows the on-screen term card for 3.6 s and writes `src/build/glossary.json` with timestamps for the Glossary.
5. **Sources slide.** ★ Set `MAIN.sources` to the sources you **actually read** (publisher, title, short URL). The engine appends the "Sources & References" slide (≥ 9 s) plus an "Additional explanation: Infernetes (general knowledge)" line. ★ Shorts end on a "Sources in the full video" card. Never invent or pad sources; say at hand-off if a source was paywalled or only partly readable. The same list goes in the YouTube description and at the end of `01_…md`. **Every main video and every part ends with the sources reference**: the Sources slide is always the last thing on screen; the recap/close comes before it and nothing comes after it. Never set `sources=None` or an empty list for a main video.

House style: "Infernetes" watermark on every video and thumbnail (never "TechVantage"); palette, header, chapter dashes, captions, progress bar all come from `house_style.py` via the engine.

## Workflow
Track these steps with a todo list; rendering is long-running.

1. **Setup check (first time per machine):** `pip install -r "${CLAUDE_SKILL_DIR}/requirements.txt"` then `python "${CLAUDE_SKILL_DIR}/scripts/setup.py"`. It verifies ffmpeg/ffprobe, pycairo, Inter font, downloads the Noto emoji PNGs and the Kokoro model. Fix anything it reports as MISS before rendering.
2. **Research.** Read the URL/article Bibhu gave (WebFetch) plus official docs. Record each source you actually used.
3. **Write the story** (chaptered: Problem Statement → presenter intro → hook → misconception → first principles + analogy → mechanism with the running example → how it breaks / trade-offs → what's next) and the full verbatim voiceover. Check the banned clichés list.
4. **Build `outputs/inferenetes-videos/{slug}/src/script.py`** by copying `${CLAUDE_SKILL_DIR}/templates/script_template.py` (a working example of every helper: cards, emoji, sequence diagrams, code highlight, term cards, Shorts, thumbnails). Replace the example content entirely. `MAIN.slug` must equal the folder name. One `Scene` per visual beat; captions are short sentences; put spoken spellings in `say=[...]` or `src/pronunciations.json`.
5. **Narrate (Indian male Kokoro, then Bibhu's voice in the background):** `python "${CLAUDE_SKILL_DIR}/scripts/engine.py" outputs/inferenetes-videos/{slug}/src/script.py tts`. Kokoro uses the Indian male `hm_omega` voice (chosen by Bibhu: it converts closest to his voice). When it finishes, and if the Chatterbox env exists, background workers convert every line to Bibhu's voice (`src/audio/cloned/`, log `clone.log`; check with `… clone`). They keep running after `tts` returns; carry on with steps 6–9 (the final render in step 7 waits for them).
6. **Preview:** `python "${CLAUDE_SKILL_DIR}/scripts/engine.py" outputs/inferenetes-videos/{slug}/src/script.py frames 2 30 95 …` and Read the stills in `src/build/stills/` (and/or `render --only main --preview 60`). Fix overlaps, empty screens and off-sync builds before the full render.
7. **Render everything in Bibhu's voice (the final):** `python "${CLAUDE_SKILL_DIR}/scripts/engine.py" outputs/inferenetes-videos/{slug}/src/script.py render --voice cloned` → main mp4 + `.en.srt`, Shorts, thumbnails, `src/build/{chapters,glossary,main_timeline}.json`. It waits for the voice workers from step 5 to finish (check with `… clone`), then renders with the cloned lines. A 12-minute video takes several minutes plus the remaining conversion: run it in the background (or with a long timeout) and wait for completion; `--jobs N` parallelises. A Kokoro render (`render --voice kokoro`, e.g. `--only main --preview 60`) is allowed only as a quick preview and is never the delivered video. If the Chatterbox env, the reference WAV or any cloned line is missing and the workers cannot run, the engine stops: tell Bibhu what is missing and do not deliver a Kokoro render as the final.
8. **Covers:** `python "${CLAUDE_SKILL_DIR}/scripts/first_frame_cover.py" embed outputs/inferenetes-videos/{slug}` then `python "${CLAUDE_SKILL_DIR}/scripts/first_frame_cover.py" check outputs/inferenetes-videos/{slug}` (must PASS).
9. **Write the docs** using real timestamps from `chapters.json` / `main_timeline.json` and the glossary from `glossary.json`.
10. **Hand-off check** (below), then report.

**Revisions:** edit `script.py`, rerun `tts` (only changed lines are re-synthesised and re-cloned) and `render --voice cloned`. Keep story order, opening and narration of an existing video unless asked to restructure.

**Bibhu's voice is the default final:** every delivered render uses `--voice cloned` (it waits for the voice workers started by `tts`, then renders with the cloned lines and the same timing rules), then covers + hand-off check. If cloned lines are missing and the workers cannot run, the engine stops: tell Bibhu, never fall back to Kokoro. After the cloned render, regenerate the docs' timestamps from the new `chapters.json` / `main_timeline.json` (cloned timing differs slightly from Kokoro). Alternative when he wants fully generated speech in his voice (slower): the `cloned-tts` route in [references/voice.md](references/voice.md) (`voiceover` → `synthesize.py` → `render --voice cloned-tts`).

## Hand-off check (before reporting completion)
1. List `outputs/inferenetes-videos/{slug}/` recursively; every required file exists with non-zero size.
2. `first_frame_cover.py check outputs/inferenetes-videos/{slug}`: every .mp4 PASSES.
3. View (Read) frame 0, the Problem Statement scene, a mid-video frame and the final Sources slide of the main video, frame 0 of each Short, every thumbnail.
4. Chapter 1 is "Problem Statement", chapter 2 is the presenter intro, and the last slide is Sources & References. Every Glossary term was shown on screen (`glossary.json`); every slide source is in the description; the presenter scene shows the profile photo and narrates the profile intro + Disclaimer; the written Disclaimer is in the YouTube description, Shorts doc and LinkedIn post.
5. Give the full absolute path of every delivered file, plus its Windows form (under WSL: `\\wsl.localhost\<distro>\…`, from `wslpath -w`); state anything that could not be produced.
6. The render must use Bibhu's voice: `voice` in `main_timeline.json` is `cloned` (lines in `src/audio/cloned/`) or `cloned-tts` (`src/audio/scene_NNN.wav`). `kokoro` means the package is not finished: render with `--voice cloned` before reporting completion, or, if the voice env cannot run, report that explicitly as a blocker.

## Engine cheat-sheet (`scripts/engine.py`, imports everything from `house_style.py`)
- `Scene(chapter, title, lines, draw, say=None, terms=[], silent=0, chrome=None)`; `Video(slug, series, chapters, scenes, vertical=False, opening=dict, hook=dict, sources=[...])`
- `draw(d, t, s)`: `s.at(i)`/`s.end(i)` caption i start/end (scene-local s), `s.k` current caption, `s.dur`, `s.w`, `s.h`
- Draw API (`d`): `card(x0,y0,w,h,eyebrow,col,a,hi)`, `box(cx,cy,w,h,label,col,a,hi,size,sub)`, `chip`, `code(lines,x,y,size,a,hl=)`, `terminal`, `arrow(x1,y1,x2,y2,col,a,prog)`, `line`, `poly`, `dot`, `check`, `cross`, `text`, `mono`, `runs`, `wrap`; `emoji(d.x, '1f511', x, y, size, a)`; `photo(d.x, PROFILE_PHOTO, cx, cy, size, a, ring=CYAN)` (circular photo; JPG converted via ffmpeg); `Seq(actors)` + `M(...)`/`N(...)`; easing `ramp`, `win`, `lerp`, `mix`
- Colours: `CYAN BLUE AMBER VIOLET GREEN CORAL WHITE MUTED PANEL BG`
- Content area: main y 170–880 (captions sit below); Shorts y 420–1450.
