# Prompting for photoreal results

Read by the character designer, the screenwriter and the director. The goal: footage that looks like a real
live-action film. It must not look like "AI art".

## Still images (portraits, plates, keyframes)

Write prompts as a cinematographer's shot description, in plain sentences, in this order:

1. **Shot and subject**: "Medium close-up of Maya Okafor, a 34-year-old Nigerian-British woman with ..." Paste
   the character's full `look` text from the bible every time. Don't paraphrase it, because paraphrase drifts.
2. **Action and expression**: concrete and small. "She glances over her shoulder, jaw tight, rain on her face."
3. **Wardrobe** for this scene, from the bible.
4. **Setting**: the location description, time of day.
5. **Light**: motivated sources. "Key light from a single sodium streetlight camera-left, cyan rim from the
   harbour, wet reflections." Lighting is the biggest realism lever.
6. **Camera**: lens, aperture, framing. "Cinematic film still, 50mm lens at f/2, shallow depth of field." Don't
   name camera or lens brands (ARRI, Cooke, Canon...): the open models paint them into the image as text.
7. **Look**: the screenplay's `look.grade` line. "Natural skin texture with pores, fine 35mm film grain."

Realism rules:
- Ask for imperfection: skin pores, flyaway hair, creased fabric, dust, scuffs, uneven light falloff.
- Avoid words that trigger the "render" look: *hyper-detailed, 8k, masterpiece, trending, octane, unreal engine,
  perfect, flawless, ultra-HD, cinematic masterpiece*.
- No text, signs with words, logos or brand names in frame (models misspell them). If a sign is needed, keep it
  out of focus.
- Hands: keep them simple (holding one object, in pockets, resting), or out of frame.
- One clear subject per image when you can. At most 3 characters in one keyframe; more people need a wider shot
  with the background crowd unspecified.

## Reference-based images (edit model)

`film.py image --ref A.png B.png ...` sends the refs as `image_urls`. Number them in the prompt in the same order:

> "Use image 1 for the woman's face, hair and build, and image 2 for the man's. Use image 3 as the location and
> lighting. New shot: medium two-shot, ... Keep both faces exactly as in the references."

- Character turnarounds: ref = the approved portrait. "Same person as the reference, identical face, ...,
  full-body standing, neutral pose, plain mid-grey studio backdrop, soft even light."
- Keyframes: refs = each character's portrait (and full-body if their wardrobe matters) + the location plate.
  Max ~6 refs. Put the face refs first.
- Wardrobe changes: say the change explicitly: "same person, now wearing ...".

## Video (image-to-video)

The keyframe already fixes who, where and the look, so the motion prompt says what **changes**:

1. **Subject motion**: one or two clear actions, in order. "Maya steps forward to the railing, then exhales and
   looks down at the water."
2. **Camera**: one move. "Slow dolly in", "static, locked-off", "handheld, slight sway", "slow pan right following
   her". Don't combine moves.
3. **Dialogue** (keep it to a few words): `Maya says in a low, tired voice: "It's gone. We're too late."` Use the
   character's `voice` from the bible, and keep the line short enough for the shot (≈2.5 words/s). Name who
   speaks; one speaker per shot works best.
4. **Sound**: ambience and SFX. "Ambient: gulls, rope creaking, distant ferry horn. No music." Always add
   "No music" unless the shot needs source music. The score is added in the edit.
5. **Pace and realism**: "Natural real-time motion, realistic physics, subtle micro-expressions."

Keep motion prompts under ~600 characters. Fight shots, sports and stunts: split them into several 3–5 s
action shots. Don't put a whole sequence in one clip.

## Negative prompt (when the model takes one)

`cartoon, anime, CGI, 3D render, plastic skin, waxy face, deformed hands, extra fingers, warped face, morphing,
text, captions, subtitles, watermark, logo, oversaturated, slow motion`
