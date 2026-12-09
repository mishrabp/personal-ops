# Prompting for feature-quality 3D animation

Read by the scriptwriter (character design), the character designer, the screenwriter and the director. The goal:
every frame looks like a still from a high-end 3D animated feature film. That means appealing, stylised
characters, rich warm light and colour, and expressive acting. It must not look like a cheap game cutscene, a toy
commercial, or a photo with a filter.

## The style line (paste it into every prompt)

The screenplay's `look.style` holds one fixed style line, and every still and video prompt ends with it, word for
word. Default:

> "High-end 3D animated feature film still: stylized characters with appealing rounded shapes, large expressive
> eyes, soft subsurface-scattered skin, hand-crafted textures with fine fabric weave and hair strands, warm
> cinematic lighting with soft bounce light and gentle rim light, rich harmonious colour, shallow depth of field."

Never name a studio, film, franchise or character ("Disney", "Pixar", "DreamWorks", "Frozen" ...):
- it pulls the model toward existing copyrighted characters, and our cast must be original;
- the open models also paint such names into the image as text.

Describe the qualities instead: shapes, eyes, materials, light and colour.

## Character design (characters.json `look` and `design`)

Feature animation lives on **appeal and readability**:
- **Shape language** per character: round and soft for warm or friendly, square and solid for steady or
  stubborn, angular and tall for tense or sharp. Write it into `design`.
- **Silhouette**: each character is recognisable in black silhouette alone (hair shape, body proportions,
  one signature garment or accessory).
- **Colour coding**: give each character a signature colour that no one else wears.
- **Stylised proportions**: slightly larger heads and eyes, simplified noses, clear expressive eyebrows. Keep
  adult characters adult: taller, longer faces, defined jaw. Avoid baby-like features on grown-ups.
- `look` is still precise (age, skin tone, hair colour, length and shape, eye colour, build, signature
  garment) and pasted word for word into every prompt.

## Still images (portraits, plates, keyframes)

In order: shot and subject, then the full `look` text, the action and **expression** (push it: animation reads
bigger than live action), wardrobe, setting, light, framing, and finally the style line.

- **Expressions and poses**: clear, readable, slightly exaggerated. "Shoulders slumped, eyelids heavy, a
  lopsided tired smile." Use strong lines of action in poses.
- **Light**: as in a feature film, with a motivated key light, coloured bounce light and a rim light separating
  the character from the background. Light and colour carry the mood (cool blue-grey for oppression, warm
  gold for hope).
- **Sets**: stylised but rich, with simplified shapes, appealing clutter, soft atmospheric depth, and no
  photographic noise.
- **Framing**: "medium close-up, 50mm-style framing, shallow depth of field". No camera brand names.
- No text, signs with words, logos or brand names in frame. Laptops have plain blank lids, screens show only soft
  abstract shapes.
- Hands: four fingers plus thumb, simple poses (holding one object, resting, gesturing open). Check them.
- At most 3 characters in one keyframe.

Avoid: *photorealistic, photo, live action, realistic skin pores, film grain, 8k, hyper-detailed, unreal engine,
octane, anime, cel-shaded, 2D, clay, low-poly*. Those pull the look away from feature-film 3D.

## Reference-based images (edit model)

`film.py image --ref A.png B.png ...`. Number the refs in the prompt in the same order:

> "Image 1 is the character Rahul (face, hair, proportions, outfit), image 2 is Priya, image 3 is the set and its
> lighting. New shot: ... Keep both characters exactly on-model as in their reference images, same 3D animated
> style."

- Model sheet views: ref = the approved portrait. "Same character, exactly on-model, same 3D animated style,
  full-body turnaround pose ... plain soft grey background, even studio light."
- Keyframes: character portraits first, the set plate last. Max 3 refs.

## Video (image-to-video)

The keyframe already fixes who, where and the look. The motion prompt is the **animation direction**:

1. **Acting**: one or two clear beats in order, with animation principles. "Rahul's head droops (slow, heavy),
   then he startles awake with a small anticipation dip and a quick blink; his hair settles a beat later."
   Anticipation, follow-through, secondary motion (hair, clothes, steam) and holds.
2. **Camera**: one move: "slow push in", "static", "gentle pan right following her".
3. **Dialogue**: `Priya says softly, concerned: "Rahul... did you sleep at all?"` Use the bible's voice. Keep it
   short.
4. **Sound**: ambience and SFX, then "No music".
5. Close with: "smooth 24 fps feature-animation motion, on-model characters, consistent 3D animated style."

Keep motion prompts under ~600 characters.

## Negative prompt (when the model takes one)

`photorealistic, live action, photo, film grain, uncanny, creepy, distorted face, off-model, extra fingers, deformed
hands, flicker, morphing, style change, anime, 2D, low-poly, text, captions, subtitles, watermark, logo`
