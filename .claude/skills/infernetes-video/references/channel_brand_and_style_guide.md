# Channel Identity & Style Guide

## Target Demographic & Audience
- Tech-curious professionals, engineers, college students, and science enthusiasts.
- Knowledge level: Curious beginners to early practitioners. Avoid talking down to the audience; assume high curiosity but minimal formal jargon.

## Voice & Persona
- **Tone:** Inquisitive, fast-paced, authoritative, lucid, lightly witty (dry, subtle humor, never slapstick).
- **Inspiration:** Veritasium, 3Blue1Brown, Kurzgesagt, Cleo Abram, Sabine Hossenfelder.
- **Narrative Structure:** (after the silent title card)
  0. Problem Statement (explain the problem well first, to build interest and curiosity: relatable situation → stakes → curiosity gap → open question; clear, never clickbait), then the presenter intro + Disclaimer
  1. The Counter-Intuitive Hook (0:00–0:45)
  2. The Common Misconception (0:45–2:00)
  3. First-Principles Breakdown & Analogy (2:00–6:00)
  4. Real-World Engineering Reality / How it Breaks (6:00–8:30)
  5. The Frontier / What’s Next (8:30–10:00+)
  6. Sources & References slide (always the last thing in the video)

## Vocabulary & Prohibited Tropes
- **Banned Clichés:** "Buckle up," "In today's fast-paced digital world," "Dive deep," "Without further ado," "Game-changer."
- **Rule of Thumb:** Introduce a technical term only *after* illustrating the physical intuition behind it.
## Presenter Profile & Disclaimer
- Source of truth: `contexts/profile/` in the workspace: `profile.md` (approved intros + Disclaimer) and `profile.jpg` (profile photo).
- The presenter-intro beat narrates one intro from `profile.md` verbatim (Channel-style by default), fills `[topic]`, then speaks the Disclaimer line. Never add titles, employers or certifications that are not in `profile.md`.
- The presenter scene shows the profile photo as a circle with a cyan ring beside the name; the photo appears nowhere else unless Bibhu asks.
- Every published description (YouTube, Shorts, LinkedIn) ends with the written Disclaimer from `profile.md`.

## Watermark
- Every video (long-form and Shorts) carries the watermark **"Infernetes"**. Never use "TechVantage".
- Placement: bottom-right corner, Inter Bold 20px (1920×1080) / 28px (1080×1920), muted white `#E2E8F0` at ~28% opacity, 60px from the right edge and 40px from the bottom (Shorts: keep it above the bottom 250px UI zone).

## File Layout
- Everything for a topic lives in `outputs/inferenetes-videos/{topic-slug}/`: scripts, storyboard, metadata, source code (`src/`), the main video `{topic-slug}.mp4` with its `.en.srt` captions, the rendered Shorts in `shorts/`, and thumbnail PNGs (1280×720) in `thumbnails/`. Each video has one dedicated topic folder.
- Full list of required files and the hand-off check: see `delivery_checklist.md`. Every topic must ship rendered Shorts and rendered thumbnail images, not only their scripts/prompts.


## Narration Voice (MANDATORY)
See `references/voice.md` (authoritative). Every delivered video and Short is in Bibhu's cloned voice (Chatterbox, `render --voice cloned`); Kokoro Indian male `hm_omega` is only the draft/preview and the source the cloned voice converts. Never mix voices in one video.
- Script register: short declarative sentences, one idea each, and an everyday analogy role for every component (API server = the front desk, etcd = the record book, scheduler = the seating host, controllers = the supervisors, kubelet = the station foreman, cloud controller = the Azure liaison).
- Pronunciation helpers (add new ones to the skill's `scripts/voice/pronunciations.json` or the topic's `src/pronunciations.json`): spell out acronyms in the spoken text only (e.g. istiod → "istio-dee", NGINX → "engine-X", xDS → "x-D-S"); captions keep the written form.
- Clarity: one running example per video, one-sentence definitions before use, before/after artefacts for any transformation; see `visual_and_animation_specs.md` → Explanation clarity rules.
