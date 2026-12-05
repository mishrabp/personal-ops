# Visual Production & Animation Standards

## Core Visual Aesthetic
- **Color Palette:** use the **House Style** section below; it supersedes the older `#0B0F19` / `#00F2FE` / `#FF4B72` palette.
- **Composition Style:** Minimalist, isometric 3D schematics, dark-mode technical infographics, particle simulations, high-contrast schematic diagrams.

## Prompt Formats for Generative Tools
- When writing Midjourney / image prompts:
  `[Subject], dark aesthetic, schematic overlay, cinematic neon rim lighting, octane render, 8k, minimalist tech diagram, --ar 16:9 --v 6.1`
- When writing video generation prompts (Runway Gen-3 / Luma / Pika):
  `Cinematic macro tracking shot: [action/subject], slow dolly forward, shallow depth of field, subtle chromatic aberration, 4k 24fps`

## Mathematical & Code Animations (Manim / Canvas)
- When illustrating math, algorithms, or mechanics, specify 2D coordinate movement, node connections, pulse intervals, and mathematical curves rather than vague descriptions.
## Watermark
- Burn in the text watermark **"Infernetes"** on every frame (not "TechVantage"): bottom-right, Inter Bold, `#E2E8F0` at ~28% opacity. See `channel_brand_and_style_guide.md` for exact placement.


## House Style (MANDATORY for every video — mimics `outputs/inferenetes-videos/aks/01-AKS-Ingress-After-NGINX-Gateway-API-Explained.mp4` and `outputs/inferenetes-videos/aks/12-Kubernetes-Explained-Every-Component.mp4`, which share one design)
Reference frames: `assets/style_reference/*.png`. Reusable code: `scripts/house_style.py` + `scripts/engine.py` (imported from the skill, not copied).
- **Background:** near-black navy `#040914`, faint 1 px grid every 48 px (blue-white @ ~4.5 %), soft blue glow from the top-right corner. No busy textures.
- **Header (every scene, top-left):** letter-spaced cyan series label in caps, Inter Bold 20 px, `#22D3EE` (e.g. `AKS · GATEWAY API ADD-ON`); under it the white section title, Inter Bold 46 px, numbered `N · Title` (e.g. `3 · What a Gateway creates`).
- **Chapter dashes (top-right):** one short rounded dash per section; finished = `#2D5CAB`, current = `#22D3EE`, upcoming = `#1E293B`.
- **Burned-in captions (main video too):** the narration line, bottom-centre, max 2 lines, Inter Bold 34 px white in a rounded `#0B1220` panel (92 %) with a thin `#1E293B` border.
- **Progress bar:** 6 px blue→cyan (`#3B82F6`→`#22D3EE`) line along the bottom edge showing whole-video progress.
- **Content:** dark cards (`#0E1626`) with thin borders, small caps labels, mono for YAML/CLI; the card being narrated lights up with a glowing border while the rest stay dim; numbered hop badges; dashed group boundaries with caps labels (INTERNET, YOUR VNET, AKS CLUSTER); amber connectors and an amber/coral packet dot for traffic.
- **Accents:** cyan `#22D3EE` (primary), blue `#3B82F6`, amber `#FBBF24` (traffic/Azure), violet `#A78BFA` (control plane / GatewayClass), green `#4ADE80` (healthy / routes), soft red `#F87171` (legacy / errors).
- **Opening card:** small cyan kicker, huge white title line + second line in a blue→cyan gradient, two muted subtitle lines.
- **Starting slide and opening order (MANDATORY, every main video):** the video opens on a SILENT title slide held for 3.0 s: the house title card (same composition as the thumbnail title card), fully drawn at full brightness on frame 0 (NO fade from black or any fade-in — frame 0 is the poster frame players, LinkedIn and YouTube previews show), no narration, no captions, no header, no chapter dashes, no progress bar; "Infernetes" watermark only. Then hard-cut to the **Problem Statement** scene (what breaks today, who it hurts, one concrete failure from the running example, why the old way falls short, ending on the question the video answers; no solution yet), then a quick presenter introduction (profile photo + intro and Disclaimer from `contexts/profile/profile.md`), and only then the numbered topic flow. Do not start technical details before both opening beats. Measured on all three reference videos: silence 0–3.26 s. The progress bar starts with the narration. Implementation: `scripts/engine.py` prepends it automatically from `MAIN.opening`.
- **Story shape:** build the topic as one continuous, chaptered story; title card → Problem Statement → presenter intro → topic flow → trade-offs → close → Sources & References slide (always last). Leave at least 0.8 s between numbered steps and 1.2 s between chapters. Every standalone video is capped at 900 s; split longer stories into numbered, independently complete parts. (problem → what gets installed → components → what each resource creates → request flow → why it beats the old way → trade-offs → migration). When asked to enhance an existing video, keep its story order and narration and insert clarifications inside that flow; never replace the opening.
- **Component cards (from the Kubernetes original):** rounded dark card, thin coloured border that glows when narrated, a Google Noto emoji icon on the left, the component name in its colour, and an analogy role underneath in muted grey `#94A3B8` (🛎️ API server · the front desk, 📒 etcd · the record book, 🪑 scheduler · the seating host, 🧑‍💼 controller manager · the supervisors, ☁️ cloud controller · the Azure liaison, 👷 kubelet · the station foreman). Colours: API server blue `#3B82F6`, etcd amber, scheduler violet, controllers/kubelet green `#34D399`, Azure sky `#7DD3FC`, kube-proxy cyan.
- **Emoji images:** npm package `emoji-datasource-google` (`img/google/64/<codepoint>.png`), the same Noto set as the originals.
- **Sequence diagrams:** coloured lifeline header boxes, dashed lifelines, DejaVu Sans Mono message labels on coloured arrows.
- **Thumbnails = title card:** muted letter-spaced kicker `TOPIC · EXPLAINED SIMPLY`; two-line Inter Bold headline with one word in cyan; violet one-line subtitle; three glowing mono chips with emoji down the right side; a row of coloured chips joined by → arrows; muted keyword footer ending in amber "in plain English"; "Infernetes" bottom-right.
- **Shorts (1080×1920):** same background, palette, cards and caption panel (Inter Bold 40 px, up to 4 lines, box bottom 330 px above the frame edge); kicker + Short title at the top; same voice.
- **First frame = thumbnail (MANDATORY, every video incl. Shorts):** no video may start on a black or blank frame. Main video: frame 0 is the starting-slide title card (same composition as `thumbnail_A`). Shorts: frame 0 is a fully drawn 9:16 hook card (kicker + Short title + the Short's key visual + "Infernetes"), held ≥ 0.5 s before motion starts; no fade-in. No `fade=in`, no black lead-in, no opacity ramp on the first scene. After rendering, embed a cover image as MP4 cover art (`attached_pic`): main video → `thumbnails/thumbnail_A_{slug}.png`; each Short → its own frame 0 (1080×1920 PNG). Use `scripts/first_frame_cover.py embed` and verify with `scripts/first_frame_cover.py check`.


## Third reference: `outputs/inferenetes-videos/aks/06-Secretless-Identity-on-AKS-OIDC-FIC-ServiceAccounts.mp4` (same house style)
Frames: `style_reference/10_06_opening_cards.png` … `13_06_gotcha_cards.png`. Measured pacing standard (voice per `references/voice.md`): −16 LUFS, at least 0.8 s between numbered steps/captions, at least 1.2 s between chapters, digital silence (no music bed), and no standalone render longer than 900 s. Standalone implementation with a sequence-diagram engine, cards, chips, code blocks, captions, emoji, title card (`title_card()` for the Starting slide rule above): `scripts/house_style.py` (used by `outputs/inferenetes-videos/aks-workload-identity-explained/src/`).
- **Actor / node boxes:** rounded, near-black fill tinted ~9 % with the actor colour, 3.5 px border in that colour, **label text in the same colour** (not white), muted grey sub-label.
- **Sequence diagrams:** header boxes on top, dashed slate lifelines (`#2F3652`), arrows 3.5 px with open chevron heads, return messages dashed; DejaVu Sans Mono Bold label in the arrow's colour, **left-aligned just after the source lifeline**; optional muted mono sub-line; notes are small tinted chips with coloured bold text; small numbered badges for the steps the narration counts.
- **Code / config cards:** card with letter-spaced coloured eyebrow (e.g. `FEDERATED IDENTITY CREDENTIAL · ON APP-IDENTITY`), mono lines, the narrated line gets a soft amber band.
- **No neon glow, no particle effects.** Flat outlines; only the currently narrated card gets the soft coloured halo.

## Explanation clarity rules (MANDATORY)
- Follow **one concrete running example** through the whole video (real-looking names: namespace, ServiceAccount, identity, resource) instead of abstract boxes.
- **Define every term in one plain sentence before using it** (a "vocabulary" chapter with one card per term and an everyday analogy).
- State the **problem first** (what fails without the technology) and the **old way** it replaces.
- For any "how does X become Y" question, show **before/after artefacts side by side** (e.g. the token before and after an exchange) and say plainly what does *not* happen (e.g. "the pod never runs as the managed identity").
- Every multi-party flow gets a **sequence diagram whose steps match the narration's counted steps** ("One… Two…").
- Separate **authentication** (who are you) from **authorization** (what may you do) whenever access control appears, and map common error codes to each.


