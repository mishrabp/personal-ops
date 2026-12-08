# Delivery Checklist (mandatory for every topic)

A topic is NOT done until every file below exists on disk. Written scripts or prompts alone do not count as a deliverable: Shorts must be rendered videos, and thumbnails must be rendered images.

## Required files: `outputs/inferenetes-videos/{topic-slug}/`

Use one dedicated `{topic-slug}` folder for each video. All package files for that video live inside it; do not place videos, Shorts, thumbnails or scripts directly in `outputs/inferenetes-videos/`.
| # | File | What it is |
|---|---|---|
| 1 | `{topic-slug}.mp4` | Rendered main video, 16:9, 1920×1080, 30 fps, opening on a 3.0 s silent title slide that is fully drawn on frame 0 (no fade from black), `thumbnail_A` embedded as MP4 cover art, narrated per `references/voice.md` in Bibhu's cloned voice (`render --voice cloned`; Indian male Kokoro `hm_omega` is only the preview and conversion source), house style (`visual_and_animation_specs.md` → House Style) with burned-in captions, "Infernetes" watermark |
| 2 | `{topic-slug}.en.srt` | Captions timed to the rendered narration |
| 3 | `shorts/short1_{slug}.mp4`, `shorts/short2_{slug}.mp4`, `shorts/short3_{slug}.mp4` | 2–3 RENDERED Shorts, 9:16, 1080×1920, 30 fps, frame 0 = fully drawn hook card (never black), that frame embedded as MP4 cover art, same cloned voice as the main video + house style, burned-in captions, "Infernetes" watermark |
| 4 | `thumbnails/thumbnail_A_{slug}.png`, `_B_`, `_C_` | 3 RENDERED thumbnail images, 1280×720 PNG, under 2 MB, house title-card layout, "Infernetes" watermark |
| 5 | `01_main_script_and_storyboard.md` | Verbatim voiceover + visual cues with real timestamps |
| 6 | `02_youtube_shorts.md` | Shorts scripts matching the rendered Shorts |
| 7 | `03_metadata_and_thumbnail_prompts.md` | 5 titles, description with chapter timestamps from the rendered video, 15–20 tags, thumbnail concepts |
| 8 | `04_linkedin_post.md` | LinkedIn upload copy for the main video (and one shorter variant for a Short), per `metadata_and_seo_templates.md` |
| 9 | `src/` | `script.py` (the topic script the engine renders), `audio/` (Kokoro line WAVs, or `scene_NNN.wav` from the cloned voice), `voiceover.txt` + `voiceover_map.json` + `run_voiceover.bat` when finalising, and any extra scripts used to generate animation, Shorts and thumbnails (so any piece can be re-rendered) |

## Rules
- House style & voice: every video must look like `outputs/inferenetes-videos/aks/01-AKS-Ingress-After-NGINX-Gateway-API-Explained.mp4` and `outputs/inferenetes-videos/aks/12-Kubernetes-Explained-Every-Component.mp4` — see `visual_and_animation_specs.md` (House Style), `assets/style_reference/` frames and `house_style.py`. Narration follows `references/voice.md`.
- Starting slide: every main video opens on a silent ~3 s title-card slide (no header/captions/progress bar), see `visual_and_animation_specs.md` → Starting slide, then the Problem Statement, then the quick presenter intro, then the topic flow; every main video ends on the Sources & References slide.
- Duration: every rendered video must be ≤ 900 seconds. The engine must stop and report the split requirement if a timeline exceeds it. If split, use separate `{topic-slug}-part-NN` folders, and include a complete ending and next/previous-part continuity.
- No black first frame: every video (main + Shorts) shows its title/hook card on frame 0 and carries an embedded cover image, so the preview is a thumbnail, not a black screen. See `visual_and_animation_specs.md` → First frame = thumbnail. Run the skill's `scripts/first_frame_cover.py embed outputs/inferenetes-videos/{topic-slug}` after rendering.
- Explanation clarity: one running example, define each term before use, before/after artefacts, numbered sequence diagrams — see `visual_and_animation_specs.md` → Explanation clarity rules.
- Enhancing an existing video: keep its story order, opening and narration; add clarifications inside that flow. Do not replace the opening or restructure the story unless asked.
- Save everything inside `outputs/inferenetes-videos/{topic-slug}/` using exactly the subfolders above (`shorts/`, `thumbnails/`, `src/`). Do not create other output folders, and do not move files out of these locations.
- Never use "TechVantage"; the watermark is "Infernetes" on every video and thumbnail.
- If the source article is paywalled or partly unreadable, say so and state which parts of the script go beyond the source.
- If any item cannot be produced (e.g. no TTS available), say so explicitly at hand-off instead of silently delivering a script in its place.

## Hand-off check (do this before reporting completion)
1. List `outputs/inferenetes-videos/{topic-slug}/` recursively and confirm all 9 items are present with non-zero sizes.
2. Spot-check frames of every video and view every thumbnail.
3. Run the skill's `scripts/first_frame_cover.py check outputs/inferenetes-videos/{topic-slug}`; every `.mp4` must PASS (frame 0 not black, cover art embedded). Also look at each extracted frame-0 PNG it writes to `src/first_frames/`. Fix and re-render any FAIL before hand-off.
4. In the final message, give the full path of each delivered file (and its Windows form when working under WSL).
