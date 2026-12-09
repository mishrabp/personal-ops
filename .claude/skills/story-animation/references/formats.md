# story-animation: project layout and file formats

The contract between the six `anim-*` agents. Every path is relative to the project root; `<P>` is the project
folder `outputs/story-animation/<slug>/`. Agents only write inside `<P>`.

```
<P>/project.json                     brief, aspect, target_seconds, style, stage                      (film.py init)
<P>/ledger.jsonl                     every model call with its GPU wall time                          (film.py)
<P>/story/script.md                  the script, revised in place                                    scriptwriter
<P>/story/characters.json            character bible                                                 scriptwriter
<P>/story/characters/<id>/           portrait.png, fullbody.png, profile.png (+ .json sidecars)      character designer
<P>/story/characters/<id>/sheet.md   the exact prompts used and any notes                            character designer
<P>/story/review.md                  review rounds, newest first                                     story reviewer
<P>/story/FINAL.json                 the lock: written only by the story reviewer                    story reviewer
<P>/screenplay/screenplay.json       scenes, shots, prompts                                          screenwriter
<P>/screenplay/locations.json        locations / backdrops                                           screenwriter
<P>/screenplay/backdrops/<loc>.png   empty-set backdrop plates                                       screenwriter
<P>/screenplay/review.md             review rounds, newest first                                     screenplay reviewer
<P>/screenplay/FINAL.json            the lock                                                        screenplay reviewer
<P>/shoot/jobs_keyframes.json        film.py batch jobs                                              director
<P>/shoot/keyframes/<shot>.png       first frame of each shot (+ _end.png when used)                 director
<P>/shoot/jobs_clips.json            film.py batch jobs                                              director
<P>/shoot/clips/<shot>.mp4           generated takes (<shot>_t2.mp4 ... for retakes)                 director
<P>/shoot/qc/                        extracted QC frames                                             director
<P>/shoot/qc.md                      per-shot QC verdicts and which take is used                     director
<P>/shoot/edl.json                   the edit decision list                                          director
<P>/final/<slug>.mp4, .srt, poster.png, credits.md                                                  director
```

## story/characters.json

```json
{
  "characters": [
    {
      "id": "maya",                          // lowercase slug, used in file names and screenplay
      "name": "Maya Okafor",
      "role": "protagonist",
      "age": 34,
      "look": "stylized 3D animated Nigerian-British woman in her mid-thirties, warm brown skin with a sprinkle of freckles across the nose, oval face, high cheekbones, large dark brown expressive eyes, strong eyebrows with a small nick in the left one, shoulder-length black box braids tied back with an olive band, tall and athletic adult proportions",
      "design": "shape language: long vertical lines and a few sharp angles (determined, guarded); silhouette: braids tied high + oversized field jacket; signature colour: olive green",
      "wardrobe": {"default": "faded olive field jacket over a grey henley, dark jeans, worn tan work boots",
                   "s03": "the same jacket, now rain-soaked and torn at the right sleeve"},
      "voice": "low, calm alto; London accent; speaks in short sentences",   // the video model voices dialogue from this
      "mannerisms": "touches her eyebrow when she lies; never sits with her back to a door",
      "arc": "one line"
    }
  ]
}
```

`look` must be specific enough that two animators would model the same character: ethnicity, age, skin, face shape,
eyes, hair (colour, length, style), build, height, one or two distinctive marks. Wardrobe changes only where the
story needs it, keyed by scene id.

## story/FINAL.json (story reviewer only)

```json
{"approved": true, "round": 2, "locked_at": "2026-12-08T14:02:00",
 "script": "story/script.md",
 "characters": {"maya": {"portrait": "story/characters/maya/portrait.png",
                         "fullbody": "story/characters/maya/fullbody.png",
                         "profile": "story/characters/maya/profile.png"}},
 "notes": "anything the screenwriter must respect"}
```

## screenplay/locations.json

```json
{"locations": [
  {"id": "harbour_night", "name": "Fishing harbour, night", "description": "...",
   "time_of_day": "night, after rain", "lighting": "sodium-vapour streetlights, cyan moonlight rim, wet reflections",
   "palette": "teal and amber", "plate": "screenplay/backdrops/harbour_night.png",
   "prompt": "the exact prompt used for the plate"}
]}
```

## screenplay/screenplay.json

```json
{
  "title": "The Last Ferry",
  "aspect": "16:9",
  "fps": 24,
  "look": {
    "style": "High-end 3D animated feature film still: stylized characters with appealing rounded shapes, large expressive eyes, soft subsurface-scattered skin, hand-crafted textures with fine fabric weave and hair strands, warm cinematic lighting with soft bounce light and gentle rim light, rich harmonious colour, shallow depth of field.",   // pasted word for word at the end of EVERY prompt; never a studio or film name
    "camera": "feature-animation layout: 35mm-style and 50mm-style framings, gentle camera moves",
    "colour_script": "s01 cold blue-grey -> s03 desaturated -> s05 warm gold",
    "rules": "clear expressive acting with anticipation and follow-through, on-model characters, motivated light"
  },
  "negative_prompt": "photorealistic, live action, photo, film grain, uncanny, off-model, distorted face, extra fingers, flicker, style change, anime, 2D, low-poly, text, watermark, subtitles",
  "music": "optional: description of the score mood, or null",
  "scenes": [
    {
      "id": "s01", "location": "harbour_night", "summary": "Maya arrives too late for the last ferry.",
      "shots": [
        {
          "id": "s01_sh01",
          "kind": "silent",                     // dialogue | action | silent  (decides the video model)
          "duration": 6,                        // seconds; dialogue 4/6/8, action 3-15, silent 3-30
          "characters": ["maya"],
          "wardrobe": {"maya": "default"},
          "framing": "wide establishing, Maya small in frame left",
          "lens": "24mm", "camera": "slow push-in on a dolly",
          "keyframe_prompt": "full still-image prompt for the FIRST frame (see prompting.md)",
          "end_keyframe_prompt": null,          // optional, only for a required end pose / match cut
          "motion_prompt": "what moves during the shot, camera move, sound (see prompting.md)",
          "dialogue": [],                       // [{"character": "maya", "line": "...", "delivery": "whispered"}]
          "sound": "distant gulls, halyards clinking, ferry horn far away",
          "transition": "cut",                  // cut | fade_in | fade_out
          "continuity": "jacket zipped; rain has stopped; ferry lights in background"
        }
      ]
    }
  ]
}
```

Rules the screenplay reviewer enforces: every `characters` id exists in the bible; every `location` exists with a
plate; durations fit the shot kind (`film.py limits`); dialogue lines fit the time (about 2.5 words per second, max ~20 words per
8 s shot); every shot has `keyframe_prompt` and `motion_prompt`; the shot durations add up to the target length
within ±15 %.

## screenplay/FINAL.json (screenplay reviewer only)

```json
{"approved": true, "round": 1, "locked_at": "...", "screenplay": "screenplay/screenplay.json",
 "locations": "screenplay/locations.json", "shots": 11, "screen_seconds": 64,
 "estimate_usd": 31.4, "notes": "..."}
```

## shoot/edl.json (director)

```json
{"fps": 24, "fade_in": 0.5, "fade_out": 1.5, "music": null, "music_gain_db": -18, "srt_names": false,
 "clips": [
   {"shot": "s01_sh01", "file": "outputs/story-animation/<slug>/shoot/clips/s01_sh01.mp4", "in": 0.0, "out": 5.6,
    "audio_gain_db": 0, "dialogue": [{"character": "maya", "line": "..."}]}
 ]}
```

`in`/`out` trim the take (cut the first ~0.3 s if the model eases in, cut dead tails). `dialogue` feeds the .srt.
