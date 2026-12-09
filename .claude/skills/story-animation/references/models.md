# Model choices for story-animation (checked 2026-12-08)

## Claude models per agent

The rule: **judgement and creative writing → Opus; execution with many tool calls and visual checks → Sonnet;
deterministic plumbing → code, not a model.**

| Agent | Model | Reasoning |
|---|---|---|
| anim-scriptwriter | opus | The story is the product; weak structure or dialogue can't be fixed by better pixels later. Runs once or twice, so cost is small. |
| anim-character-designer | sonnet | Writes prompts from a precise bible, runs batches and checks portraits for identity and realism. Many iterations; Sonnet's vision is good enough to spot drift and render-look. |
| anim-story-reviewer | opus | It must out-think the writer and judge text and images together. A weak reviewer rubber-stamps. |
| anim-screenwriter | opus | Breaking a story into model-sized shots while keeping continuity, coverage, timing and cost is the hardest planning task in the pipeline. |
| anim-screenplay-reviewer | opus | The last gate before video generation, which uses ~90 % of the free GPU time. One caught mistake saves a day of quota. |
| anim-director | sonnet | Executes a locked plan: job files, batches, frame QC, retakes, EDL. High tool-call volume with bounded judgement. |

To change one, edit `model:` in `.claude/agents/anim-<name>.md`. `inherit` uses the session's model.

## Generation models: free Hugging Face ZeroGPU Spaces only ($0)

Tested end to end on 2026-12-08 with a PRO account. A PRO account gets ~40 GPU-minutes a day; without a payment
method nothing can be charged. All of these are official or Hugging Face-maintained Spaces.

| Role | Space (first choice → fallbacks) | Measured | Notes |
|---|---|---|---|
| Portraits, plates | `Tongyi-MAI/Z-Image-Turbo` → `Qwen/Qwen-Image` | ~7 s per image | Strong stylised 3D feature look when prompted with the style line. Omit studio/brand names: they get painted in as text |
| Turnarounds, keyframes | `Qwen/Qwen-Image-Edit-2511` → `black-forest-labs/FLUX.1-Kontext-Dev` | ~100 s per image | Keeps characters on-model from up to 3 refs (characters + plate); extra-large GPU: counts double |
| All shot kinds | `Lightricks/LTX-2-3` → `Lightricks/LTX-2.5` → `zerogpu-aoti/wan2-2-fp8da-aoti-faster` | ~65 s per 4 s clip | LTX: 1472×832, 24 fps, generated audio (ambience, SFX, simple speech), 1-10 s (2.5: max 5 s). Wan 2.2: silent, 832×480 at 16 fps, last resort |

LTX-2.3 returns no video unless width and height are multiples of 64 (`size_map` in the config handles it).
When the daily quota runs out, `film.py` stops the batch with exit 4. Re-running later skips what's done.
Limits: the stills reach a polished feature-animation look; animated clips keep the style but can drift off-model
in long or busy shots (keep shots short, acting clear), and lip-sync is approximate.

**$0 guarantee** (in `film.py`, not just instructions): only endpoints with `provider: hf_space` can run, so
no paid API is configured or callable. GPU time is capped at 36 min per rolling 24 h (under PRO's ~40 free min)
using an account-wide ledger, so ZeroGPU overage can never be billed, even if a payment method is added later.
`daily_cap_minutes` in the config can only lower that cap.
